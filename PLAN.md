# ghidra-falcon implementation plan

## Status

**M1-M3 are done, and the milestone detail below is kept as a record of how
the encodings were enumerated rather than as a plan.**

Where things actually stand: both variants compile and both *execute* shipped
NVIDIA microcode under an emulator. The ground-truth diff M3 was waiting on is
in place and went further than a line-by-line listing comparison -- it sweeps
the whole byte0 x byte1 space, 65536 sequences per variant, comparing mnemonic,
instruction length and operand selection against envydis. The firmware-blob
blocker is gone: images are fetched from linux-firmware rather than vendored,
and the corpus sweep over 28 `gr` images Maxwell-Turing runs in the downstream
rehost, which has somewhere to execute them.

What M3 did not cover, and could not: semantics. envydis decodes and prints, so
it cannot arbitrate what an instruction *does*, and two readings of an effect
give the same listing. That gap is filled by p-code assertions in
`tests/test_pypcode_vs_envydis.py` for the families with no upstream
documentation, and by a conformance firmware downstream that computes an
independently derivable answer. It is also where the real defects have been --
see the header of `data/languages/falcon_stack.sinc`.

## Production target

Full fuc4 + fuc5 instruction coverage, measured against the opcode rows of
envytools `envydis/falcon.c` (the reference disassembler, cited inline below
by `falcon.c:tab<name>:<line>` as a cross-reference). "Production" means every
constructor row in `tabsi` / `tabm` / `tabcocmd` that carries
`F_FUC4P`, `F_FUC5P`, `F_FUC3P`, `F_FUCOLD`, or no fmask, mapped to
a SLEIGH constructor with semantics — excluding only `F_FUC0`-only
and `F_FUC6P`-only rows (out of scope for fuc4/fuc5 variants).

The canonical reference (downloaded fresh for every milestone) is:
`https://raw.githubusercontent.com/envytools/envytools/master/envydis/falcon.c`.
Note that the envytools project filename is `falcon.c`, not `fuc.c`,
despite "fuc" being the family branding used throughout the file.

## Production criteria

Each milestone's constructors must satisfy ALL of the following before
the milestone is marked complete:

1. **Encoding citation**: every constructor block carries an inline
   comment naming the envytools row (`falcon.c:tab<name>:<line>` or
   `tab<name>` row group).
2. **SLEIGH compile**: `sleigh -a data/languages` emits
   `2 languages successfully compiled` with zero errors. Warnings are
   tolerated only when they refer to intentional NOP constructors used
   to silence unused sub-tables.
3. **CSV synchronization**: every new opcode byte appears in
   `docs/opcodes.csv` with `hex,decimal,mnemonic,category,operands,
   description,source` populated.
4. **Test coverage**: `python3 -m pytest tests/ -v` passes. New opcode
   bytes are added to `test_decode_coverage.py::TestOpcodeTable::
   test_opcode_table_has_m1_ops` (renaming the test if M-number changes).
5. **Semantics**: integer arithmetic is modelled with real SLEIGH
   operators (`+`, `-`, `<<`, `>>`, `s>>`, `&`, `|`, `^`, `~`).
   Side-effecting operations (DMA, MMIO, crypt coproc, trap) use the
   pcodeops declared in `falcon_base.sinc`.
6. **Variant gating**: encodings that are `F_FUC5P`-only in envytools
   are gated behind the `F_FUC5P` comment marker; when M4 adds per-variant
   .sinc fragments the gated rows move into `falcon_fuc5_ext.sinc`.

## Reference oracle

- Primary disassembler: `envydis -V fuc4 <binary>` / `envydis -V fuc5 <binary>`
  from envytools.
- Install:
  ```
  git clone https://github.com/envytools/envytools
  cd envytools && cmake -B build && make -C build envydis
  ```
  prereqs: `brew install cmake flex bison`.
- Cross-check reference for encodings: `envydis/falcon.c` in envytools.
- Test corpus location: `tests/corpus/` — currently empty; populate from
  `/lib/firmware/nvidia/<gpu>/{pmu,sec2,gsp}.bin` on a Linux system with
  the proprietary NVIDIA driver, or from VBIOS extraction via nvbios.

## Milestones

### M1 — Sized-arithmetic family  ✅ COMPLETE

- **Family**: 3-byte b8/b16/b32 imm8/reg-reg-imm8 ALU + memory + flow +
  io + crypt-immediate scaffolding.
- **Count**: ~75 constructors across `falcon_alu.sinc`, `falcon_memory.sinc`,
  `falcon_flow.sinc`, `falcon_io.sinc`, `falcon_crypt.sinc`,
  `falcon_misc.sinc`.
- **Source rows** in envydis `falcon.c`:
  - `tabsi`: rows at `0x10..0x17` (sized reg-reg-imm8 arith)
    — falcon.c:362-371
  - `tabsi`: rows at `0x18`, `0x35` (sized ld/st reg-imm) — falcon.c:369,409
  - `tabsi`: rows at `0x38..0x3d` for 3-byte reg-reg-subop families
    — falcon.c:422-476
  - `tabsi`: rows at `0x3e`, `0x7e` for lbra/lcall — falcon.c:478-479
  - `tabm`: rows at `0xc0..0xcf` for reg-reg-imm8 mul/sext/and/or/xor/iord
    — falcon.c:492-505
  - `tabm`: rows at `0xd0..0xd1` for iowr/iowrs — falcon.c:508-509
  - `tabm`: rows at `0xe0..0xe6` for reg-reg-imm16 mul/and/or/xor
    — falcon.c:514-519
  - `tabm`: rows at `0xf8..0xfd` for ret/iret/exit/push/pop/xfer
    — falcon.c:601-650
  - `tabm`: row `0xf2` for crypt-immediate dispatch (23 sub-ops)
    — falcon.c:557-579
- **Acceptance criteria**: sleigh PASS; all M1 opcode bytes present in
  `docs/opcodes.csv`; pytest passes; no semantic regression.

### M2 — Encoding completeness for fuc4 + fuc5

- **Family**: missing 3-byte reg-reg-reg arithmetic, 3-byte reg-reg with
  byte2-subop arithmetic, wide-immediate mov forms, sub-opcode
  disambiguated bitwise/multiply variants, and the remaining
  bitfield/extract opcodes from envydis `tabm`.
- **Count**: ~45 new constructors in `falcon_alu.sinc` plus minor
  additions to `falcon_misc.sinc` and `falcon_memory.sinc`.
- **Source rows** in envydis `falcon.c`:
  - `tabsi` row `0x...003b` (reg-reg form, byte2 high-nibble = subop):
    `add/adc/sub/sbb/shl/shr/sar/shlc/shrc` — falcon.c:445-453
  - `tabsi` rows at `0x...003c` *completion*: `shlc` (0xc), `shrc` (0xd)
    3-reg forms previously deferred — falcon.c:465-466
  - `tabsi` rows at `0x00..0x80` (size sub-tag selects width) for
    `mov reg, FIMM8S/FIMM16S/FIMM24S` (F_FUC5P) — falcon.c:358-360
  - `tabm` row at `0x000000d0` for `mov reg, FIMM32` (F_FUC5P)
    — falcon.c:512
  - `tabm` rows at `0xc3`, `0xc7`, `0xc8`, `0xcb`, `0xcc`, `0xcd` for
    `extrs/extr/xbit/ins/div/mod` (reg-reg-imm8) — falcon.c:495-503
  - `tabm` rows at `0xe3`, `0xe7`, `0xeb`, `0xec`, `0xed` for the
    imm16 variants of the same — falcon.c:516-523
  - `tabm` rows at `0x...00fd` *completion*: `bset/bclr/btgl` reg-reg
    forms (subops 0x9/0xa/0xb) — falcon.c:648-650
  - `tabm` rows at `0x...00ff` *completion*: `extrs/extr/xbit/div/mod`
    3-reg forms (subops 0x3/0x7/0x8/0xc/0xd) — falcon.c:664-671
  - `tabm` rows at `0x...09f9 / 0aff9 / 0bff9` for `bset/bclr/btgl
    FLAGS, reg` — falcon.c:617-619
  - `tabm` rows at `0x...09f0 / 0af0 / 0bf0 / 0cf0` (sub-opcode-encoded
    `bset/bclr/btgl/xbit FLAGS, imm`) — falcon.c:535-538
- **Encoding pattern**: SLEIGH sub-tables are introduced for the
  size suffix (`szSuf`) — kept from M1 — and a new `aluOp3Sub` and
  `bitOp3Sub` are factored from the repeating reg-reg-reg pattern
  to reduce constructor duplication.
- **Test corpus needed**: none for this milestone — opcode bytes are
  enumerated directly from envydis `falcon.c`.
- **Acceptance criteria**: sleigh PASS; all M2 opcode bytes added to
  `docs/opcodes.csv`; pytest extended with M2 byte assertions.
- **Blockers**: none.

### M3 — Real ground-truth validation against firmware corpus

- **Family**: no new families; bug-fix pass over M1 and M2 driven by
  diff against `envydis -V fuc5` output line-by-line.
- **Count**: ~5–15 corrective edits (long tail).
- **Source rows**: any envydis `falcon.c` row that disassembles
  differently from this SLEIGH spec on a captured blob.
- **Test corpus needed**: at least one real firmware blob from
  `/lib/firmware/nvidia/{ga102,ad102,tu102,...}/{pmu,sec2,gsp}.bin` on
  a Linux host with the proprietary NVIDIA driver installed
  (`apt install firmware-nvidia-gsp` on Debian/Ubuntu), or extracted
  from a VBIOS image via `nvbios`.
- **Acceptance criteria**: ≥99% byte coverage from `DumpUnknown.java`
  on the captured blobs; envydis-vs-Ghidra listing diff produces only
  cosmetic deltas (operand-spacing, mnemonic-case).
- **Blockers**: firmware-blob access — physical hardware or signed
  driver-package extraction.

### M4 — Variant-extension split and secure-mode modeling

- **Family**: refactor M2's F_FUC5P-only rows into
  `falcon_fuc5_ext.sinc`; analyzer additions for HS/LS/NS transitions.
- **Count**: 0 new SLEIGH (refactor only) + ~10 analyzer hooks.
- **Source rows**: existing M1/M2 rows tagged `F_FUC5P` /
  `F_FUC4P`-only in `falcon.c`.
- **Test corpus needed**: same as M3 plus one fuc4-only blob (older
  PMU / SEC2 from a Kepler / Maxwell-era driver) for variant diff.
- **Acceptance criteria**: fuc4 slaspec rejects fuc5-only opcodes; fuc5
  slaspec accepts both; HS/LS transitions annotated in analyzer.
- **Blockers**: M3 firmware corpus.

### M5 — Decompile-correct + ABI inference

- Calling-convention recovery: Falcon has a documented ABI
  (0x04.net Falcon notes) — model it in `falcon.cspec`.
- Stack/frame-pointer recognition and locals decompile.
- Engine-MMIO mailbox type inference (FALCON_MAILBOX0/1, FALCON_DMACTL,
  etc.) — auto-create enum data types for known register offsets.
- Achieve ≥99% decode rate against the M3 firmware corpus.
- Stretch: cross-validate against `marysaka/ghidra_falcon`'s output on
  the same corpus.

## Notes

- Prior art: `marysaka/ghidra_falcon` is the production-quality
  reference. The structure is parallel by
  convention but the SLEIGH content here is
  cross-checked against envytools `envydis`.
- Hopper+ GSP firmware is RISC-V (NV-RISCV), not Falcon — out of scope
  for this repo. Use Ghidra's mainline RISC-V module for those images.
- The opcode-table file in envytools is named `falcon.c`, not `fuc.c`.
  Earlier drafts of this PLAN referenced `fuc.c` — corrected here.

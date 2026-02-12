# ghidra-falcon implementation plan

## Status
M1 complete. Both `falcon_fuc4.slaspec` and
`falcon_fuc5.slaspec` compile cleanly via `sleigh -a data/languages`. M1
(sized arithmetic family) is in. Template parity with ghidra-intelgpu is
achieved.

## Reference oracle
- Primary disassembler: `envydis -V fuc4 <binary>` / `envydis -V fuc5 <binary>`
  from envytools.
- Install: `git clone https://github.com/envytools/envytools && cmake -B build && make -C build envydis`
  (prereqs: `brew install cmake flex bison`).
- Encoding source-of-truth: `envydis/fuc.c` in envytools.
- Test corpus location: `tests/corpus/` — currently empty; populate from
  `/lib/firmware/nvidia/<gpu>/{pmu,sec2,gsp}.bin` on a Linux system with the
  proprietary NVIDIA driver, or from VBIOS extraction via nvbios.

## Milestones

### M1 — Sized arithmetic family  ✅ COMPLETE
- ~75 constructors across `falcon_alu.sinc` (b8/b16/b32 variants of
  add/adc/sub/sbb/shl/shr/sar/and/or/xor/not/neg/clear/mov/cmp/cmpu/cmps).
- Also landed in this milestone: memory ops (`falcon_memory.sinc` —
  ld/st/push/pop), flow (bra/lbra/call/lcall/ret/iret/exit/trap), IO
  (iord/iords/iowr/iowrs), crypt (23 immediate-mode crypt opcodes), misc
  (xdwait/xdfence/xcwait/itlb/mulu/muls/sext/hswap).
- Source: envytools `envydis/fuc.c` (tabsi for sized arith, others noted
  in docs/opcodes.csv `source` column).
- Validation: SLEIGH compile only. No envydis ground-truth diff yet because
  `tests/corpus/` is empty.

### M2 — Encoding completeness for fuc4 + fuc5
- Estimated additional constructors: ~30
- Add the operand forms still marked TODO in M1's .sinc files:
  - 3-register (reg-reg-reg) sized arith encodings (`tabrar`, `tabrarw`)
  - 2-register-with-byte2-subop arith variants
  - Wide-immediate (imm16 / imm32) mov / cmp variants
  - Subopcode disambiguation tables for shared opcode bytes
- Source: envydis/fuc.c
- Test corpus needed: at least one captured firmware blob to run
  envydis ↔ Ghidra diff
- Blockers: none — encoding tables are all public

### M3 — Real ground-truth validation
- Pull `/lib/firmware/nvidia/{ga102,ad102,...}/pmu.bin` and `sec2.bin`
  from a Linux box; load into Ghidra; diff Ghidra disassembly against
  `envydis -V fuc5` output line-by-line.
- Fix any encoding bugs surfaced by the diff.
- Add a `decode_coverage` headless mode that imports a real blob and
  reports UNKNOWN count from `DumpUnknown.java`.
- Estimated constructor adds: ~5–15 (long tail).
- Blockers: access to firmware blobs (typically `apt install nvidia-firmware`
  on Ubuntu, or extracting from a VBIOS image with `nvbios`).

### M4 — Secure-mode + interrupt-vector modeling
- Annotate Heavy-Secure / Light-Secure / No-Secure transitions in the
  analyzer.
- Model `$iv0`, `$iv1`, `$tv` interrupt vectors as entry points.
- DMA descriptor reconstruction (DMA queue setup pattern).
- Crypt-coprocessor key-slot / mode tracking.
- Estimated constructor adds: 0 (analyzer work, not SLEIGH).

### M5 — Decompile-correct + ABI inference
- Calling-convention recovery: Falcon has a documented ABI (0x04.net Falcon
  notes) — model it in `falcon.cspec`.
- Stack/frame-pointer recognition and locals decompile.
- Engine-MMIO mailbox type inference (FALCON_MAILBOX0/1, FALCON_DMACTL,
  etc.) — auto-create enum data types for known register offsets.
- Achieve >=99% decode rate against the M3 firmware corpus.
- Stretch: cross-validate against marysaka/ghidra_falcon's output on the
  same corpus.

## Notes
- Prior art: `marysaka/ghidra_falcon` is the production-quality reference.
  The structure is parallel by convention but
  the SLEIGH content here is sourced fresh from envytools `fuc.c`.
- Hopper+ GSP firmware is RISC-V (NV-RISCV), not Falcon — out of scope for
  this repo. Use Ghidra's mainline RISC-V module for those images.

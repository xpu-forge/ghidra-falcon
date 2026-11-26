<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# ghidra-falcon

A Ghidra processor module for disassembling **NVIDIA Falcon** (FUC)
firmware - the 32-bit little-endian custom-ISA microcontroller embedded in
NVIDIA GPUs.

**Status: both variants execute real firmware.** fuc4 and fuc5 compile via
`sleigh -a data/languages` and both run shipped NVIDIA microcode under an
emulator, taking interrupts into the firmware's own handlers. Encodings come
from [envytools](https://github.com/envytools/envytools) `envydis/falcon.c` and
the Falcon documentation in `envytools/docs/hw/falcon`; where those are silent
or ambiguous, from shipped firmware, with the derivation recorded next to the
constructor.

**How far the validation goes, and where it stops.** Decode is checked against
envydis over the whole byte0 × byte1 space — 65536 sequences per variant,
comparing mnemonic, instruction *length* and operand selection, because a wrong
length desynchronises everything after it and a wrong operand role decodes
identically. Semantics cannot be checked that way: envydis has none. Those are
pinned two ways — p-code assertions here for the families with no upstream
documentation at all (the multi-register stack ops), and a conformance firmware
downstream in `halucinator` that computes an independently derivable answer and
checks every word of it. `tests/corpus/` is empty on purpose; firmware is not
vendored, and the corpus sweep over 28 `gr` images Maxwell→Turing lives with the
rehost that has somewhere to run them.

## What is Falcon?

Falcon is the orchestration / security / video / display microcontroller that
sits inside NVIDIA GPUs. It runs the firmware for, among other things:

- **PMU** (Performance Monitoring Unit) - clock/power management
- **SEC2** - security engine, signed-firmware verification, content protection
- **MSPDEC / MSVLD / MSPPP / MSENC / OFA** - video codec engines
- **GSP** (GPU System Processor, Turing-Ampere) - increasingly large fraction
  of the GPU driver runtime
- Display engine helpers, ACR (Access Controlled Region) loaders, etc.

Falcon is **distinct from CUDA SASS**, which runs on the shader cores. See
[ghidra-cuda](https://github.com/xpu-forge/ghidra-cuda) for SASS.

| Variant | Era                          | Variant ID            | Status |
|---------|------------------------------|-----------------------|--------|
| fuc4    | Kepler / Maxwell / Pascal    | `Falcon:LE:32:fuc4`   | M1: sized arith + memory/flow/io/misc |
| fuc5    | Volta / Turing / Ampere      | `Falcon:LE:32:fuc5`   | M1 + crypt-coprocessor immediate ops |

### What's not in scope

- **fuc0 / fuc3** - older Fermi-era Falcon. Could be added; not a priority.
- **NV-RISCV / GSP on Hopper+** - newer GSP firmware switched to a RISC-V core
  (NV-RISCV). Use Ghidra's mainline RISC-V module for those images.
- **CUDA SASS** - see [ghidra-cuda](https://github.com/xpu-forge/ghidra-cuda).

## Prior art

[`marysaka/ghidra_falcon`](https://github.com/marysaka/ghidra_falcon) already
exists as a maintained, well-tested community Ghidra processor module for
Falcon. If you just need to disassemble Falcon firmware **today**, that is
likely what you want.

This repository exists because it lives next to a family of accelerator
processor modules under one roof (see *Related repositories* below). Having
full control over the spec, analyzer, and CI for every accelerator I work
with - and being able to evolve them together - is worth the duplication.

## ISA references

- **[envytools](https://github.com/envytools/envytools)** - canonical
  open-source disassembler and opcode tables. `envyas/fuc.c` is the authority
  consulted while writing this module.
- **NVIDIA Open GPU Kernel Modules** - https://github.com/NVIDIA/open-gpu-kernel-modules
  ships GSP firmware blobs and headers (some with `FUC*` register names).
- **Nouveau** - https://nouveau.freedesktop.org/ - longest-running open
  reverse-engineering effort; many engine register names and Falcon firmware
  loaders originate here.

## What's here

```
ghidra-falcon/
├── data/languages/             # SLEIGH module
│   ├── falcon.ldefs            # variant registry (fuc4, fuc5)
│   ├── falcon.pspec            # processor spec
│   ├── falcon.cspec            # compiler spec: args r10-r15, ret r10, stack and globals in DMEM
│   ├── falcon_base.sinc        # registers, address spaces, pcodeops, tokens
│   ├── falcon_alu.sinc         # M1: sized add/adc/sub/sbb/shl/shr/sar/and/or/xor/not/...
│   ├── falcon_memory.sinc      # ld/st/push/pop/add-sp/mov-sreg
│   ├── falcon_flow.sinc        # bra/lbra/call/lcall/ret/iret/exit/trap
│   ├── falcon_io.sinc          # iord/iords/iowr/iowrs engine-MMIO
│   ├── falcon_crypt.sinc       # fuc5 immediate-mode crypt opcodes
│   ├── falcon_misc.sinc        # xdwait/xdfence/xcwait/itlb/mulu/muls/...
│   ├── falcon_stack.sinc       # mpush/mpop/mpopret/mpopadd/mpopaddret (derived semantics)
│   ├── falcon_fuc4_ext.sinc    # fuc4-only rows
│   ├── falcon_fuc5_ext.sinc    # fuc5-only rows (mov imm32, ...)
│   ├── falcon_fuc4.slaspec     # @include topic .sinc files
│   └── falcon_fuc5.slaspec     # @include topic .sinc files + crypt
├── docs/
│   ├── ENCODING.md             # instruction encoding reference (envytools-derived)
│   ├── opcodes.csv             # machine-readable opcode table
│   ├── REFERENCES.md           # cited sources
│   ├── RISK_ASSESSMENT.md
│   ├── STIG_CHECKLIST.md
│   └── SUPPLY_CHAIN.md
├── scripts/
│   ├── AnalyzeFalcon.java      # orchestrator
│   ├── DumpUnknown.java
│   ├── DisassembleAll.java     # force-disassemble executable blocks
│   ├── DisassembleEntry.java
│   ├── DecompToFile.java
│   ├── DecompileTest.java
│   ├── PrintDisassembly.java
│   ├── decode_coverage.py
│   ├── opcode_frequency.py
│   ├── validate_sleigh.sh
│   ├── ci_test.sh
│   └── generate_sbom.py
├── tests/
│   ├── conftest.py
│   ├── test_sleigh_compile.py
│   ├── test_decode_coverage.py
│   ├── test_envydis_validation.py
│   └── test_pypcode_vs_envydis.py
├── src/main/java/
│   ├── falcon/FalconAnalyzer.java   # iord/iowr/crypt annotator
│   └── ghidra/program/emulation/FalconEmulateInstructionStateModifier.java
├── PLAN.md                     # M1–M5 milestone roadmap
├── DEVELOPMENT.md
└── build.gradle, ghidra.gradle, settings.gradle, extension.properties
```

## Building

Requires Java 21+ and Gradle 8.5+.

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
gradle buildExtension
```

This produces `dist/ghidra_<version>_ghidra-falcon.zip`. Install via
**File - Install Extensions** in Ghidra.

### Emulation requires the jar, not just the languages

`falcon.pspec` declares
`ghidra.program.emulation.FalconEmulateInstructionStateModifier`. Ghidra
resolves every CALLOTHER -- every SLEIGH `define pcodeop` -- through the
instruction state modifier, so without one there is no `pcodeOpMap`, every
pcodeop faults the emulator, and there is nowhere supported to install a
behaviour for the ops that are device rather than CPU behaviour.

The consequence for installation: **copying `data/languages` alone is no longer
enough.** Ghidra will fail to construct an emulator with

```
Failed to instantiate ghidra.program.emulation.FalconEmulateInstructionStateModifier
    for language Falcon:LE:32:fuc5
```

The extension zip contains both, so **File - Install Extensions** needs nothing
extra. For a headless install, copy the jar as well:

```bash
FALCON=$GHIDRA_INSTALL_DIR/Ghidra/Processors/Falcon
mkdir -p $FALCON/data/languages $FALCON/lib
cp data/languages/* $FALCON/data/languages/
cp build/libs/ghidra-falcon.jar $FALCON/lib/      # after `gradle buildExtension`
```

Disassembly alone -- no emulation -- works without the jar.

### Verify SLEIGH compilation

```bash
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
```

Expected output: `2 languages successfully compiled`.

### Run tests

```bash
python3 -m pytest tests/
```

69 tests, in four files:

- `test_sleigh_compile.py` — `sleigh -a data/languages` compiles both variants.
- `test_decode_coverage.py` — the opcode table loader, and the coverage of it.
- `test_envydis_validation.py` — mnemonics agree with what envydis emits.
- `test_pypcode_vs_envydis.py` — the differential proper: the byte0 × byte1
  sweep on mnemonic, length and operand selection, plus p-code assertions for
  the semantics envydis cannot arbitrate.

The tests skip what they have no tool for. Set `FALCON_REQUIRE_TOOLS=1` to turn
those skips into failures, which is what CI does — otherwise a missing Ghidra or
envydis reads as a green run over nothing.

## Decompiler model

`falcon.cspec` describes what shipped fuc5 firmware does, not a published ABI:

- Arguments in `$r10`-`$r15`, return value in `$r10`. Callers often set only
  the registers a callee reads (tu102 SEC2 passes a pointer in `$r13` alone),
  so arguments are matched per register rather than filled in order.
- `call`/`lcall` push the return address onto the DMEM stack and `ret`/`mpopret`
  pop it; the prototype accounts for those four bytes so the return address
  is not shown as an argument.
- DMEM, IMEM and I/O space are global. Stores to fixed DMEM addresses are
  visible state, not dead stores.

Known limitations:

- A call shows only the argument registers set before it, so positions in the
  decompiled call are not necessarily register numbers. `f(&local)` may be a
  callee whose fourth parameter is `$r13`. Use the listing when the slot
  matters.
- Older builds (GP102 and GV100 SEC2) read some callee-saved registers
  without saving them, which shows as `unaff_r*` inputs.

## How to extend

1. Cross-reference an opcode against `envyas/fuc.c` in envytools.
2. Add (or refine) a constructor in `falcon_fuc4.slaspec` /
   `falcon_fuc5.slaspec`. Shared semantics go in `falcon_base.sinc`.
3. Recompile with `sleigh -a data/languages` and load a known-good firmware
   sample (PMU/SEC2/GSP) to sanity-check disassembly.
4. Extend `FalconAnalyzer.java` to annotate any new high-value patterns
   (secure-mode entry/exit, ACR setup, DMA descriptors, ...).
5. Add SLEIGH-compile tests under `tests/`.

## Related repositories

- [ghidra-cuda](https://github.com/xpu-forge/ghidra-cuda) - NVIDIA SASS (shader-core ISA)
- [ghidra-amdgpu](https://github.com/xpu-forge/ghidra-amdgpu) - AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/xpu-forge/ghidra-intelgpu) - Intel Gen9-Xe2
- [ghidra-applegpu](https://github.com/xpu-forge/ghidra-applegpu) - Apple AGX
- [ghidra-tpu](https://github.com/xpu-forge/ghidra-tpu) - Google TPU
- [ghidra-aie](https://github.com/xpu-forge/ghidra-aie) - AMD Versal AI Engine
- [ghidra-tenstorrent](https://github.com/xpu-forge/ghidra-tenstorrent) - Tenstorrent Tensix
- [ghidra-hexagon](https://github.com/xpu-forge/ghidra-hexagon) - Qualcomm Hexagon + HVX/HMX
- [ghidra-mali](https://github.com/xpu-forge/ghidra-mali) - ARM Mali
- [ghidra-adreno](https://github.com/xpu-forge/ghidra-adreno) - Qualcomm Adreno
- [ghidra-ane](https://github.com/xpu-forge/ghidra-ane) - Apple Neural Engine
- [ghidra-rvv](https://github.com/xpu-forge/ghidra-rvv) - RISC-V Vector + matrix exts

## Licence

AGPL-3.0-or-later. Copyright (c) 2026 Christopher Wright.

Free for academic, personal, and open-source use: use it, modify it, and
redistribute it, provided you release your changes under the same licence.
This includes running it as a network service — the AGPL's section 13 applies.

If you cannot or do not wish to comply with the AGPL — for example, to use
this module inside a proprietary product — a separate commercial licence is
available. Contact the copyright holder at cwright7101@gmail.com or via
https://github.com/cwright7101.

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Note that
contributors are asked to grant an additional licensing right so that the
commercial option above can continue to be offered.

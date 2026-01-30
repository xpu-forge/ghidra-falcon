# ghidra-falcon

A Ghidra processor module for disassembling **NVIDIA Falcon** (FUC)
firmware - the 32-bit little-endian custom-ISA microcontroller embedded in
NVIDIA GPUs.

**Status: scaffold + partial opcode stubs.** Common ALU, memory, control-flow,
and engine-MMIO instructions have skeleton constructors derived from
[envytools](https://github.com/envytools/envytools); fields marked `TODO`
need verification against captured firmware before being trusted. The pipeline
compiles cleanly and is ready to grow.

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
[ghidra-cuda](https://github.com/cwright7101/ghidra-cuda) for SASS.

| Variant | Era                          | Variant ID            | Status |
|---------|------------------------------|-----------------------|--------|
| fuc4    | Kepler / Maxwell / Pascal    | `Falcon:LE:32:fuc4`   | Partial stubs |
| fuc5    | Volta / Turing / Ampere      | `Falcon:LE:32:fuc5`   | Partial stubs |

### What's not in scope

- **fuc0 / fuc3** - older Fermi-era Falcon. Could be added; not a priority.
- **NV-RISCV / GSP on Hopper+** - newer GSP firmware switched to a RISC-V core
  (NV-RISCV). Use Ghidra's mainline RISC-V module for those images.
- **CUDA SASS** - see [ghidra-cuda](https://github.com/cwright7101/ghidra-cuda).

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
│   ├── falcon.pspec            # processor spec (PC, GPRs, IV0/IV1, TV, ...)
│   ├── falcon.cspec            # compiler spec (placeholder __falcon_call ABI)
│   ├── falcon_base.sinc        # registers, address spaces, pcodeops
│   ├── falcon_fuc4.slaspec     # fuc4 instruction table (partial)
│   └── falcon_fuc5.slaspec     # fuc5 instruction table (partial, + crypt)
├── src/main/java/falcon/
│   ├── FalconAnalyzer.java     # iord/iowr/crypt annotator
│   └── FalconLoader.java       # placeholder raw loader
├── docs/                       # research notes (TBD)
├── scripts/                    # helper scripts (TBD)
├── tests/                      # SLEIGH compile tests (TBD)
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

### Verify SLEIGH compilation

```bash
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
```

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

- [ghidra-cuda](https://github.com/cwright7101/ghidra-cuda) - NVIDIA SASS (shader-core ISA)
- [ghidra-amdgpu](https://github.com/cwright7101/ghidra-amdgpu) - AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/cwright7101/ghidra-intelgpu) - Intel Gen9-Xe2
- [ghidra-applegpu](https://github.com/cwright7101/ghidra-applegpu) - Apple AGX
- [ghidra-tpu](https://github.com/cwright7101/ghidra-tpu) - Google TPU

## License

MIT - see [LICENSE](LICENSE).

# Risk Assessment

## Overview

ghidra-falcon is a Ghidra processor module that adds NVIDIA Falcon
(fuc4 / fuc5) disassembly and decompilation support.  It processes
untrusted binary input (Falcon firmware images extracted from NVIDIA
GPU driver packages, VBIOS dumps, or `/lib/firmware/nvidia/`) within
Ghidra's sandboxed JVM environment.

## Risk Categories

### Input Processing (Low Risk)
- **Firmware loader**: A raw-binary loader (`FalconLoader.java`) reads
  byte buffers and creates memory blocks.  All reads are bounds-checked
  by Ghidra's `Memory` API.  Malformed files produce error messages,
  not crashes.
- **Instruction decoding**: SLEIGH-based decoding is sandboxed within
  Ghidra's framework.  Unknown opcodes produce "UNKNOWN" placeholders
  rather than mis-disassembled instructions.
- **No external parsing**: The module does not parse ELF, signed-firmware
  headers, or any other complex container format.  Container parsing
  happens elsewhere (e.g. Nouveau's `extract.py` scripts) before bytes
  reach Ghidra.

### Supply Chain (Low Risk)
- **No external dependencies**: Build depends only on the Ghidra SDK.
- **No network access**: The module operates entirely offline.
- **Reproducible builds**: CI builds from source with a pinned Ghidra
  version.
- **SBOM provided**: CycloneDX SBOM and SHA256SUMS are emitted with
  every release.

### Information Disclosure (Low Risk)
- **No telemetry**: The module does not phone home.
- **Local processing only**: All analysis runs on the local machine.
- **No credential handling**: The module does not manage any secrets
  beyond surfacing the on-die crypt opcodes as opaque pcodeops.

## Mitigations

1. All memory reads use Ghidra's bounds-checked `Memory.getBytes`.
2. Falcon's variable-length instruction decode uses SLEIGH's
   length-resolver; an over-long instruction at the end of a block
   produces an "UNKNOWN" rather than a parser crash.
3. The crypt coprocessor opcodes are surfaced as pcodeops, not lifted
   to inline AES.  This avoids accidentally producing a working AES
   reference implementation from a partial spec.
4. The analyzer (`FalconAnalyzer.java`) makes no system calls and
   modifies only the program's metadata.
5. Ghidra's JVM sandbox provides memory safety guarantees.

## Residual Risk

* The disassembler's output is *advisory*.  Where the spec is
  incomplete (predicated branches, the rare 6-byte `bra reg, imm16,
  ne, addr16` form, the fuc5 widened-immediate `mov reg, imm32`),
  bytes are decoded as `UNKNOWN`.  Analysts must cross-reference
  against `envydis` or the firmware vendor's own signed reference
  before concluding behaviour from the Ghidra listing.
* The crypt coprocessor model intentionally does *not* implement AES
  semantics.  Analysts looking for cryptographic correctness should
  use a separate, audited AES implementation; this module surfaces the
  crypt opcodes for static analysis only.

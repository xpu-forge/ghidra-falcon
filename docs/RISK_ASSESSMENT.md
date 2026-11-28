# Risk Assessment

## Overview

ghidra-falcon is a Ghidra processor module that adds NVIDIA Falcon
(fuc4 / fuc5) disassembly and decompilation support.  It processes
untrusted binary input (Falcon firmware images extracted from NVIDIA
GPU driver packages, VBIOS dumps, or `/lib/firmware/nvidia/`) within
Ghidra's sandboxed JVM environment.

## Risk Categories

### Input Processing (Low Risk)
- **No custom loader**: images are loaded with Ghidra's own raw-binary
  loader.  The module's Java code (`FalconAnalyzer`, and the emulator's
  `FalconEmulateInstructionStateModifier`) reads program bytes only through
  Ghidra's bounds-checked `Memory` API.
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
- **Pinned inputs**: CI and release download a pinned Ghidra version and
  check it against the published SHA-256; GitHub Actions are pinned to
  commit SHAs; the envytools reference used by the tests is pinned to a
  commit.
- **Release artefacts**: every release carries a CycloneDX SBOM and
  SHA256SUMS, and is only published after the full CI suite passes on the
  tagged commit. The workflow adds a GitHub build-provenance attestation
  when the repository is public, on a best-effort basis.

### Information Disclosure (Low Risk)
- **No telemetry**: The module does not phone home.
- **Local processing only**: All analysis runs on the local machine.
- **No credential handling**: The module does not manage any secrets
  beyond surfacing the on-die crypt opcodes as opaque pcodeops.

## Mitigations

1. All memory reads go through Ghidra's bounds-checked `Memory` API.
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

* The disassembler's output is *advisory*.  Decode (mnemonic, length,
  operand selection) is checked against `envydis` over the whole
  byte0 x byte1 space for both variants, but semantics are not: where
  vendor documentation is silent (the multi-register stack family) they
  are derived from shipped firmware.  Cross-reference the listing
  against `envydis` before concluding behaviour from it.
* The decompiler's calling convention is observed, not documented.
  Decompiled calls show only the argument registers set before the call,
  so argument positions are not necessarily register numbers; older
  builds can show `unaff_r*` inputs.  See *Decompiler model* in the
  README.  Security conclusions should rest on the listing.
* The crypt coprocessor model intentionally does *not* implement AES
  semantics.  Analysts looking for cryptographic correctness should
  use a separate, audited AES implementation; this module surfaces the
  crypt opcodes for static analysis only.

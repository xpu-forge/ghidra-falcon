<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# Changelog

## 0.1.0 - 2026-11-25

First tagged release. Built against Ghidra 12.0.4.

### Decompiler
- Calling convention from shipped fuc5 firmware: arguments in `$r10`-`$r15`,
  return value in `$r10`, callee-saved registers preserved (#1).
- The stack lives in DMEM, and the return address pushed by `call`/`lcall` is
  modelled, so it is no longer shown as an argument (#2).
- DMEM, IMEM and I/O are global. Before this, every store to a fixed DMEM
  address was removed as dead: tu102 SEC2 showed none of its 104 (#2).
- Arguments are matched per register, so a call that sets only `$r13` keeps
  its argument and the code after it (#2).

### Semantics
- Multi-register stack family (`mpush`, `mpop`, `mpopret`, `mpopadd`,
  `mpopaddret`) derived from shipped firmware and pinned by p-code assertions.
- Sized (b8/b16) instructions compute at their own width.
- Documented flag effects for add, sub and the logic ops.
- `trap` stops on a double trap instead of recursing.
- Register-indirect `iowr`, the 0xfd family's register roles and the
  undocumented compare branch corrected.
- Separate DMEM and I/O address spaces.

### Emulation
- `FalconEmulateInstructionStateModifier` gives every pcodeop a home, so
  shipped fuc4 and fuc5 microcode runs and takes interrupts.

### Decode
- Differential against `envydis` over the full byte0 x byte1 space for both
  variants, comparing mnemonic, length and operand selection.
- 100% decode on the shipped Pascal images used for development.

### Build, CI and release
- CI fails when tools are missing (`FALCON_REQUIRE_TOOLS=1`) instead of
  skipping to green.
- Ghidra download checked against its published SHA-256. Actions pinned to
  commit SHAs. envytools reference pinned to a commit.
- Releases run the full CI suite first, then publish the ZIP, a CycloneDX SBOM,
  SHA256SUMS, plus a build-provenance attestation once the repository is public.
- Licence: AGPL-3.0-or-later, with a commercial option. Contributions need DCO
  sign-off.

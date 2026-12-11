<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# Changelog

## Unreleased

- `PROVENANCE.md`, the README, `NOTICE.md`, `docs/REFERENCES.md` and
  `docs/SUPPLY_CHAIN.md` state that the module was written from scratch, with
  envytools and marysaka/ghidra_falcon consulted as references only.
- The release workflow builds both extensions in one job, so it no longer
  depends on Actions artifact storage; v0.1.1's workflow run could not publish
  when the org's artifact quota was full. It also runs as a dry run, building
  and checking without publishing, on demand and on pull requests that change
  it.

## 0.1.1

- Release builds compile every `.slaspec` before packaging and fail if a
  language in `falcon.ldefs` has no `.sla`.
- The extension ZIP contains only what an installed extension needs:
  `data/`, `lib/`, `extension.properties`, `Module.manifest`, `LICENSE`,
  `README.md`, `PROVENANCE.md` and `NOTICE.md`.
- SBOM purl is `pkg:github/xpu-forge/ghidra-falcon@<version>`.
- Tests find Ghidra through `GHIDRA_INSTALL_DIR` and envydis through
  `ENVYDIS` or `PATH`, and skip when they are absent.
- Releases carry an extension ZIP and SBOM for Ghidra 12.2 as well as for
  Ghidra 12.0.4.
- `NOTICE.md` reproduces the envytools MIT licence and ships in the ZIP.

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
  Ghidra can construct a p-code emulator for fuc4 and fuc5. The tests in
  this repository do not execute firmware.

### Decode
- Differential against `envydis` over the full byte0 x byte1 space for both
  variants, comparing mnemonic, length and operand selection.
- 100% decode on the shipped Pascal images used for development.

### Build, CI and release
- CI fails when tools are missing (`FALCON_REQUIRE_TOOLS=1`) instead of
  skipping to green.
- Ghidra download checked against its published SHA-256. Actions pinned to
  commit SHAs. envytools reference pinned to a commit.
- Releases run the full CI suite first, then publish the ZIP, a CycloneDX SBOM
  and SHA256SUMS. The workflow attests build provenance only when the
  repository is public. A ZIP built from the v0.1.0 tag has no compiled
  `.sla` files (Ghidra compiles them on first use).
- Licence: AGPL-3.0-or-later, with a commercial option. Contributions need DCO
  sign-off.

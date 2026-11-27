NVIDIA Falcon processor module for Ghidra 12.0.4 and Ghidra 12.2, one
extension ZIP for each. Two languages: `Falcon:LE:32:fuc4` (447 root-table
constructors) and `Falcon:LE:32:fuc5` (464). Each ZIP ships the compiled
`falcon_fuc4.sla` and `falcon_fuc5.sla`.

- **Decode:** both variants are checked against `envydis` over the whole
  byte0 x byte1 space (65536 sequences per variant), comparing mnemonic,
  length and operand selection.
- **Semantics:** p-code for the ALU, flag, branch, memory, I/O and
  multi-register stack families. Semantics that envydis cannot arbitrate
  (the undocumented multi-register stack family) are derived from shipped
  firmware and pinned by p-code assertions in the tests. The tests do not
  execute firmware.
- **Emulation:** the jar provides `FalconEmulateInstructionStateModifier`,
  which Ghidra needs to construct a p-code emulator for either variant.
- **Decompiler:** follows the observed fuc5 calling convention (arguments
  in `$r10`-`$r15`, return value in `$r10`), puts the stack in DMEM, and
  treats DMEM as global so stores to fixed addresses are kept. See
  *Decompiler model* in the README for what that does and does not show.

### Changes since 0.1.0

- Each ZIP contains both compiled `.sla` files (a ZIP built from the v0.1.0
  tag has none).
  The release build compiles every `.slaspec` and fails if a language in
  `falcon.ldefs` has no `.sla`.
- A ZIP is built for Ghidra 12.2 (JDK 25) as well as for Ghidra 12.0.4.
- The ZIPs hold only what an installed extension needs: `data/`, `lib/`,
  `extension.properties`, `Module.manifest`, `LICENSE`, `README.md`,
  `PROVENANCE.md` and `NOTICE.md`.
- SBOM purl is `pkg:github/xpu-forge/ghidra-falcon@<version>`, licence
  AGPL-3.0-or-later.
- Tests find Ghidra through `GHIDRA_INSTALL_DIR` and envydis through
  `ENVYDIS` or `PATH`, and skip cleanly when they are absent.
- `NOTICE.md` reproduces the envytools MIT licence and ships in each ZIP.
- Documentation corrected; see `CHANGELOG.md`.

### Installation

Install the ZIP for your Ghidra version with **File > Install Extensions**;
Ghidra only loads an extension built for its own version. The ZIP also
contains the jar, which emulation needs.

### Assets

- `ghidra_12.0.4_PUBLIC_<date>_ghidra-falcon.zip`: for Ghidra 12.0.4.
- `ghidra_12.2_PUBLIC_<date>_ghidra-falcon.zip`: for Ghidra 12.2.
- `sbom-ghidra-12.0.4.json`, `sbom-ghidra-12.2.json`: a CycloneDX SBOM for
  each ZIP.
- `SHA256SUMS`: checksums for both ZIPs and both SBOMs. Verify a download
  with `sha256sum -c SHA256SUMS`.

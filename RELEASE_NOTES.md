NVIDIA Falcon (fuc4/fuc5) processor module for Ghidra 12.0.4. Two
languages, `Falcon:LE:32:fuc4` and `Falcon:LE:32:fuc5`, and the ZIP now
ships the compiled `.sla` for both.

- **Decode:** both variants are checked against `envydis` over the whole
  byte0 x byte1 space, comparing mnemonic, length and operand selection.
- **Semantics:** real p-code for the ALU, flag, branch, memory, I/O and
  multi-register stack families, pinned by p-code assertions where
  envydis cannot arbitrate. The jar provides the emulator state modifier
  Ghidra needs to emulate either variant. The tests do not execute
  firmware.
- **Decompiler:** follows the observed fuc5 calling convention (arguments
  in `$r10`-`$r15`, return value in `$r10`), puts the stack in DMEM, and
  treats DMEM as global so stores to fixed addresses are kept. See
  *Decompiler model* in the README for what that does and does not show.

Changes since 0.1.0: the ZIP contains the compiled languages and only what
an installed extension needs (`data/`, `lib/`, `extension.properties`,
`Module.manifest`, `LICENSE`, `README.md`, `PROVENANCE.md`); the SBOM purl
is `pkg:github/xpu-forge/ghidra-falcon@<version>`; documentation corrected.
See `CHANGELOG.md`.

Install with **File > Install Extensions**. The ZIP also contains the jar,
which emulation needs. Verify a download with `sha256sum -c SHA256SUMS`.

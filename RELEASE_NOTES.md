First tagged release of the NVIDIA Falcon (fuc4/fuc5) processor module for
Ghidra 12.0.4.

- **Decode:** both variants are checked against `envydis` over the whole
  byte0 x byte1 space, comparing mnemonic, length and operand selection.
- **Semantics:** real p-code for the ALU, flag, branch, memory, I/O and
  multi-register stack families. Shipped NVIDIA microcode runs under
  Ghidra's emulator.
- **Decompiler:** follows the observed fuc5 calling convention (arguments
  in `$r10`-`$r15`, return value in `$r10`), puts the stack in DMEM, and
  treats DMEM as global so stores to fixed addresses are kept. See
  *Decompiler model* in the README for what that does and does not show.

Install with **File > Install Extensions**. The ZIP also contains the jar,
which emulation needs. Verify a download with `sha256sum -c SHA256SUMS` and
`gh attestation verify <zip> --repo xpu-forge/ghidra-falcon`.

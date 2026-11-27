# NVIDIA Falcon Instruction Encoding Reference

Falcon is the 32-bit little-endian custom-ISA microcontroller embedded in
NVIDIA GPUs (PMU, SEC2, video engines, GSP pre-Hopper).  Instruction
width is variable, 2 to 6 bytes long.  This document describes the
encodings as implemented by the SLEIGH constructors in
`data/languages/falcon_*.sinc`.  Table and row names such as `tabsi` refer to
`envydis/falcon.c` in [envytools](https://github.com/envytools/envytools),
the reference disassembler the encodings are cross-checked against.

## Instruction width

Instructions are 2, 3, 4, 5, or 6 bytes long.  envytools tags each
instruction template with `OP2B`..`OP6B` indicating the exact length.
Length is implied by the (size, opcode, sub-op) tuple - there is no
explicit length field.

| Tag    | Bytes | Typical use                                   |
| ------ | ----- | --------------------------------------------- |
| OP2B   | 2     | `ret`, `iret`, `exit`, `push reg`, `bra reg`  |
| OP3B   | 3     | sized ALU reg/reg/imm8, reg/reg, three-reg    |
| OP4B   | 4     | ALU reg/reg/imm16, `lbra abs24`, `lcall abs24`|
| OP5B   | 5     | fuc5 `mov reg, imm32`, sized add reg/reg/imm16|
| OP6B   | 6     | conditional fuc5 `bra reg, imm16, ne, addr16` |

## Token layout

We model the instruction as three 8-bit tokens (`byte0`, `byte1`,
`byte2`) plus three immediate tokens (`imm16t`, `imm24t`, `imm32t`).
Inside a 3-byte-or-larger instruction:

### byte0 (offset 0)

| Field   | Bits | Meaning                                              |
| ------- | ---- | ---------------------------------------------------- |
| `sz`    | 6-7  | Operand width: 0=b8, 1=b16, 2=b32 (3 reserved)       |
| `op6`   | 0-5  | Primary opcode (sized families)                      |
| `op8`   | 0-7  | Whole byte as primary opcode (un-sized families)     |

### byte1 (offset 1)

| Field    | Bits | Meaning                                               |
| -------- | ---- | ----------------------------------------------------- |
| `reg_a`  | 0-3  | First register operand (envytools `REG2`)             |
| `reg_b`  | 4-7  | Second register operand (envytools `REG1`)            |
| `b1_lo`  | 0-3  | Sub-op selector (for 2-byte ops at `0xf8`, `0xf9`)    |
| `b1_hi`  | 4-7  | Sub-op selector / register-bearing alias              |

### byte2 (offset 2)

| Field      | Bits | Meaning                                             |
| ---------- | ---- | --------------------------------------------------- |
| `imm8`     | 0-7  | 8-bit immediate                                     |
| `simm8`    | 0-7  | 8-bit signed immediate                              |
| `subop_lo` | 0-3  | Sub-op selector (for 3-byte ops at `0x3c`, `0xfd`)  |
| `subop_hi` | 4-7  | High-nibble sub-op selector                         |
| `reg_c`    | 4-7  | Destination register (3-register forms)             |
| `creg_a/b` | 0-3, 4-7 | Crypt register sub-fields                      |

## Register file

### General registers

Sixteen 32-bit GPRs `$r0..$r15`.  Each is aliased to a 1-byte view
`$rNb` (low byte) and a 2-byte view `$rNh` (low half) for the b8/b16
ALU forms.

### Special / control registers

| Register   | Notes                                                |
| ---------- | ---------------------------------------------------- |
| `pc`       | Program counter                                      |
| `sp`       | Stack pointer (grows downward, 32-bit aligned)       |
| `flags`    | Packed condition flags (Cf, Of, Sf, Zf, Ie0/1, Is0/1)|
| `iv0`,`iv1`| Interrupt vector pointers                            |
| `tv`       | Timer interrupt vector                               |
| `tstatus`  | Trap status (envytools sreg index 0xc)               |
| `sec`      | Security mode (NS / LS / HS)                         |
| `xcbase`   | Code BAR base (IMEM xfer)                            |
| `xdbase`   | Data BAR base (DMEM xfer)                            |
| `xtargets` | DMA target descriptor                                |
| `cx`,`cauth`| Crypt coprocessor control regs (F_CRYPT only)       |

### Predicate / mask registers

Falcon's predicate registers `$p0..$p7` live in byte1 bits 8-10 of the
predicated branch form (envytools `pred1_r`).  The predicated branch
family is modelled in `falcon_flow.sinc` (`BraCond`).

## Operand encoding

### Source registers

* `reg_a` (envytools `REG2`) - byte1 low nibble
* `reg_b` (envytools `REG1`) - byte1 high nibble
* `reg_c` (envytools `REG3`) - byte2 high nibble (3-register forms only)

### Destination

The destination register depends on the form:

* 3-byte form A (`reg,reg,imm8`): destination is `reg_a`
* 3-byte form C (`reg,reg,reg`): destination is `reg_c`
* 3-byte form D (`reg`): destination is `reg_b`
* `ld` / `pop`: destination is `reg_a` or `reg_b`
* `mov reg, sreg`: destination is `reg_a`, source is the special-register
  index in `reg_b`

### Immediate forms

* `imm8` / `simm8`: 8-bit literal in byte2
* `imm16` / `simm16`: 16-bit literal spanning bytes 2-3
* `imm24` / `simm24`: 24-bit literal spanning bytes 1-3 (`lbra`, `lcall`)
* `imm32`: 32-bit literal spanning bytes 1-4 (fuc5 `mov reg, imm32`)

## Data type encoding

The `sz` field in byte0 bits 6-7 sets the operand width for the sized
ALU and load/store families:

| `sz` | Width | Mnemonic suffix |
| ---- | ----- | --------------- |
| 0    | 8b    | `b8`            |
| 1    | 16b   | `b16`           |
| 2    | 32b   | `b32`           |
| 3    | -     | Reserved        |

Byte and half-word GPR aliases (`$rNb`, `$rNh`) are defined in
`falcon_base.sinc` to support b8/b16 sub-register writes; the b32 form
is the natural 4-byte GPR.

## Address space encoding

Falcon has three logical address spaces accessible to the ISA:

* **IMEM** (instruction memory, exposed through `xcbase`)
* **DMEM** (data memory, default for `ld` / `st`)
* **engine MMIO** (peripheral registers, accessed via `iord` / `iowr`)

In SLEIGH we model two spaces:

* `ram` - unified flat 32-bit address space combining IMEM/DMEM
* `io` - engine-MMIO space (used for `iord` / `iowr` semantics)

Cross-space DMA staging is encoded via the `xfer` family (`xcld`,
`xdld`, `xdst`) which we expose as pcodeops; addresses are passed
through `xcbase` / `xdbase`.

## Compaction / variable-width forms

Falcon does not have a compacted form per-se; instructions are
naturally variable-length based on their immediate width.

## Bundle / packet structure

Not applicable - Falcon is a scalar in-order pipeline with no VLIW
bundling.

## Example encodings

| Bytes           | Disassembly                  | Meaning                  |
| --------------- | ---------------------------- | ------------------------ |
| `90 12 05`      | `addb32 r2, r1, 0x05`        | add `r1 + 5 -> r2`        |
| `bc 21 30`      | `addb32 r3, r2, r1`          | add `r2 + r1 -> r3`       |
| `b8 21 06`      | `cmpb32 r2, r1`              | compare `r2` to `r1`      |
| `98 21 04`      | `ldb32 r1, [r2, 0x04]`       | load DMEM[r2+0x10]        |
| `cf 21 00`      | `iord r1, [r2, 0]`           | MMIO read at io[r2]       |
| `f0`            | `bra <pc-rel>`               | unconditional branch      |
| `f8 00`         | `ret`                        | return                    |
| `f9 1?`         | `push rN`                    | push reg                  |
| `3e ?? ?? ??`   | `lbra <abs24>`               | long absolute branch      |

## References

* envytools envydis/falcon.c -
  <https://github.com/envytools/envytools/blob/master/envydis/falcon.c>
* envytools Falcon documentation -
  <https://envytools.readthedocs.io/en/latest/hw/falcon/index.html>
* Marcelina "mwk" Koscielnicka's Falcon notes -
  <https://0x04.net/~mwk/Falcon.html>
* TSEC crypt coprocessor write-up -
  <https://switchbrew.org/wiki/TSEC>
* Nouveau Falcon firmware loader sources -
  `drivers/gpu/drm/nouveau/nvkm/subdev/pmu/` in the Linux kernel tree.

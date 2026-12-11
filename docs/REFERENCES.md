# References

## Primary ISA references

* **envytools** -
  <https://github.com/envytools/envytools>.  Open-source disassembler
  and opcode tables for fuc0/fuc3/fuc4/fuc5/fuc6.  `envydis` is
  the decode oracle in the tests.  Consulted as a reference only;
  nothing in this module is copied from it (see `PROVENANCE.md`).
* **envytools docs** -
  <https://envytools.readthedocs.io/en/latest/hw/falcon/index.html>.
  Higher-level narrative description of the Falcon core, security
  model, MMIO surface, and DMA semantics.
* **Marcelina "mwk" Koscielnicka** -
  <https://0x04.net/~mwk/Falcon.html>.  Author of the envytools Falcon
  module; notes on calling conventions, secure-mode transitions,
  trap semantics.

## Crypt coprocessor (fuc5 + F_CRYPT)

* **switchbrew.org / TSEC** -
  <https://switchbrew.org/wiki/TSEC>.  Detailed write-up of TSEC's
  crypt coprocessor instruction set, with hardware-verified behaviour
  for `csigcmp`, `csigenc`, `csigclr`, the secret-key registers, and
  Heavy Secure mode entry.
* **falc0n / fwsec analysis** -
  <https://github.com/NVIDIA/open-gpu-kernel-modules>.  NVIDIA's
  open-source GPU kernel modules ship GSP and SEC2 firmware blobs that
  can be cross-checked against the disassembler.

## Driver and firmware sources

* **Nouveau** -
  <https://nouveau.freedesktop.org/> and the
  `drivers/gpu/drm/nouveau/nvkm/subdev/pmu/`,
  `drivers/gpu/drm/nouveau/nvkm/subdev/sec2/`,
  `drivers/gpu/drm/nouveau/nvkm/falcon/` directories in the Linux
  kernel tree.  These provide register names, engine offsets, and
  Falcon firmware loaders that help annotate disassembled MMIO addresses.
* **NVIDIA open-gpu-kernel-modules** -
  <https://github.com/NVIDIA/open-gpu-kernel-modules>.  Ships `gsp.bin`
  and other Falcon firmware images plus header files with register
  layouts (`FUC*` defines in `src/common/sdk/nvidia/inc/`).

## Prior reverse-engineering work

* **marysaka/ghidra_falcon** -
  <https://github.com/marysaka/ghidra_falcon>.  An established
  community Ghidra processor module for Falcon.  We acknowledge
  marysaka's earlier work.

## Hardware documentation indirect

* **NVIDIA OpenRM** Falcon engine headers (subset of open-gpu-kernel-modules).
* **NVIDIA Developer Forum** posts on PMU / SEC2 firmware reverse-engineering.
* **CVE references** for Heavy Secure escape vulnerabilities (e.g.
  CVE-2018-6242 on Tegra TSEC) provide indirect documentation of the
  secure-mode boundary.

## Toolchain

* **Ghidra 12.0.4 PUBLIC** -
  <https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.0.4_build>.
  The SLEIGH dialect targeted by this module.
* **envydis** - bundled with envytools; build with
  `cmake -B build && cmake --build build --target envydis` from a clean
  envytools checkout.  Requires `flex`, `bison`, and `cmake` (on macOS:
  `brew install cmake flex bison`).  See `DEVELOPMENT.md` for the
  exact invocation.

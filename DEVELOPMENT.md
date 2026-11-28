# Development guide - ghidra-falcon

## Prerequisites

- Ghidra 12.0.4+ unpacked locally; set `GHIDRA_INSTALL_DIR` before building.
- JDK 21 (Temurin recommended).
- Gradle 8.5+ (Ghidra's `buildExtension.gradle` brings its own toolchain
  configuration, but a top-level Gradle install is convenient).
- Python 3.12+ for scripts/tests.
- A local checkout of [envytools](https://github.com/envytools/envytools)
  is invaluable - `envydis` is the reference disassembler the tests compare
  against.

## Layout reminders

The Sleigh module follows Ghidra's standard `Ghidra/Processors/<Name>/`
convention, flattened into this repo's `data/languages/`. Per-variant
slaspecs `@include` the shared `falcon_base.sinc`.

When adding a new variant (e.g. fuc3):

1. Add a `<language>` entry to `data/languages/falcon.ldefs`.
2. Add a new `falcon_<variant>.slaspec` that `@include`s `falcon_base.sinc`.
3. Re-run `sleigh -a data/languages` to confirm the spec compiles.
4. Update `README.md` table and `FalconAnalyzer.canAnalyze` if needed.

## Common Gradle tasks

```bash
gradle buildExtension       # produces dist/*.zip for Ghidra install
gradle clean                # remove build/ and dist/
gradle test                 # JUnit tests (none yet)
```

## SLEIGH iteration loop

```bash
# Compile in place to see syntax errors quickly:
$GHIDRA_INSTALL_DIR/support/sleigh data/languages/falcon_fuc4.slaspec

# Compile all variants:
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages

# After edits, rebuild the extension and reinstall via Ghidra UI:
gradle buildExtension
```

## Canonical iteration playbook

This is the loop shared with sister repos (`ghidra-intelgpu`, `ghidra-cuda`,
`ghidra-amdgpu`):

```
1. Find unknown bytes: run reference disassembler on the same bytes
   For Falcon: envydis -V fuc5 <binary> | less
2. Match encoding from docs/opcodes.csv and docs/ENCODING.md
3. Add constructor to the appropriate topic .sinc file
   (falcon_alu.sinc, falcon_memory.sinc, falcon_flow.sinc, ...)
4. Update docs/opcodes.csv with the new entry (source key from envydis/fuc.c)
5. Recompile: $GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
6. Run DumpUnknown.java headless to confirm UNKNOWN count dropped
7. Add a test case for the new encoding (no firmware is committed; the
   coverage scripts take a firmware directory or `FALCON_FIRMWARE_DIR`)
```

## Recovering / verifying opcodes

Useful artifacts and references:

- `envydis/falcon.c` in [envytools](https://github.com/envytools/envytools) -
  a reference for cross-checking a decode (see `PROVENANCE.md`).
- `envydis` - the matching disassembler. Run it over a captured firmware
  blob and diff against Ghidra's output.
- Firmware on disk: `/lib/firmware/nvidia/<gpu>/{pmu,sec2,gsp}.bin` on Linux
  systems with the proprietary driver.
- VBIOS dumps from `nvflash --save` (closed-source) or the open
  `nvbios` tool from envytools.
- Nouveau's `drm/nouveau/nvkm/subdev/pmu/` and friends - C code that pokes
  Falcon registers, which gives names and offsets for engine MMIO.

## fuc4 vs fuc5 differences worth modeling

- **fuc5 adds the `crypt` family** - a coprocessor dispatch onto the on-die
  AES engine. The subop byte encodes mode (ECB/CBC/CMAC), key slot, and
  source/destination GPR pair.
- **fuc5 adds `iords` / `iowrs`** - secure-mode variants of engine MMIO. These
  only execute when the Falcon is in Heavy Secure mode.
- **fuc5 widens several immediate fields** - notably some shift counts and
  the `mov` immediate variants. Encoding tables in envytools enumerate the
  exact bits.
- **Secure mode transitions** - `$sec` register and the corresponding entry/
  exit sequences. The analyzer doesn't track these yet; it's a high-value
  follow-up.

## Running tests locally

```bash
python3 -m pytest tests/ -v
```

Environment variables the tests read:

- `GHIDRA_INSTALL_DIR` - a Ghidra install with `support/sleigh`. Unset, the
  tests that need it skip.
- `ENVYDIS` - path to an `envydis` binary built from envytools. Unset, the
  tests look for `envydis` on `PATH` and skip if it is not there.
- `FALCON_REQUIRE_TOOLS=1` - turn those skips into failures (CI sets it).

The differential tests load `data/languages/falcon_fuc5.sla` (and fuc4), so
run `$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages` first.

## CI

`.github/workflows/ci.yml` runs on push/PR:

- Python lint (black/flake8/isort) - currently lenient (`|| true`).
- Java build via `gradle buildExtension`.
- `sleigh -a data/languages` to validate the SLEIGH module.
- Pytest for `tests/` with `FALCON_REQUIRE_TOOLS=1`, against envydis built
  from a pinned envytools commit.
- Trivy filesystem scan.

`.github/workflows/release.yml` runs on `v*` tags. It calls `ci.yml` on the
tagged commit, and only if that passes compiles every `.slaspec` (failing if a
language in `falcon.ldefs` has no `.sla`), builds an extension ZIP and a
CycloneDX SBOM for each of Ghidra 12.0.4 and Ghidra 12.2, writes SHA256SUMS
over them, attests their provenance when the repository is
public (best-effort: a failed attestation does not stop the release), and creates a GitHub release whose body is `RELEASE_NOTES.md` followed
by GitHub's generated notes.

### Cutting a release

1. Update `CHANGELOG.md` and `RELEASE_NOTES.md` on a PR; merge it.
2. Tag the merge commit: `git tag -a vX.Y.Z -m vX.Y.Z && git push origin vX.Y.Z`.
3. Check the release has both ZIPs (each with both `.sla` files), both
   `sbom-ghidra-<version>.json` files and `SHA256SUMS`, and, if the
   repository is public, that `gh attestation verify` passes on the ZIPs.

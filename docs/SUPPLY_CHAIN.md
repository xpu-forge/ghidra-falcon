# Supply Chain Security

## Dependencies

| Component   | Version | Source                 | Verification     |
| ----------- | ------- | ---------------------- | ---------------- |
| Ghidra SDK  | 12.0.4  | NSA GitHub releases    | SHA256 checked in CI and release |
| envytools   | f102b82 | GitHub (tests only)    | Pinned commit    |
| Java        | 21+     | Eclipse Temurin        | GPG signed       |
| Gradle      | 8.5+    | gradle.org             | SHA256 checksum  |

## Build Process

1. Source code is hosted on GitHub; changes land on `main` through pull
   requests with DCO sign-off.
2. GitHub Actions are pinned to full commit SHAs (the tag is noted beside
   each).
3. A `v*` tag runs the full CI suite on the tagged commit; the release job
   runs only if it passes.
4. Release artifacts: the extension ZIP, a CycloneDX SBOM (`sbom.json`),
   `SHA256SUMS` over both, and, once the repository is public, a GitHub
   build-provenance attestation (GitHub refuses them for private
   repositories).
5. No external Maven/Gradle dependencies beyond the Ghidra framework.

## Verification

To verify a release:

```bash
# Download release ZIP and SHA256SUMS
sha256sum -c SHA256SUMS

# Verify the build provenance (GitHub CLI; public releases only)
gh attestation verify ghidra_*_ghidra-falcon.zip --repo xpu-forge/ghidra-falcon

# Inspect the SBOM
python3 -m json.tool sbom.json
```

## Reproducibility

Builds can be reproduced from source:

```bash
git clone https://github.com/xpu-forge/ghidra-falcon.git
cd ghidra-falcon
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
gradle buildExtension
sha256sum dist/*.zip
```

## Prior-art acknowledgement

ghidra-falcon consults the SLEIGH spec of
[marysaka/ghidra_falcon](https://github.com/marysaka/ghidra_falcon) for cross-validation when an
envytools opcode is ambiguous.  All opcode encodings in this module
trace back to the MIT-licensed
[envytools envydis/falcon.c](https://github.com/envytools/envytools/blob/master/envydis/falcon.c).

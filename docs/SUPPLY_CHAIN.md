# Supply Chain Security

## Dependencies

| Component   | Version | Source                 | Verification     |
| ----------- | ------- | ---------------------- | ---------------- |
| Ghidra SDK  | 12.0.4; 12.2 also in the release | NSA GitHub releases | SHA256 checked in CI and release |
| envytools   | f102b82 | GitHub (tests only)    | Pinned commit    |
| Java        | 21+ (25 for Ghidra 12.2) | Eclipse Temurin | Installed by `actions/setup-java` (pinned by SHA); not separately verified |
| Gradle      | 8.5+    | GitHub runner image    | Runner-provided; not separately verified |

## Build Process

1. Source code is hosted on GitHub. Contributions require DCO sign-off
   (see CONTRIBUTING.md); branch protection is not enabled, so this is a
   policy rather than an enforced gate.
2. GitHub Actions are pinned to full commit SHAs (the tag is noted beside
   each).
3. A `v*` tag runs the full CI suite on the tagged commit; the release job
   runs only if it passes. The release job compiles every `.slaspec` and
   fails if a language named in `falcon.ldefs` has no `.sla`.
4. Release artifacts: two extension ZIPs, one built against Ghidra 12.0.4 and
   one against Ghidra 12.2, a CycloneDX SBOM for each
   (`sbom-ghidra-<version>.json`) and `SHA256SUMS` over all of them. When the repository is public the
   workflow also tries to create a GitHub build-provenance attestation; the
   step is best-effort, so a release can be published without one.
5. No external Maven/Gradle dependencies beyond the Ghidra framework.

## Verification

To verify a release:

```bash
# Download release ZIP and SHA256SUMS
sha256sum -c SHA256SUMS

# Verify the build provenance (GitHub CLI; only releases that have one)
gh attestation verify ghidra_*_ghidra-falcon.zip --repo xpu-forge/ghidra-falcon

# Inspect the SBOM
python3 -m json.tool sbom-ghidra-12.2.json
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

[envytools](https://github.com/envytools/envytools) and
[marysaka/ghidra_falcon](https://github.com/marysaka/ghidra_falcon) are
listed as references in `PROVENANCE.md`; `envydis` is the decode oracle in
the tests. The module itself was written from scratch: no code or tables
were taken from either project.

#!/usr/bin/env python3
"""Generate a CycloneDX SBOM for ghidra-falcon.

Produces a minimal SBOM listing the project and its Ghidra SDK dependency.
The release workflow passes the version from the tag.

Usage:
    python3 generate_sbom.py [VERSION] > dist/sbom.json
"""

import json
import sys

GHIDRA_VERSION = "12.0.4"


def generate_sbom(version="0.0.0-dev"):
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.4",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": "ghidra-falcon",
                "version": version,
                "description": "NVIDIA Falcon (fuc4/fuc5) Processor Module for Ghidra",
                "licenses": [{"license": {"id": "AGPL-3.0-or-later"}}],
                "purl": f"pkg:github/xpu-forge/ghidra-falcon@v{version}",
            }
        },
        "components": [
            {
                "type": "framework",
                "name": "Ghidra",
                "version": GHIDRA_VERSION,
                "description": "NSA Ghidra Software Reverse Engineering Framework",
                "licenses": [{"license": {"id": "Apache-2.0"}}],
                "purl": f"pkg:github/NationalSecurityAgency/ghidra@{GHIDRA_VERSION}",
            }
        ],
    }


if __name__ == "__main__":
    json.dump(generate_sbom(*sys.argv[1:2]), sys.stdout, indent=2)
    print()

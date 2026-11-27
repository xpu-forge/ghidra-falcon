#!/usr/bin/env python3
"""Generate a CycloneDX SBOM for ghidra-falcon.

Produces a minimal SBOM listing the project and its Ghidra SDK dependency.

The project version comes from the command line if given (the release
workflow passes the tag), otherwise from the most recent `v*` tag reachable
from HEAD. A leading `v` is stripped. The Ghidra version is read from
`$GHIDRA_INSTALL_DIR/Ghidra/application.properties` when that is set, so the
SBOM names the Ghidra the extension was actually built against.

Usage:
    python3 generate_sbom.py [VERSION] > dist/sbom.json
"""

import json
import os
import subprocess  # nosec B404 - fixed git invocation, no shell
import sys
from pathlib import Path

REPO = "xpu-forge/ghidra-falcon"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GHIDRA_VERSION = "12.0.4"


def project_version(arg=None):
    if arg:
        return arg[1:] if arg.startswith("v") else arg
    try:
        tag = subprocess.run(  # nosec B603 B607 - fixed argv
            ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"],
            cwd=REPO_ROOT, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("generate_sbom.py: no version given and no v* tag found; "
                 "pass the version as the first argument")
    return tag[1:] if tag.startswith("v") else tag


def ghidra_version():
    install = os.environ.get("GHIDRA_INSTALL_DIR")
    if install:
        props = Path(install) / "Ghidra" / "application.properties"
        if props.is_file():
            for line in props.read_text().splitlines():
                if line.startswith("application.version="):
                    return line.split("=", 1)[1].strip()
    return DEFAULT_GHIDRA_VERSION


def generate_sbom(version):
    gv = ghidra_version()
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
                "purl": f"pkg:github/{REPO}@{version}",
            }
        },
        "components": [
            {
                "type": "framework",
                "name": "Ghidra",
                "version": gv,
                "description": "NSA Ghidra Software Reverse Engineering Framework",
                "licenses": [{"license": {"id": "Apache-2.0"}}],
                "purl": f"pkg:github/NationalSecurityAgency/ghidra@{gv}",
            }
        ],
    }


if __name__ == "__main__":
    json.dump(generate_sbom(project_version(sys.argv[1] if len(sys.argv) > 1 else None)),
              sys.stdout, indent=2)
    print()

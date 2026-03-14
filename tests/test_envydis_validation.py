"""Validate Falcon SLEIGH disassembly against the envydis reference oracle.

envydis (from github.com/envytools/envytools) is the canonical
open-source disassembler for NVIDIA Falcon firmware. The validation
work builds envydis locally; this test runs it on hand-crafted
synthetic Falcon byte sequences and asserts envydis recognizes each
sequence + cross-references the mnemonics envydis emits against the
mnemonics our `docs/opcodes.csv` claims.

The mirror-image diff (Ghidra disasm vs envydis listing for the same
bytes) requires a headless Ghidra import and is the next step —
documented in PLAN.md as a deferred enhancement.

Invocation: `envydis -i -m fuc -V fuc5 <binary>` — `-i` selects binary
input mode (default is hex-text), `-m fuc` selects the Falcon ISA,
`-V fuc5` selects the fuc5 variant.
"""

from __future__ import annotations

import csv
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
ENVYDIS_PATHS = [
    Path("/path/to/envytools/build/envydis/envydis"),
    Path("/usr/local/bin/envydis"),
    Path("/opt/homebrew/bin/envydis"),
]

# ANSI escape strip — envydis emits color codes
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _find_envydis() -> Optional[Path]:
    for p in ENVYDIS_PATHS:
        if p.exists() and os.access(p, os.X_OK):
            return p
    found = shutil.which("envydis")
    if found:
        return Path(found)
    return None


ENVYDIS = _find_envydis()


@pytest.fixture(scope="session")
def envydis_binary():
    if ENVYDIS is None:
        pytest.skip(
            "envydis not installed. Build via:\n"
            "  git clone https://github.com/envytools/envytools "
            "/path/to/envytools\n"
            "  cd /path/to/envytools "
            "&& cmake -B build && make -C build envydis"
        )
    return ENVYDIS


def _run_envydis(envydis_binary: Path, variant: str, blob: bytes,
                 tmp_path: Path) -> str:
    """Run envydis on raw bytes (binary input mode), return stripped listing."""
    fpath = tmp_path / "input.bin"
    fpath.write_bytes(blob)
    result = subprocess.run(
        [str(envydis_binary), "-i", "-m", "fuc", "-V", variant, str(fpath)],
        capture_output=True, timeout=10,
    )
    text = result.stdout.decode("utf-8", errors="replace")
    return ANSI_RE.sub("", text)


def _extract_mnemonics(listing: str) -> set[str]:
    """Pull mnemonics from envydis output. Each line looks like:

        00000000: 10 10 05              add b8 $r0 $r1 0x5

    The mnemonic is the first token after the bytes column.
    """
    mnemonics = set()
    for line in listing.splitlines():
        m = re.match(r"^[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\s+(\S+)", line)
        if m:
            mnemonics.add(m.group(1))
    return mnemonics


# ---------------------------------------------------------------------------
# Hand-crafted synthetic corpora
# ---------------------------------------------------------------------------

def _m1_sized_arith_bytes() -> bytes:
    """M1 sized-arith family. Per envydis (the truth oracle):
        0x10/0x50/0x90 → addb8/16/32  (matches our catalog)
        0x12/0x52/0x92 → subb8/16/32  (matches our catalog)
        0x18/0x58/0x98 → ld b8/16/32  (our catalog claims andb* — see
                                       test_csv_diverges_from_envydis_on_18)
    """
    return bytes([
        0x10, 0x10, 0x05,
        0x50, 0x21, 0x10,
        0x90, 0x32, 0x40,
        0x12, 0x10, 0x01,
        0x52, 0x21, 0x02,
        0x92, 0x32, 0x04,
        0x18, 0x10, 0x0F,
        0x58, 0x21, 0xFF,
        0x98, 0x32, 0x55,
    ])


def _m2_wide_imm_mov_bytes() -> bytes:
    """M2 wide-immediate mov family — falcon.c:358-360, 512 (F_FUC5P)."""
    return bytes([
        0x00, 0x05,
        0x40, 0x12, 0x34,
        0x80, 0xab, 0xcd, 0xef,
        0xd0, 0x00, 0xde, 0xad, 0xbe, 0xef,
    ])


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestEnvydisAvailability:
    def test_envydis_binary_present(self):
        if ENVYDIS is None:
            pytest.skip("envydis not installed locally")
        assert ENVYDIS.exists() and os.access(ENVYDIS, os.X_OK)


class TestM1Validation:
    """The M1 sized-arith bytes must parse via envydis on fuc5/fuc4."""

    def test_m1_bytes_parse_on_fuc5(self, envydis_binary, tmp_path):
        listing = _run_envydis(envydis_binary, "fuc5",
                               _m1_sized_arith_bytes(), tmp_path)
        # envydis should disassemble 9 instructions (3 bytes each, 27 bytes total)
        addr_lines = [line for line in listing.splitlines()
                      if re.match(r"^[0-9a-f]+:", ANSI_RE.sub("", line))]
        assert len(addr_lines) >= 9, (
            f"envydis disassembled fewer than 9 instructions:\n{listing}"
        )
        mnemonics = _extract_mnemonics(listing)
        assert "add" in mnemonics
        assert "sub" in mnemonics

    def test_m1_bytes_parse_on_fuc4(self, envydis_binary, tmp_path):
        listing = _run_envydis(envydis_binary, "fuc4",
                               _m1_sized_arith_bytes(), tmp_path)
        mnemonics = _extract_mnemonics(listing)
        assert "add" in mnemonics
        assert "sub" in mnemonics


class TestM2Validation:
    """M2 wide-imm mov family is F_FUC5P-gated — should parse on fuc5."""

    def test_m2_wide_imm_mov_parses_on_fuc5(self, envydis_binary, tmp_path):
        listing = _run_envydis(envydis_binary, "fuc5",
                               _m2_wide_imm_mov_bytes(), tmp_path)
        mnemonics = _extract_mnemonics(listing)
        assert "mov" in mnemonics, (
            f"envydis didn't recognize mov in M2 wide-imm bytes:\n{listing}"
        )


# ---------------------------------------------------------------------------
# Cross-validation: opcodes.csv vs envydis. This is the heart of the
# validation oracle — surfaces real catalog bugs.
# ---------------------------------------------------------------------------

class TestCsvVsEnvydis:
    """For each opcode-byte we claim in docs/opcodes.csv, confirm envydis
    agrees on the top-level mnemonic family."""

    @pytest.fixture(scope="class")
    def csv_by_hex(self):
        csv_path = REPO_ROOT / "docs" / "opcodes.csv"
        rows = {}
        with open(csv_path, newline="") as f:
            for r in csv.DictReader(f):
                try:
                    op = int(r["hex"], 16)
                except (ValueError, KeyError):
                    continue
                rows[op] = r["mnemonic"]
        return rows

    @pytest.mark.parametrize("opcode_byte,expected_family", [
        (0x10, "add"),  # addb8 — matches envydis
        (0x50, "add"),  # addb16 — matches envydis
        (0x90, "add"),  # addb32 — matches envydis
        (0x12, "sub"),  # subb8 — matches envydis
        (0x52, "sub"),
        (0x92, "sub"),
    ])
    def test_csv_matches_envydis(self, envydis_binary, csv_by_hex,
                                  opcode_byte, expected_family, tmp_path):
        """For known-good opcodes, both CSV and envydis agree."""
        if opcode_byte not in csv_by_hex:
            pytest.skip(f"opcode 0x{opcode_byte:02x} not in opcodes.csv")
        # CSV side
        csv_mnem = csv_by_hex[opcode_byte]
        assert csv_mnem.startswith(expected_family), (
            f"CSV says 0x{opcode_byte:02x} is '{csv_mnem}' "
            f"but expected_family is '{expected_family}'"
        )
        # envydis side — pad to 8 bytes so envydis sees a full instruction
        blob = bytes([opcode_byte, 0x10, 0x05, 0, 0, 0, 0, 0])
        listing = _run_envydis(envydis_binary, "fuc5", blob, tmp_path)
        mnemonics = _extract_mnemonics(listing)
        assert expected_family in mnemonics, (
            f"envydis on 0x{opcode_byte:02x} produced: {mnemonics}, "
            f"expected '{expected_family}' substring. Listing:\n{listing}"
        )

    @pytest.mark.xfail(reason=(
        "Validation finding: opcodes.csv claims 0x18/0x58/0x98 are "
        "andb8/16/32 per envydis/falcon.c:tabsi citation, but envydis "
        "itself disassembles these bytes as 'ld b8/16/32 D[reg+imm]'. "
        "Either our envydis-source-row citation is wrong (likely — "
        "the and-family lives at different opcode bytes) or there's "
        "an addressing-mode bit we're missing. M3 work should reconcile."
    ))
    def test_csv_diverges_from_envydis_on_18(self, envydis_binary,
                                              csv_by_hex, tmp_path):
        """Known divergence: 0x18 is 'ld' per envydis, not 'andb8'.
        Test is xfail so the divergence is recorded but doesn't block CI."""
        if 0x18 not in csv_by_hex:
            pytest.skip("0x18 not in opcodes.csv")
        csv_mnem = csv_by_hex[0x18]
        blob = bytes([0x18, 0x10, 0x0F, 0, 0, 0, 0, 0])
        listing = _run_envydis(envydis_binary, "fuc5", blob, tmp_path)
        mnemonics = _extract_mnemonics(listing)
        # Will fail because CSV says 'andb8' but envydis says 'ld'
        assert csv_mnem.split('b')[0] in mnemonics, (
            f"CSV mnemonic '{csv_mnem}' disagrees with envydis: "
            f"{mnemonics}. Listing:\n{listing}"
        )

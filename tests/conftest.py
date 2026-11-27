"""Pytest fixtures for ghidra-falcon tests."""

import os
import struct
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
# Set GHIDRA_INSTALL_DIR to a Ghidra install; tests that need sleigh skip
# when it is unset or does not contain support/sleigh.
_GHIDRA_ENV = os.environ.get("GHIDRA_INSTALL_DIR")
GHIDRA_INSTALL_DIR = Path(_GHIDRA_ENV) if _GHIDRA_ENV else None
CORPUS_DIR = REPO_ROOT / "tests" / "corpus"


@pytest.fixture(scope="session")
def ghidra_install_dir():
    if GHIDRA_INSTALL_DIR is None:
        pytest.skip("GHIDRA_INSTALL_DIR is not set")
    if not (GHIDRA_INSTALL_DIR / "support" / "sleigh").exists():
        pytest.skip(f"GHIDRA_INSTALL_DIR: no support/sleigh under {GHIDRA_INSTALL_DIR}")
    return GHIDRA_INSTALL_DIR


@pytest.fixture(scope="session")
def sleigh_languages_dir():
    return REPO_ROOT / "data" / "languages"


@pytest.fixture
def corpus_dir():
    return CORPUS_DIR


@pytest.fixture
def synthetic_falcon_blob(tmp_path):
    """Tiny synthetic Falcon blob exercising representative M1 sized-arith
    opcodes from envydis/falcon.c (tabsi).

    Each `imm8` form is 3 bytes: opcode + reg byte (rA|rB nibble pack) + imm8.
    The exact register-byte packing is per-envydis; for byte-frequency
    coverage purposes we just need the leading opcode byte to land in the
    opcode table.
    """
    blob = b''
    # b8 / b16 / b32 sized arith (imm8 form) — opcode + reg + imm8
    blob += bytes([0x10, 0x10, 0x05])  # addb8  rA, rB, 5
    blob += bytes([0x50, 0x21, 0x10])  # addb16 rA, rB, 16
    blob += bytes([0x90, 0x32, 0x40])  # addb32 rA, rB, 64
    blob += bytes([0x12, 0x10, 0x01])  # subb8
    blob += bytes([0x52, 0x21, 0x02])  # subb16
    blob += bytes([0x92, 0x32, 0x04])  # subb32
    blob += bytes([0x18, 0x10, 0x0F])  # andb8
    blob += bytes([0x58, 0x21, 0xFF])  # andb16
    blob += bytes([0x98, 0x32, 0x55])  # andb32

    blob_path = tmp_path / "synthetic_m1_falcon.bin"
    with open(blob_path, 'wb') as f:
        f.write(blob)
    return str(blob_path)

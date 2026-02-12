"""Tests for the decode coverage analysis tool."""

import sys
from pathlib import Path

import pytest

TEST_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TEST_DIR.parent
SCRIPTS_DIR = PROJECT_DIR / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
from decode_coverage import load_opcode_table, analyze_file  # noqa: E402


class TestOpcodeTable:
    """Verify opcode table loading from docs/opcodes.csv."""

    def test_opcode_table_loads(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        assert len(table) > 0, "Opcode table should not be empty"

    def test_opcode_table_has_m1_ops(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # M1 sized-arith opcodes from envydis/falcon.c (tabsi)
        assert 0x10 in table, "addb8 should be in table"
        assert 0x50 in table, "addb16 should be in table"
        assert 0x90 in table, "addb32 should be in table"
        assert 0x12 in table, "subb8 should be in table"
        assert 0x18 in table, "andb8 should be in table"

    def test_nonexistent_csv_returns_empty(self):
        table = load_opcode_table('/nonexistent/path.csv')
        assert table == {}


class TestSyntheticBlobCoverage:
    """Test decode coverage on the synthetic M1 blob."""

    def test_synthetic_blob_known_opcodes(self, synthetic_falcon_blob):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        result = analyze_file(synthetic_falcon_blob, table)
        assert result is not None
        name, total, known, unknown = result
        # The blob is 9 instructions * 3 bytes = 27 bytes.
        # The 9 opcode bytes (positions 0, 3, 6, ...) should all match the
        # table. Operand bytes may or may not coincide with table entries.
        assert total == 27
        # At minimum, 9 of the 27 bytes should be known opcodes.
        assert known >= 9, (
            f"Expected >=9 known bytes, got {known}. "
            f"Unknown byte values: {[hex(b) for b in sorted(unknown)]}"
        )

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

    def test_opcode_table_has_m2_ops(self):
        """M2 — encoding-completeness additions.

        Verifies the wide-immediate mov forms, two-register byte2-subop arith,
        and bitfield/extract/divide/modulo imm8/imm16 families landed in the
        opcode table.  Encoding bytes from envydis/falcon.c (tabsi+tabm).
        """
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # Wide-immediate mov family (F_FUC5P) — falcon.c:358-360, 512.
        assert 0x00 in table, "mov reg, simm8 (F_FUC5P) should be in table"
        assert 0x40 in table, "mov reg, simm16 (F_FUC5P) should be in table"
        assert 0x80 in table, "mov reg, simm24 (F_FUC5P) should be in table"
        assert 0xd0 in table, "mov reg, imm32 (F_FUC5P) should be in table"
        # 2-register byte2-subop sized arith family — falcon.c:445-453.
        assert 0x3b in table, "b8 reg-reg add/sub/... should be in table"
        assert 0x7b in table, "b16 reg-reg add/sub/... should be in table"
        assert 0xbb in table, "b32 reg-reg add/sub/... should be in table"
        # Bitfield / extract / divide / modulo (imm8 + imm16 variants).
        for op in (0xc3, 0xc7, 0xc8, 0xcb, 0xcc, 0xcd,
                   0xe3, 0xe7, 0xeb, 0xec, 0xed):
            assert op in table, f"opcode {hex(op)} should be in table"

    def test_opcode_table_has_m2c_ops(self):
        """M2c — additional encoding completeness from
        envytools envydis/falcon.c.

        Verifies the sub-op-encoded imm-arith family (0xf0/0xf1), the
        F_FUC5P 2-byte sized load/store group (0x20/0x60/0xa0 store;
        0x3f/0x7f/0xbf load), the sp-offset load family (0x34/0x74/0xb4
        and 0x3a/0x7a/0xba), the 0x36/0x76/0xb6 imm-form sized arith
        rows, and the F_FUC5P mpop family at 0xfb plus call-FIMM16 at
        0xf3 and bra-imm16 at 0xf5 landed in the opcode table.
        """
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # tabm 0xf0/0xf1 sub-op-encoded imm arith (falcon.c:526).
        assert 0xf0 in table, "0xf0 sub-op imm8 family should be in table"
        assert 0xf1 in table, "0xf1 sub-op imm16 family should be in table"
        # F_FUC5P 2-byte sized store/load (falcon.c:380, 482).
        for op in (0x20, 0x60, 0xa0, 0x3f, 0x7f, 0xbf):
            assert op in table, f"opcode {hex(op)} should be in table"
        # SP-relative imm/reg load (falcon.c:406, 442).
        for op in (0x34, 0x74, 0xb4, 0x3a, 0x7a, 0xba):
            assert op in table, f"opcode {hex(op)} should be in table"
        # 0x36-family imm-form sized arith (falcon.c:411).
        for op in (0x36, 0x76, 0xb6):
            assert op in table, f"opcode {hex(op)} should be in table"
        # F_FUC5P mpop family / call FIMM16 / bra-imm16 / 0xf4-only
        # add-sp / bset/bclr/btgl FLAGS (falcon.c:583, 586, 591-593, 632).
        assert 0xfb in table, "mpop family (F_FUC5P) should be in table"
        assert 0xf3 in table, "call FIMM16 (F_FUC5P) should be in table"
        assert 0xf5 in table, "bra-imm16 should be in table"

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

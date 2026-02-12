"""End-to-end test: sleigh -a data/languages must compile cleanly."""

import subprocess


def test_sleigh_compiles_cleanly(ghidra_install_dir, sleigh_languages_dir):
    """Every .slaspec under data/languages compiles with zero errors.

    We require returncode 0 and stdout claiming both languages compiled.
    Warnings (e.g. unused subtables) are tolerated.
    """
    result = subprocess.run(
        [str(ghidra_install_dir / "support" / "sleigh"),
         "-a", str(sleigh_languages_dir)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, (
        f"sleigh -a failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert "2 languages successfully compiled" in result.stdout, (
        f"Expected '2 languages successfully compiled' in stdout, got:\n"
        f"{result.stdout}"
    )

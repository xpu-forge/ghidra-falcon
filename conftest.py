"""Shared test configuration.

`FALCON_REQUIRE_TOOLS=1` turns a skip caused by a missing tool into a failure.

The tests that carry the real weight -- the decode differential against
envydis, across both variants -- skip themselves when envydis, pypcode or a
compiled `.sla` is absent. That is right for a laptop and wrong for CI, where
the tools are installed on purpose: a box that quietly lost one of them would
otherwise report a full green run having checked nothing. CI sets this, so a
missing tool is reported as a broken environment rather than absorbed.
"""
import os

import pytest

_REQUIRE = os.environ.get("FALCON_REQUIRE_TOOLS") not in (None, "", "0")


@pytest.hookimpl(hookwrapper=True, trylast=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if not _REQUIRE:
        return
    report = outcome.get_result()
    if report.skipped and getattr(report, "longrepr", None):
        reason = str(report.longrepr[2] if isinstance(report.longrepr, tuple)
                     else report.longrepr)
        if any(k in reason.lower() for k in
               ("envydis", "pypcode", "not compiled", "ghidra_install_dir",
                "not installed", "unavailable", "missing")):
            report.outcome = "failed"
            report.longrepr = (
                f"{reason}\n\nFALCON_REQUIRE_TOOLS=1: a tool-dependent test "
                f"skipped. In CI these tools are installed deliberately, so a "
                f"skip here means the environment is broken, not that the test "
                f"is inapplicable.")

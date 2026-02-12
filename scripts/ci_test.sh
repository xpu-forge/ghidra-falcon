#!/bin/bash
# CI test runner for the Falcon Ghidra extension.
#
# Validates Sleigh files exist, runs Python tests, checks decode coverage.
#
# Usage:
#     ./scripts/ci_test.sh
#
# Exit codes:
#     0 - All checks passed
#     1 - One or more checks failed

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
LANG_DIR="$PROJECT_DIR/data/languages"

PASS=0
FAIL=0
ERRORS=""

check() {
    local desc="$1"
    shift
    echo -n "  $desc ... "
    if "$@" >/dev/null 2>&1; then
        echo "OK"
        ((PASS++))
    else
        echo "FAIL"
        ((FAIL++))
        ERRORS="$ERRORS\n  - $desc"
    fi
}

file_exists() {
    [ -f "$1" ]
}

echo "========================================"
echo "ghidra-falcon - CI Tests"
echo "========================================"
echo ""

echo "[1/3] Checking Sleigh language files..."
EXPECTED_SLASPECS=(
    falcon_fuc4
    falcon_fuc5
)
EXPECTED_SINCS=(
    falcon_base
    falcon_alu
    falcon_memory
    falcon_flow
    falcon_io
    falcon_crypt
    falcon_misc
)

for spec in "${EXPECTED_SLASPECS[@]}"; do
    check "$spec.slaspec exists" file_exists "$LANG_DIR/${spec}.slaspec"
done
for sinc in "${EXPECTED_SINCS[@]}"; do
    check "$sinc.sinc exists" file_exists "$LANG_DIR/${sinc}.sinc"
done
echo ""

echo "[2/3] Running Python tests..."
echo -n "  pytest ... "
cd "$PROJECT_DIR"
if python3 -m pytest tests/ -q 2>&1; then
    echo "OK"
    ((PASS++))
else
    echo "FAIL"
    ((FAIL++))
    ERRORS="$ERRORS\n  - pytest failed"
fi
echo ""

echo "[3/3] Running decode coverage check..."
echo -n "  decode_coverage.py ... "
COVERAGE_OUTPUT=$(python3 "$SCRIPT_DIR/decode_coverage.py" 2>&1) || true
if echo "$COVERAGE_OUTPUT" | grep -qE "(OVERALL|no corpus yet)"; then
    echo "OK"
    ((PASS++))
else
    echo "FAIL"
    ((FAIL++))
    ERRORS="$ERRORS\n  - decode_coverage.py produced no results"
fi
echo ""

TOTAL=$((PASS + FAIL))
echo "========================================"
echo "Results: $PASS/$TOTAL passed, $FAIL failed"
echo "========================================"
if [ "$FAIL" -gt 0 ]; then
    echo -e "\nFailures:$ERRORS"
    exit 1
else
    echo "All checks passed."
    exit 0
fi

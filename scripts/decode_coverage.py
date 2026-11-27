#!/usr/bin/env python3
"""Track decode coverage of Falcon firmware blobs.

Falcon firmware ships as raw binary (no ELF container in most images
extracted from /lib/firmware/nvidia or via nvflash). Instructions are
variable-length (16/24/32/40 bits) with the opcode in byte 0.

Since we can't trivially walk variable-length instructions without a real
disassembler, this script does a first-byte-frequency analysis: for every
byte in the corpus, treat byte position 0 as a candidate opcode and check
whether it appears in `docs/opcodes.csv`. This over-counts (most bytes are
operand bytes, not opcode bytes) but rises monotonically as we add
constructors, so it's a useful progress signal.

For ground-truth decode coverage on a real firmware, use Ghidra: import
the binary, run scripts/DumpUnknown.java in headless mode, and check the
UNKNOWN count.

Usage:
    python3 decode_coverage.py <firmware-dir>
    FALCON_FIRMWARE_DIR=<firmware-dir> python3 decode_coverage.py
    python3 decode_coverage.py --csv-output
"""

import argparse
import csv
import os
import sys


def load_opcode_table(csv_path):
    """Load known opcodes from docs/opcodes.csv."""
    opcodes = {}
    if not os.path.exists(csv_path):
        return opcodes
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                opc = int(row['hex'], 16)
                opcodes[opc] = row['mnemonic']
            except (ValueError, KeyError):
                continue
    return opcodes


def analyze_file(filepath, opcode_table):
    """Return (basename, total_bytes, known_byte_positions, unknown_byte_values)."""
    try:
        with open(filepath, 'rb') as f:
            data = f.read()
    except OSError:
        return None

    total = len(data)
    if total == 0:
        return None

    known = 0
    unknown_values = set()
    for b in data:
        if b in opcode_table:
            known += 1
        else:
            unknown_values.add(b)
    return (os.path.basename(filepath), total, known, unknown_values)


def main():
    parser = argparse.ArgumentParser(
        description='Falcon firmware first-byte-frequency decode metric.')
    parser.add_argument('directory', nargs='?', default=os.environ.get('FALCON_FIRMWARE_DIR'),
                        help='Directory containing firmware blobs (default: $FALCON_FIRMWARE_DIR)')
    parser.add_argument('--csv-output', action='store_true',
                        help='Output results as CSV')
    parser.add_argument('--opcodes', default=None,
                        help='Path to opcodes.csv (default: docs/opcodes.csv)')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    opcodes_path = args.opcodes or os.path.join(project_dir, 'docs', 'opcodes.csv')
    opcode_table = load_opcode_table(opcodes_path)
    if not opcode_table:
        print(f"Warning: No opcodes loaded from {opcodes_path}", file=sys.stderr)

    search_dir = args.directory
    if not search_dir:
        print("Note: no firmware directory given; pass one or set FALCON_FIRMWARE_DIR "
              "(no corpus yet)", file=sys.stderr)
        sys.exit(0)
    if not os.path.isabs(search_dir):
        search_dir = os.path.join(project_dir, search_dir)

    if not os.path.isdir(search_dir):
        print(f"Note: directory not found: {search_dir} (no corpus yet)", file=sys.stderr)
        sys.exit(0)

    bin_files = sorted(f for f in os.listdir(search_dir)
                       if f.endswith(('.bin', '.fw', '.img', '.elf')))
    if not bin_files:
        print(f"No firmware files in {search_dir} (no corpus yet)", file=sys.stderr)
        sys.exit(0)

    grand_total = 0
    grand_known = 0
    results = []

    for fname in bin_files:
        result = analyze_file(os.path.join(search_dir, fname), opcode_table)
        if result is None:
            continue
        name, total, known, unknown = result
        rate = 100.0 * known / total
        results.append((name, total, known, rate, unknown))
        grand_total += total
        grand_known += known

    if args.csv_output:
        writer = csv.writer(sys.stdout)
        writer.writerow(['file', 'total_bytes', 'known_byte_positions',
                         'unknown_byte_values', 'first_byte_match_pct'])
        for name, total, known, rate, unknown in results:
            writer.writerow([name, total, known, len(unknown), f'{rate:.1f}'])
        if grand_total > 0:
            writer.writerow(['TOTAL', grand_total, grand_known, '',
                             f'{100.0 * grand_known / grand_total:.1f}'])
    else:
        print(f"Decode Coverage Report (first-byte match — approximate)")
        print(f"Opcodes table: {len(opcode_table)} known opcodes from {opcodes_path}")
        print(f"{'=' * 72}")
        print(f"{'File':<40s} {'Bytes':>8s} {'Known':>7s} {'Rate':>7s}")
        print(f"{'-' * 72}")
        for name, total, known, rate, unknown in results:
            print(f"{name:<40s} {total:>8d} {known:>7d} {rate:>6.1f}%")
        print(f"{'=' * 72}")
        if grand_total > 0:
            grand_rate = 100.0 * grand_known / grand_total
            print(f"{'OVERALL':<40s} {grand_total:>8d} {grand_known:>7d} "
                  f"{grand_rate:>6.1f}%")


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Analyze opcode-byte frequency across Falcon firmware files.

For each byte in each firmware file, treat it as a candidate opcode byte
and tally. Cross-reference against `docs/opcodes.csv` for mnemonic names.

Note: Falcon instructions are variable-length, so this is a byte-frequency
estimate, not a true opcode count. Use Ghidra headless analysis with
scripts/DumpUnknown.java for ground-truth opcode tally.

Usage:
    python3 opcode_frequency.py <firmware-dir>
    FALCON_FIRMWARE_DIR=<firmware-dir> python3 opcode_frequency.py
    python3 opcode_frequency.py --csv
    python3 opcode_frequency.py --top 30
"""

import argparse
import csv
import os
import sys
from collections import Counter


def load_opcode_names(project_dir):
    """Load mnemonic names from docs/opcodes.csv."""
    names = {}
    csv_path = os.path.join(project_dir, 'docs', 'opcodes.csv')
    if not os.path.exists(csv_path):
        return names
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                opc = int(row['hex'], 16)
                names[opc] = row['mnemonic']
            except (ValueError, KeyError):
                continue
    return names


def main():
    parser = argparse.ArgumentParser(
        description='Falcon firmware byte-frequency analysis (opcode candidates).')
    parser.add_argument('directory', nargs='?', default=os.environ.get('FALCON_FIRMWARE_DIR'),
                        help='Directory containing firmware blobs (default: $FALCON_FIRMWARE_DIR)')
    parser.add_argument('--csv', action='store_true', help='Output as CSV')
    parser.add_argument('--top', type=int, default=20,
                        help='Show top N most common byte values (default: 20)')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    opcode_names = load_opcode_names(project_dir)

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

    fw_files = sorted(f for f in os.listdir(search_dir)
                      if f.endswith(('.bin', '.fw', '.img', '.elf')))
    if not fw_files:
        print(f"No firmware files in {search_dir} (no corpus yet)", file=sys.stderr)
        sys.exit(0)

    overall = Counter()
    file_count = 0

    for fname in fw_files:
        filepath = os.path.join(search_dir, fname)
        try:
            with open(filepath, 'rb') as f:
                data = f.read()
        except OSError:
            continue
        overall.update(data)
        file_count += 1

    if args.csv:
        writer = csv.writer(sys.stdout)
        writer.writerow(['byte_hex', 'mnemonic', 'count', 'percentage'])
        total = sum(overall.values())
        for byte_val, count in overall.most_common():
            name = opcode_names.get(byte_val, '???')
            pct = 100.0 * count / total if total else 0
            writer.writerow([f'0x{byte_val:02X}', name, count, f'{pct:.2f}'])
        return

    total = sum(overall.values())
    print(f"Byte-Frequency Report (Falcon firmware)")
    print(f"  Files analyzed: {file_count} firmware blob(s)")
    print(f"  Total bytes: {total}")
    print(f"  Unique byte values: {len(overall)}")
    print()

    print(f"Top {args.top} byte values (likely-opcode candidates):")
    print(f"  {'Byte':<6s} {'Mnemonic':<14s} {'Count':>8s} {'Pct':>7s}")
    print(f"  {'-' * 40}")
    for byte_val, count in overall.most_common(args.top):
        name = opcode_names.get(byte_val, '???')
        pct = 100.0 * count / total if total else 0
        print(f"  0x{byte_val:02X}   {name:<14s} {count:>8d} {pct:>6.1f}%")


if __name__ == '__main__':
    main()

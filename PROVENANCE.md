<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# Provenance

This file records where the instruction encodings in this module came from.
For a reverse-engineering project that matters more than it does in most
codebases, both for licence hygiene and so that anyone correcting an encoding
knows what the original claim rested on.

## References consulted

The projects and documents below were consulted as references — for
cross-checking a decode, resolving an ambiguity in vendor documentation, or
confirming that an interpretation was plausible. They are listed for the
reader's benefit and to acknowledge the work.

- [envytools](https://github.com/envytools/envytools) — MIT
- [`marysaka/ghidra_falcon`](https://github.com/marysaka/ghidra_falcon) — ISC

## Citations

Constructor comments of the form `falcon.c:tab<name>:<line>`, the `source`
column of `docs/opcodes.csv`, and the row references in `PLAN.md` and
`docs/ENCODING.md` name the envydis row that an encoding was checked
against. They record where to look to verify a decode.

## Licence

This module is AGPL-3.0-or-later; see LICENSE.

## Validation status

**Decode** is validated against `envydis` across the whole byte0 × byte1 space
for both variants — 65536 sequences each, compared on mnemonic, instruction
length and operand selection. That is a strong check and it is the one a
reference disassembler can give.

**Semantics are not validated by it**, because envydis has none: it decodes and
prints, and two different readings of an instruction's effect produce the same
listing. Where vendor documentation specifies an effect, the constructor follows
it and cites the file. Where it does not — the multi-register stack family has
no upstream documentation at all — the semantics are *derived from shipped
firmware*, the derivation is written next to the constructor, and it is pinned
twice: by p-code assertions in `tests/test_pypcode_vs_envydis.py` and by a
conformance firmware in the downstream rehost that computes an independently
derivable answer.

Derived semantics have been wrong here before and corrected; see the header of
`data/languages/falcon_stack.sinc` for a worked example, including how the first
derivation went wrong and what made the second one safe. Treat anything marked
as derived as a claim with evidence attached, not as documentation.

## Contributing

Anyone adding or correcting an encoding must say how they established it —
see CONTRIBUTING.md. Contributions derived from differently-licensed projects
may require an attribution notice, and in some cases cannot be accepted.

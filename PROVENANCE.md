<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# Provenance

This file lists the references used while working on this module and records
how far its validation goes, so that anyone correcting an encoding knows what
the current claim rests on.

## How this module was written

The SLEIGH, the compiler spec, the analyzer and the emulator support were
written from scratch, from published Falcon documentation and from the
behaviour of shipped firmware. No code, instruction tables, SLEIGH, decoder
logic or other material was copied, transcribed or machine-translated from
envytools, `marysaka/ghidra_falcon` or any other project. Where this module
agrees with an existing tool, that is the same hardware being described, not
shared lineage.

The projects below were consulted as references -- to cross-check a decode or
to resolve an ambiguity -- and `envydis` is the oracle the tests compare
against. They are listed to acknowledge that work and so a reader can see
what each decode was checked against.

## References

- [envytools](https://github.com/envytools/envytools) — MIT. `envydis` is the
  decode oracle in the tests.
- [`marysaka/ghidra_falcon`](https://github.com/marysaka/ghidra_falcon) — ISC

Constructor comments of the form `falcon.c:tab<name>:<line>`, the `source`
column of `docs/opcodes.csv`, and the row references in `PLAN.md` and
`docs/ENCODING.md` name the envydis row an encoding corresponds to, so a
decode can be checked against it.

This module is AGPL-3.0-or-later; see LICENSE.

## Validation status

**Decode** is validated against `envydis` across the whole byte0 × byte1 space
for both variants — 65536 sequences each, compared on mnemonic, instruction
length and operand selection. That is a strong check and it is the one a
reference disassembler can give.

**Semantics are not validated by it**, because envydis has none: it decodes and
prints, and two different readings of an instruction's effect produce the same
listing. Where documentation specifies an effect, the constructor follows
it and cites the file. Where it does not — the multi-register stack family has
no upstream documentation at all — the semantics are *derived from shipped
firmware*, the derivation is written next to the constructor, and it is pinned
by p-code assertions in `tests/test_pypcode_vs_envydis.py`.

Derived semantics have been wrong here before and corrected; see the header of
`data/languages/falcon_stack.sinc` for a worked example, including how the first
derivation went wrong and what made the second one safe. Treat anything marked
as derived as a claim with evidence attached, not as documentation.

## Contributing

Anyone adding or correcting an encoding must say how they established it —
see CONTRIBUTING.md. Contributions derived from differently-licensed projects
may require an attribution notice, and in some cases cannot be accepted.

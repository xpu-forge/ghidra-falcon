"""Mirror-image differential: our compiled SLEIGH vs envydis, on the same bytes.

`test_envydis_validation.py` notes that comparing our *disassembly* against
envydis "requires a headless Ghidra import and is the next step". It does not:
`pypcode` loads a compiled `.sla` directly, so the mirror-image diff runs in
process with no Ghidra import and no project.

Covers the defects found on 2026-09-20 by differential against envydis and
against shipped NVIDIA Pascal GP102 microcode:

  * 0xd0/0xd1 are `mov reg, imm32` (5 bytes) on fuc5. They were shadowed by
    the fuc4-only iowr/iowrs constructors, which are now gated into
    falcon_fuc4_ext.sinc. This is the first instruction of every shipped
    FECS/GPCCS image, so the shadowing mis-decoded those firmwares from byte 0.
  * 0xe0 is `mulu`, not `bra`. A stray `bra Rel16Target` constructor sat on it
    while the real branch forms were already present at 0xf4/0xf5.
  * The whole-opcode sweep must stay free of mismatches and of over-claims
    (decoding something envydis rejects).
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

pypcode = pytest.importorskip("pypcode")

REPO_ROOT = Path(__file__).resolve().parent.parent
LANGDIR = REPO_ROOT / "data" / "languages"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SIZES = {"b8", "b16", "b32"}


def _envydis() -> str:
    for p in (
        Path("/path/to/envytools/build/envydis/envydis"),
        Path.home() / ".envytools-cache/envytools/build/envydis/envydis",
        Path("/usr/local/bin/envydis"),
        Path("/opt/homebrew/bin/envydis"),
    ):
        if p.is_file():
            return str(p)
    found = shutil.which("envydis")
    if not found:
        pytest.skip("envydis not available")
    return found


@pytest.fixture(scope="module")
def ctx():
    """pypcode Context over our compiled fuc5 .sla, installed into its specfiles dir."""
    sla = LANGDIR / "falcon_fuc5.sla"
    if not sla.is_file():
        pytest.skip("falcon_fuc5.sla not compiled (run support/sleigh -a data/languages)")
    dest = Path(pypcode.SPECFILES_DIR) / "Falcon" / "data" / "languages"
    dest.mkdir(parents=True, exist_ok=True)
    for pat in ("*.sla", "*.ldefs", "*.pspec", "*.cspec"):
        for f in LANGDIR.glob(pat):
            dest.joinpath(f.name).write_bytes(f.read_bytes())
    return pypcode.Context("Falcon:LE:32:fuc5")


def envy_decode(exe: str, data: bytes, variant: str = "fuc5"):
    """-> (mnemonic, length) of the first instruction, or (None, 0)."""
    tmp = Path("/tmp/_pyp_envy.bin")
    tmp.write_bytes(data)
    out = ANSI.sub("", subprocess.run(
        [exe, "-m", "falcon", "-V", variant, "-i", str(tmp)],
        capture_output=True, text=True).stdout)
    for line in out.splitlines():
        m = re.match(r"^([0-9a-f]{8}):\s+((?:[0-9a-f]{2} )+)\s+(.*)$", line.strip())
        if not m:
            continue
        toks = m.group(3).split()
        while toks and len(toks[0]) <= 2 and toks[0].isupper():
            toks = toks[1:]                      # envydis marker column
        if not toks or toks[0].startswith("???"):
            return None, 0
        mn = toks[0] + (toks[1] if len(toks) > 1 and toks[1] in SIZES else "")
        return mn.lower(), len(m.group(2).split())
    return None, 0


def gh_decode(ctx, data: bytes):
    try:
        ins = ctx.disassemble(data, base_address=0).instructions[0]
    except Exception:
        return None, 0
    return ins.mnem.lower().replace("_", ""), ins.length


def test_register_indirect_iowr_addresses_reg_b_alone(ctx):
    """`fa 9a 00` is `iowr I[$r9] $r10`: address reg_b, value reg_a.

    This once computed `reg_b + (reg_a << 2)`, folding the value register into
    the address, so every register-indirect I/O write landed somewhere else.
    A mnemonic-and-length differential cannot catch that -- both agree on
    `iowr` and on three bytes -- and it only surfaced when a modelled
    peripheral never received its writes. The p-code is the assertion.
    """
    import pypcode
    ops = [pypcode.PcodePrettyPrinter.fmt_op(o)
           for o in ctx.translate(bytes.fromhex("fa9a00"), base_address=0).ops]
    body = " ".join(ops)
    assert "r9" in body, f"address register missing from {body}"
    # the value register must not appear inside the address computation
    store = [o for o in ops if "*[io]" in o]
    assert store, f"no io store emitted: {body}"
    assert "+" not in store[0].split("=")[0], (
        f"address is computed, not a bare register: {store[0]}")


@pytest.mark.parametrize("hexbytes,mnem,length", [
    ("d012345678", "mov",  5),   # regression: was iowr (3b) — wrong from byte 0 of real firmware
    ("d112345678", "mov",  5),   # regression: was iowrs (3b)
    ("d212345678", "mov",  5),   # control: never shadowed
    ("e0123456",   "mulu", 4),   # regression: a stray `bra` sat on the multiply opcode
    ("e1123456",   "muls", 4),
    ("c01234",     "mulu", 3),
    ("100005",     "addb8",  3),
    ("900005",     "addb32", 3),
])
def test_matches_envydis(ctx, hexbytes, mnem, length):
    data = bytes.fromhex(hexbytes)
    e_mn, e_len = envy_decode(_envydis(), data)
    g_mn, g_len = gh_decode(ctx, data)
    assert e_mn == mnem and e_len == length, f"oracle drifted: envydis says {e_mn}/{e_len}"
    assert g_mn == mnem, f"mnemonic: ours={g_mn} envydis={e_mn}"
    assert g_len == length, f"length: ours={g_len} envydis={e_len}"


def test_first_instruction_of_shipped_firmware(ctx):
    """GP102 FECS/GPCCS begin `d0 00 10 00 00` = mov $r0 0x1000, then mov $sp $r0."""
    mn, ln = gh_decode(ctx, bytes.fromhex("d000100000"))
    assert (mn, ln) == ("mov", 5), f"got {mn}/{ln} — firmware mis-decodes from byte 0"


# Forms we decode that envydis rejects, each backed by isa.rst. envydis is an
# oracle, not scripture: where it and the documentation disagree we follow the
# documentation and record why here.
#   0x39/0x79/0xb9 subop 2 = `mov` (isa.rst sized table, "39" column, v3+ units).
#   envydis rejects it; the form does not occur in shipped GP102 microcode, so
#   the disagreement is untestable against firmware and left in our favour.
DOC_BACKED_ENVYDIS_REJECTS = {(0x39, 0x02), (0x79, 0x02), (0xB9, 0x02)}


@pytest.mark.parametrize("tail", [
    bytes([0x00] * 5),
    bytes([0x12, 0x34, 0x56, 0x78, 0x9A]),
    bytes([0xFF] * 5),
    bytes([0x01, 0x02, 0x03, 0x04, 0x05]),
    bytes([0x0A, 0x0B, 0x0C, 0x0D, 0x0E]),
])
def test_no_mismatches_or_overclaims_across_opcode_space(ctx, tail):
    """Full byte0 sweep: never disagree with envydis, never decode what it rejects."""
    exe = _envydis()
    mismatches, overclaims = [], []
    for op in range(256):
        data = bytes([op]) + tail
        e_mn, _ = envy_decode(exe, data)
        g_mn, _ = gh_decode(ctx, data)
        if g_mn and not e_mn:
            if (op, tail[1]) in DOC_BACKED_ENVYDIS_REJECTS:
                continue
            overclaims.append((hex(op), hex(tail[1]), g_mn))
        elif e_mn and g_mn and e_mn != g_mn:
            mismatches.append((hex(op), e_mn, g_mn))
    assert not mismatches, f"decode conflicts vs envydis: {mismatches}"
    assert not overclaims, f"decoded opcodes envydis rejects: {overclaims}"


# ---------------------------------------------------------------------------
# Both variants, and lengths as well as mnemonics.
#
# The sweep above compares mnemonics only and runs on fuc5 alone. Both gaps
# were real: a wrong *length* desynchronises the instruction stream from that
# point on, and fuc4 -- which shares every .sinc file with fuc5, so it inherits
# every change made for fuc5 -- had never been differentially checked at all.
# The first program ever executed on fuc4 drifted one byte at its fourth
# instruction and ran garbage from there.
# ---------------------------------------------------------------------------

def _ctx_for(variant: str):
    sla = LANGDIR / f"falcon_{variant}.sla"
    if not sla.is_file():
        pytest.skip(f"falcon_{variant}.sla not compiled")
    dest = Path(pypcode.SPECFILES_DIR) / "Falcon" / "data" / "languages"
    dest.mkdir(parents=True, exist_ok=True)
    for pat in ("*.sla", "*.ldefs", "*.pspec", "*.cspec"):
        for f in LANGDIR.glob(pat):
            dest.joinpath(f.name).write_bytes(f.read_bytes())
    return pypcode.Context(f"Falcon:LE:32:{variant}")


@pytest.mark.parametrize("variant", ["fuc4", "fuc5"])
@pytest.mark.parametrize("tail", [
    bytes([0x00] * 5),
    bytes([0x12, 0x34, 0x56, 0x78, 0x9A]),
    bytes([0xFF] * 5),
    bytes([0x17, 0x9F, 0x00, 0x04, 0x05]),
])
def test_decode_length_matches_envydis(variant, tail):
    """A wrong length is worse than a wrong mnemonic: it desynchronises.

    Everything after a mis-sized instruction is decoded from the wrong offset,
    so one bad length turns the rest of the image into noise. The sweep that
    checks only mnemonics cannot see it.
    """
    exe = _envydis()
    ctx = _ctx_for(variant)
    bad = []
    for op in range(256):
        data = bytes([op]) + tail
        e_mn, e_len = envy_decode(exe, data, variant=variant)
        g_mn, g_len = gh_decode(ctx, data)
        if e_mn and g_mn and e_len != g_len:
            bad.append((hex(op), e_mn, e_len, g_mn, g_len))
    assert not bad, (
        f"{variant}: length disagreements vs envydis "
        f"(op, envydis mnem/len, ours mnem/len): {bad}")


@pytest.mark.parametrize("tail", [
    bytes([0x00] * 5),
    bytes([0x17, 0x9F, 0x00, 0x04, 0x05]),
    bytes([0xFF] * 5),
])
def test_fuc4_mnemonics_match_envydis(tail):
    exe = _envydis()
    ctx = _ctx_for("fuc4")
    mismatches = []
    for op in range(256):
        data = bytes([op]) + tail
        e_mn, _ = envy_decode(exe, data, variant="fuc4")
        g_mn, _ = gh_decode(ctx, data)
        if e_mn and g_mn and e_mn != g_mn:
            mismatches.append((hex(op), e_mn, g_mn))
    assert not mismatches, f"fuc4 decode conflicts vs envydis: {mismatches}"


# ---------------------------------------------------------------------------
# Sweep the sub-opcode space, not just byte0.
#
# The sweeps above vary byte0 across all 256 values against four fixed tails,
# so byte1 only ever takes four values -- and the sub-opcode lives in byte1's
# low nibble. Whole families were therefore never compared at all: `setp` sits
# at byte1 low nibble 8, which none of the four tails produces, and its
# constructor both mis-decoded its operands and failed to consume the byte
# carrying its flag selector.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("variant", ["fuc4", "fuc5"])
def test_subop_space_matches_envydis(variant):
    exe = _envydis()
    ctx = _ctx_for(variant)
    bad_mn, bad_len = [], []
    for op in range(256):
        for b1 in range(256):
            data = bytes([op, b1, 0x00, 0x00, 0x00, 0x00])
            e_mn, e_len = envy_decode(exe, data, variant=variant)
            g_mn, g_len = gh_decode(ctx, data)
            if not (e_mn and g_mn):
                continue
            if e_mn != g_mn:
                bad_mn.append((hex(op), hex(b1), e_mn, g_mn))
            elif e_len != g_len:
                bad_len.append((hex(op), hex(b1), e_mn, e_len, g_len))
    assert not bad_mn, f"{variant}: {len(bad_mn)} mnemonic conflicts, first 12: {bad_mn[:12]}"
    assert not bad_len, f"{variant}: {len(bad_len)} length conflicts, first 12: {bad_len[:12]}"


# ---------------------------------------------------------------------------
# Compare the register operands, and their order.
#
# The sweeps above compare mnemonic and length. Neither notices a constructor
# that names the right registers in the wrong roles -- and the whole 0xfd
# family did: `or $r10 $r9` wrote r9 and left r10 alone, because the
# destination is byte1's high nibble and the constructors used the low one.
#
# The cost of not checking: GP102 FECS builds its MMIO control word with
# `or $r10 $r9` to set the GO bit. With the operands reversed the bit never
# reached the control word, every MMIO request was issued without it, and the
# firmware polled a register that could never change. It looked like a missing
# peripheral model for as long as nobody compared operands.
# ---------------------------------------------------------------------------

def _regs(text: str):
    """The register numbers an operand string mentions, in order."""
    return re.findall(r"\br(\d+)\b", text.replace("$", ""))


def gh_decode_full(ctx, data: bytes):
    try:
        ins = ctx.disassemble(data, base_address=0).instructions[0]
    except Exception:
        return None, ""
    return ins.mnem.lower().replace("_", ""), str(ins.body)


def envy_decode_full(exe: str, data: bytes, variant: str = "fuc5"):
    tmp = Path("/tmp/_pyp_envy_full.bin")
    tmp.write_bytes(data)
    out = ANSI.sub("", subprocess.run(
        [exe, "-m", "falcon", "-V", variant, "-i", str(tmp)],
        capture_output=True, text=True).stdout)
    for line in out.splitlines():
        m = re.match(r"^[0-9a-f]{8}:\s+((?:[0-9a-f]{2} )+)\s+(.*)$", line.strip())
        if not m:
            continue
        toks = m.group(2).split()
        while toks and len(toks[0]) <= 2 and toks[0].isupper():
            toks = toks[1:]
        if not toks or toks[0].startswith("???"):
            return None, ""
        return toks[0].lower(), " ".join(toks[1:])
    return None, ""


@pytest.mark.parametrize("variant", ["fuc4", "fuc5"])
def test_register_operands_and_their_order_match_envydis(variant):
    exe = _envydis()
    ctx = _ctx_for(variant)
    bad = []
    for op in range(256):
        for b1 in (0x12, 0xa9, 0x34, 0x7b):
            data = bytes([op, b1, 0x00, 0x00, 0x00, 0x00])
            e_mn, e_ops = envy_decode_full(exe, data, variant=variant)
            g_mn, g_ops = gh_decode_full(ctx, data)
            if not (e_mn and g_mn) or e_mn != g_mn:
                continue          # mnemonic conflicts are the other tests' job
            e_r, g_r = _regs(e_ops), _regs(g_ops)
            # Only compare where both name registers; a constructor may render
            # an operand envydis spells differently (an immediate, a flag name).
            if e_r and g_r and e_r != g_r:
                bad.append((hex(op), hex(b1), e_mn, e_ops.strip(), g_ops.strip()))
    assert not bad, (
        f"{variant}: {len(bad)} operand-order/selection conflicts, "
        f"first 10: {bad[:10]}")


# ---------------------------------------------------------------------------
# The multi-register stack family: semantics, not decode.
#
# envydis carries no semantics for these, so a differential against it cannot
# say anything about them -- both readings of `mpush $rN` produce the same
# mnemonic and the same length. The p-code is where the claim lives, and it is
# worth asserting here rather than only in a downstream firmware test: a wrong
# count or a wrong order still balances sp, so neither crashes.
# ---------------------------------------------------------------------------

def _ops(ctx, hexbytes):
    """The p-code of the FIRST instruction in `hexbytes`, and only that.

    pypcode translates as much of the buffer as it can, so trailing bytes decode
    as further instructions whose ops would otherwise be mixed in -- which is
    how a 3-byte form fed 4 bytes picks up a second `sext` and defeats an
    ordering assertion. Each instruction opens with an IMARK; stop at the
    second.
    """
    ops = [pypcode.PcodePrettyPrinter.fmt_op(o)
           for o in ctx.translate(bytes.fromhex(hexbytes), base_address=0).ops]
    marks = [i for i, o in enumerate(ops) if o.startswith("IMARK")]
    return ops[:marks[1]] if len(marks) > 1 else ops


@pytest.mark.parametrize("hexbytes,highest", [
    ("f902", 0),    # mpush $r0 -- one word, not zero
    ("f912", 1),
    ("f932", 3),
    ("f982", 8),    # the form every framed function in GP102 FECS opens with
    ("f9f2", 15),
])
def test_mpush_saves_r0_through_the_named_register(ctx, hexbytes, highest):
    """The operand names the HIGHEST register saved, so N+1 words go down.

    `mpush $r0` saving nothing would leave a leaf function free to clobber the
    caller's r0, and GP102 FECS has functions that open `mpush $r0` and then
    immediately write r0.
    """
    ops = _ops(ctx, hexbytes)
    words = highest + 1
    assert f"sp = sp - {hex(words * 4)}" in ops, (
        f"expected sp to drop by {words} words, got {ops[:2]}")
    stored = {o.split("= ")[-1] for o in ops if o.startswith("*[dmem]")}
    assert stored == {f"r{i}" for i in range(words)}, (
        f"stored {sorted(stored)}")


@pytest.mark.parametrize("hexbytes,highest", [
    ("fb10", 1),
    ("fb30", 3),
    ("fb80", 8),
])
def test_mpop_mirrors_mpush(ctx, hexbytes, highest):
    ops = _ops(ctx, hexbytes)
    words = highest + 1
    assert f"sp = sp + {hex(words * 4)}" in ops
    loaded = {o.split(" = ")[0] for o in ops if "*[dmem]" in o and o.startswith("r")}
    assert loaded == {f"r{i}" for i in range(words)}, f"loaded {sorted(loaded)}"


@pytest.mark.parametrize("hexbytes", [
    "fb130800",      # mpopaddret $r1 0x8,  simm16 form
    "fb150800",      # mpopaddret $r1 0x8,  simm8 form
    "fb832000",      # mpopaddret $r8 0x20, the shape at FECS 0x2876
])
def test_mpopaddret_reclaims_the_frame_before_taking_the_return_address(
        ctx, hexbytes):
    """The immediate is the callee's local frame, and it sits *under* the
    return address.

    Every `mpopaddret $rN imm` in GP102 FECS is paired with a prologue that
    opens `add $sp -imm` and then `mpush $rN`, so the stack from the top reads:
    saved registers, frame, return address. Applying the immediate after the
    return address has been popped reads the return from inside the frame --
    which balances sp either way, so the only symptom is returning to the wrong
    place.

    The assertion is on p-code order: the sign-extended immediate has to be
    added to sp before the load that produces the RETURN operand.
    """
    ops = _ops(ctx, hexbytes)
    ret = [o for o in ops if o.startswith("return ")]
    assert len(ret) == 1, f"expected one return, got {ret}"
    target = ret[0].split("return ", 1)[1].strip()
    load = [i for i, o in enumerate(ops)
            if o.startswith(target) and "*[dmem]" in o]
    assert len(load) == 1, f"return operand {target} not loaded once: {ops}"
    sext = [i for i, o in enumerate(ops) if "sext(" in o]
    assert sext, f"the immediate is never applied: {ops}"
    assert max(sext) < load[0], (
        "the immediate is applied after the return address is taken, so the "
        f"return comes out of the local frame:\n  " + "\n  ".join(ops))


@pytest.mark.parametrize("hexbytes", ["fb120800", "fb140800", "fb822000"])
def test_mpopadd_applies_its_immediate_and_takes_no_return(ctx, hexbytes):
    """The non-returning form: pop, then reclaim. No RETURN at all.

    The control for the test above -- it shows the ordering assertion is about
    where the return address comes from, not merely that a sext appears.
    """
    ops = _ops(ctx, hexbytes)
    assert not [o for o in ops if o.startswith("return ")], (
        f"mpopadd must not return: {ops}")
    assert [o for o in ops if "sext(" in o], f"immediate not applied: {ops}"

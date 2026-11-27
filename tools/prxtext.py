"""Text in the area code modules (area_XX_dbg.prx): find it through the PRX relocations, and move it.

Every absolute address in a PRX has a relocation, so the strings are the relocation targets that land on Shift-JIS
text in a data section: an R_MIPS_32 word (pointer tables) or a lui (HI16) + addiu/load (LO16) pair in code.
    strings(prx) -> [(vaddr, bytes)]      refs(prx) -> {target vaddr: [(kind, vaddr, lui vaddr)]}
    apply(prx, {vaddr: new bytes}) -> new prx bytes
apply() writes every string into the pool of all the module's string slots (the bytes the original strings used,
up to the next non-string byte), in place first, and re-points every reference; it fails if the pool is too small.
CLI: prxtext.py PRX   lists the strings (vaddr, refs, text).
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script  # noqa: E402

R_32, R_26, R_HI16, R_LO16 = 2, 4, 5, 6


def _ph(prx, mem=False):
    phoff, = struct.unpack_from('<I', prx, 0x1c)
    _, off, vaddr, _, filesz, memsz, _, _ = struct.unpack_from('<8I', prx, phoff)
    assert vaddr == 0
    return (off, filesz, memsz) if mem else (off, filesz)


def grow(prx, n):
    """Make the one PT_LOAD segment n bytes longer in the file, its .bss turned into file zeros (filesz = memsz =
    old filesz + n, n >= memsz - filesz). Addresses do not change; section headers and reloc tables after the
    segment move down by the inserted bytes."""
    off, filesz, memsz = _ph(prx, True)
    assert n >= memsz - filesz
    end = off + filesz
    prx = bytearray(prx[:end] + bytes(n) + prx[end:])
    phoff, = struct.unpack_from('<I', prx, 0x1c)
    struct.pack_into('<2I', prx, phoff + 16, filesz + n, filesz + n)
    shoff, = struct.unpack_from('<I', prx, 0x20)
    shnum, = struct.unpack_from('<H', prx, 0x30)
    if shoff >= end:
        shoff += n
        struct.pack_into('<I', prx, 0x20, shoff)
    for i in range(shnum):
        o, = struct.unpack_from('<I', prx, shoff + 40 * i + 16)
        if o >= end:
            struct.pack_into('<I', prx, shoff + 40 * i + 16, o + n)
    return prx


def sections(prx):
    """[(name, type, flags, vaddr, file off, size)]"""
    shoff, = struct.unpack_from('<I', prx, 0x20)
    shnum, shstr = struct.unpack_from('<HH', prx, 0x30)
    strtab = struct.unpack_from('<10I', prx, shoff + 40 * shstr)[4]
    out = []
    for i in range(shnum):
        name, typ, flags, addr, off, size = struct.unpack_from('<6I', prx, shoff + 40 * i)
        out.append((prx[strtab + name:prx.index(b'\0', strtab + name)].decode(), typ, flags, addr, off, size))
    return out


def relocs(prx):
    """[(vaddr, type)] in file order (one segment at vaddr 0)."""
    out = []
    for _, typ, _, _, off, size in sections(prx):
        if typ == 0x700000a0:
            for j in range(off, off + size, 8):
                r_off, info = struct.unpack_from('<2I', prx, j)
                assert (info >> 8) & 0xffff == 0, 'multi-segment reloc'
                out.append((r_off, info & 0xff))
    return out


def word(prx, va):
    return struct.unpack_from('<I', prx, _ph(prx)[0] + va)[0]


def refs(prx, unresolved=None):
    """{target: [(kind, vaddr, lui_vaddr)]}: kind 'w32' (word at vaddr) or 'lo' (LO16 at vaddr, its lui at lui_vaddr).
    A LO16 whose lui is not found raises, unless a list is passed as `unresolved` (BOOT.BIN keeps base registers
    across jumps): then its vaddr goes there and the caller must show it reaches no string."""
    rl = relocs(prx)
    his = {va for va, t in rl if t == R_HI16}
    out = {}
    for va, t in rl:
        w = word(prx, va)
        if t == R_32:
            out.setdefault(w, []).append(('w32', va, None))
        elif t == R_LO16:
            rs = (w >> 21) & 31
            for back in range(va - 4, max(va - 0x400, -4), -4):  # the lui that loaded rs (same basic block region)
                if back in his and (word(prx, back) >> 16) & 31 == rs:
                    hi = word(prx, back) & 0xffff
                    out.setdefault(((hi << 16) + ((w & 0xffff) ^ 0x8000) - 0x8000) & 0xffffffff, []).append(
                        ('lo', va, back))
                    break
            else:
                if unresolved is None:
                    raise ValueError('no lui for LO16 at %x' % va)
                unresolved.append(va)
    return out


def _is_text(b):
    """Shift-JIS text: at least one double-byte Japanese char, nothing script.decode() must escape but \\n."""
    s = script.decode(b[1:] if b[:1] == b'\x03' else b)  # 0x03 + text: a message for the dispatcher 0x1a32c
    jp = [c for c in s if 0x3001 <= ord(c) <= 0x9fff or 0xff01 <= ord(c) <= 0xff5e]
    s = re.sub(r'\{x[01][0-9A-F]\}', '', s)  # control bytes < 0x20 (0x0d, 0x06: format codes) are fine
    return '{x' not in s and len(jp) >= 2 and not any(
        0xff61 <= ord(c) <= 0xff9f or 0x370 <= ord(c) <= 0x4ff for c in s)  # half-width kana, Greek, Cyrillic: noise


def _data(prx):
    """[(vaddr, end)] of the allocated, non-code sections with file bytes."""
    return [(a, a + s) for n, t, f, a, o, s in sections(prx) if t == 1 and f & 2 and not f & 4 and s]


def _refs(prx, unresolved_ok):
    """refs(); LO16s without a lui are allowed only if they are exactly `unresolved_ok` (checked by hand: BOOT.BIN's
    six point into .bss)."""
    if not unresolved_ok:
        return refs(prx)
    un = []
    r = refs(prx, un)
    assert set(un) == set(unresolved_ok), 'unresolved LO16s changed: %s' % [hex(v) for v in un]
    return r


def strings(prx, unresolved_ok=(), keep=()):
    """keep: vaddrs that look like text but are data (never listed, never moved)."""
    base = _ph(prx)[0]
    rng = _data(prx)
    out = []
    for va in sorted(_refs(prx, unresolved_ok)):
        if va not in keep and any(a <= va < e for a, e in rng):
            end = prx.find(b'\0', base + va)
            b = prx[base + va:end]
            if b and _is_text(b):
                out.append((va, b))
    for i in range(len(out) - 1):  # a reference into a string (code prints its tail alone): cut it into chained pieces
        va, b = out[i]
        if va + len(b) > out[i + 1][0]:
            out[i] = (va, b[:out[i + 1][0] - va])
    return out


def chains(prx, unresolved_ok=(), keep=()):
    """{piece vaddr: next piece vaddr} for strings cut by strings() (no NUL between them: they stay together)."""
    base = _ph(prx)[0]
    return {va: va + len(b) for va, b in strings(prx, unresolved_ok, keep) if prx[base + va + len(b)] != 0}


def choices(prx):
    """[[vaddr, ...]]: NULL-terminated arrays of string pointers = choice lists (BOOT 0x728b4 lays one out as
    "a / b / c" on one line; lists too long for that in Japanese go to a vertical menu)."""
    strs = {va for va, _ in strings(prx)}
    at = {va: t for t, lst in refs(prx).items() if t in strs for kind, va, _ in lst if kind == 'w32'}
    out = []
    for va in sorted(at):
        if va - 4 in at:
            continue
        run = []
        while va in at:
            run.append(at[va])
            va += 4
        if word(prx, va) == 0:
            out.append(run)
    return out


def slots(prx, unresolved_ok=(), keep=()):
    """{vaddr: size}: each string's bytes, its NUL and the NUL padding after it (up to the next string or data)."""
    base = _ph(prx)[0]
    out = {}
    for va, b in strings(prx, unresolved_ok, keep):
        n = len(b)
        if prx[base + va + n] == 0:  # else a chained piece: its slot ends where the next piece starts
            n += 1
            while prx[base + va + n] == 0 and (va + n) % 4:
                n += 1
        out[va] = n
    return out


def apply(prx, new, unresolved_ok=(), keep=()):
    """new: {vaddr: bytes} (no NUL). Strings that fit stay where they are; the rest go into the slack of the pool."""
    prx = bytearray(prx)
    base = _ph(prx)[0]
    sl = slots(prx, unresolved_ok, keep)
    r = _refs(prx, unresolved_ok)
    inner = {t for t in r for va, n in sl.items() if va < t < va + n}
    assert not inner, 'references into the middle of a string: %s' % [hex(t) for t in inner]
    strs = dict(strings(prx, unresolved_ok, keep))
    nxt = chains(prx, unresolved_ok, keep)
    want, usl, offs = {}, {}, {}  # a unit = a head piece and the pieces chained after it, written as one string
    for h in sorted(set(sl) - set(nxt.values())):
        va, b, n = h, b'', 0
        while True:
            offs[va] = (h, len(b))
            b += new.get(va, strs[va])
            n += sl[va]
            if va not in nxt:
                break
            va = nxt[va]
        want[h], usl[h] = b + b'\0', n
    runs = []  # adjacent units merged: [start, end, [vaddrs]]
    for va in sorted(usl):
        if runs and runs[-1][1] == va:
            runs[-1][1] += usl[va]
            runs[-1][2].append(va)
        else:
            runs.append([va, va + usl[va], [va]])
    place, over, free = {}, [], []
    for start, end, vas in runs:  # compact each run in order (4-aligned: some code may read words); overflow waits
        at = start
        for va in vas:
            n = (len(want[va]) + 3) & ~3 if at + len(want[va]) < end else len(want[va])
            if at + len(want[va]) <= end:
                place[va] = at
                at += n
            else:
                over.append(va)
        if end - at >= 2:
            free.append([at, end - at])
    extra = bytearray()  # what does not fit goes after the segment's end (memsz), which grow() makes room for
    _, filesz, memsz = _ph(prx, True)
    tail = (memsz + 15) & ~15
    for va in sorted(over, key=lambda v: -len(want[v])):
        b = want[va]
        for f in sorted(free, key=lambda f: f[1]):
            if f[1] >= len(b):
                place[va] = f[0]
                n = min((len(b) + 3) & ~3, f[1])
                f[0] += n
                f[1] -= n
                break
        else:
            place[va] = tail + len(extra)
            extra += b + bytes(-len(b) % 4)
    for va, n in sl.items():  # clear the pool, then write
        prx[base + va:base + va + n] = bytes(n)
    if extra:
        prx = grow(prx, tail - filesz + len(extra))
    for va, b in want.items():
        prx[base + place[va]:base + place[va] + len(b)] = b
    place = {va: place[h] + o for va, (h, o) in offs.items()}  # every piece, from its unit's place
    luis = {}
    for va, to in place.items():
        if to == va:
            continue
        for kind, at, lui in r[va]:
            if kind == 'w32':
                struct.pack_into('<I', prx, base + at, to)
            else:
                hi, lo = (to + 0x8000) >> 16, to & 0xffff
                assert luis.setdefault(lui, hi) == hi, 'lui %x shared by targets with different high halves' % lui
                w = word(prx, lui)
                struct.pack_into('<I', prx, base + lui, (w & 0xffff0000) | hi)
                w = word(prx, at)
                struct.pack_into('<I', prx, base + at, (w & 0xffff0000) | lo)
    # a lui shared with a string that did not move (or with other data) must still give its old high half
    for va, to in place.items():
        for kind, at, lui in r[va]:
            if kind == 'lo':
                w = word(prx, lui)
                lo = word(prx, at) & 0xffff
                assert ((w & 0xffff) << 16) + (lo ^ 0x8000) - 0x8000 == to, 'ref at %x broken' % at
    for t, lst in r.items():
        if t not in place:
            for kind, at, lui in lst:
                if kind == 'lo':
                    w = word(prx, lui)
                    lo = word(prx, at) & 0xffff
                    assert (((w & 0xffff) << 16) + (lo ^ 0x8000) - 0x8000) & 0xffffffff == t, \
                        'moving a string broke the reference at %x (lui %x shared)' % (at, lui)
    return bytes(prx)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    r = refs(d)
    for va, b in strings(d):
        print('%06x %2d %s' % (va, len(r[va]), script.decode(b)))

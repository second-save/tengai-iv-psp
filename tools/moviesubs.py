"""Subtitles for the anime movies (.pmf): the original never subtitles them (docs/re/README.md §Movies).

script/moviesubs.tsv: movie <TAB> start <TAB> end <TAB> English [<TAB> box=Y | area=X,Y,W,H]    (times in seconds
from the movie start, or m:ss.s; "\\n" = next row; box=Y paints a black box from y=Y to the bottom under the line,
area= a black box at that rectangle with the line centred in it; boxes come from code (no bitmap); they hide
Japanese burnt into the video)

How: each line is pre-rendered with the game's ASCII font (white, 1 px black outline, 2 bits a pixel) into a blob
appended to BOOT.BIN's segment. Two hooks call a routine in the blob through a stub in the spare bytes the VWF
rewrite left at 0x497ec (all PC-relative: the blob words carry no relocations):
  - MpegFileOpen 0x57460 (at 0x57498): the game opens movies as "disc0:/sce_lbn0x<sector>_size0x<size>"; keep
    the sector digits (after the first 'x', up to '_') in NAME: the movie's key (sizes are not unique: kw64/kw65,
    i165e001..007);
  - the decode step (at 0x55808, after a good sceMpegAvcDecode): if a line of this movie is due at the displayed
    frame count 0x1c5558, write its pixels into the decoded frame [0x1c5544] (VRAM, 8888, 512 px stride),
    centred, 12 px above the bottom. The game decodes into the VRAM mirror 0x04374000 (bit 0x00200000), where the
    frame is stored swizzled (4 px x 8 row tiles; PPSSPP's MediaEngine writes it so and its hardware renderers read
    it so): there each pixel goes to its swizzled offset, written through the plain VRAM address. Writes go through
    the uncached alias (| 0x40000000): a real PSP's write-back data cache would otherwise keep them from the GE
    (PPSSPP has no cache, so it can't show this).
"""
import csv
import os
import struct

import mips
import vwf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, 'script', 'moviesubs.tsv')
CODE = 0x54
CAVE = (0x497ec, 0x49848)     # rest of the function vwf.BLIT replaced: dead code, no relocated words
FPS = 30000 / 1001
FRAME_NO = 0x1c5558           # frames shown since the movie started (reset 0x55d38, +1 at 0x56340)
FRAME_BUF = 0x1c5544          # buffer sceMpegAvcDecode just wrote
BOTTOM = 12
HOOKS = {0x55808: (0x8fa20040, 'bal T1'), 0x5580c: (0x8c440000, 'nop'),          # lw v0,0x40(sp); lw a0,0(v0)
         0x57498: (0x8fa50020, 'bal T2'), 0x5749c: (0x24060001, 'lw a1, 0x20(sp)')}  # lw a1,..; addiu a2,zero,1

STUB = """
T1:
  addiu sp, sp, -16
  sw ra, 0(sp)
  bal FAR
  ori t8, zero, 0
  lw ra, 0(sp)
  addiu sp, sp, 16
  lw v0, 0x40(sp)
  jr ra
  lw a0, 0(v0)
T2:
  addiu sp, sp, -16
  sw ra, 0(sp)
  bal FAR
  ori t8, zero, 1
  lw ra, 0(sp)
  jr ra
  addiu sp, sp, 16
FAR:
  move t7, ra
  bal FL
  lui t9, {hi}
FL:
  addiu t9, t9, {lo}
  addu t9, ra, t9
  jr t9
  move ra, t7
"""

# Entered from FAR with t8 = 0 (draw) or 1 (open, a1 = file name). Keeps a0, a1 and every s register; sets a2 = 1
# on open (the instruction the hook replaced). Constants {name} are code offsets, made absolute with s0 = load base.
ROUTINE = """
ENTRY:
  addiu sp, sp, -40
  sw ra, 0(sp)
  sw s0, 4(sp)
  sw s1, 8(sp)
  sw s2, 12(sp)
  sw s3, 16(sp)
  sw s4, 20(sp)
  sw s5, 24(sp)
  sw s6, 28(sp)
  sw s7, 32(sp)
  bal E1
  nop
E1:
  lui t0, {e1_hi}
  addiu t0, t0, {e1_lo}
  subu s0, ra, t0
  lui s1, {name_hi}
  addiu s1, s1, {name_lo}
  bnez t8, OPEN
  addu s1, s1, s0
  lui t0, {frame_hi}
  addiu t0, t0, {frame_lo}
  addu t0, t0, s0
  lw s2, 0(t0)
  lui t0, {buf_hi}
  addiu t0, t0, {buf_lo}
  addu t0, t0, s0
  lw s3, 0(t0)
  lui t7, 0x20
  and s7, s3, t7
  subu s3, s3, s7
  lui t7, 0x4000
  or s3, s3, t7
  lui s4, {table_hi}
  addiu s4, s4, {table_lo}
  addu s4, s4, s0
  lui s6, 0xff00
  addiu t9, zero, -1
LOOP:
  lbu t0, 0(s4)
  beqz t0, DONE
  nop
  lw t0, 0(s4)
  lw t1, 0(s1)
  bne t0, t1, NEXT
  nop
  lw t0, 4(s4)
  lw t1, 4(s1)
  bne t0, t1, NEXT
  nop
  lhu t0, 8(s4)
  slt t1, s2, t0
  bnez t1, NEXT
  nop
  lhu t0, 10(s4)
  slt t1, s2, t0
  beqz t1, NEXT
  nop
  lhu t4, 12(s4)
  lhu t5, 14(s4)
  lw t6, 16(s4)
  lhu s5, 20(s4)
  lhu t1, 22(s4)
  move t2, t5
  beqz t6, FILL
  move v1, zero
  addu t6, t6, s0
ROW:
  move t0, s5
  move t8, t4
COL:
  lbu v0, 0(t6)
  srlv v0, v0, v1
  andi v0, v0, 3
  beqz v0, ADV
  addiu a2, zero, 1
  beq v0, a2, PUT
  move a3, s6
  move a3, t9
PUT:
  bal PA
  nop
  sw a3, 0(t3)
ADV:
  addiu t0, t0, 1
  addiu v1, v1, 2
  addiu a2, zero, 8
  bne v1, a2, NB
  nop
  move v1, zero
  addiu t6, t6, 1
NB:
  addiu t8, t8, -1
  bnez t8, COL
  nop
  beqz v1, RR
  nop
  addiu t6, t6, 1
  move v1, zero
RR:
  addiu t1, t1, 1
  addiu t2, t2, -1
  bnez t2, ROW
  nop
NEXT:
  b LOOP
  addiu s4, s4, 24
FILL:
FR:
  move t0, s5
  move t8, t4
FC:
  bal PA
  nop
  sw s6, 0(t3)
  addiu t8, t8, -1
  bnez t8, FC
  addiu t0, t0, 1
  addiu t1, t1, 1
  addiu t2, t2, -1
  bnez t2, FR
  nop
  b LOOP
  addiu s4, s4, 24
PA:
  beqz s7, LIN
  srl t3, t1, 3
  sll t3, t3, 14
  srl t7, t0, 2
  sll t7, t7, 7
  addu t3, t3, t7
  andi t7, t1, 7
  sll t7, t7, 4
  addu t3, t3, t7
  andi t7, t0, 3
  sll t7, t7, 2
  addu t3, t3, t7
  jr ra
  addu t3, t3, s3
LIN:
  sll t3, t1, 9
  addu t3, t3, t0
  sll t3, t3, 2
  jr ra
  addu t3, t3, s3
OPEN:
  sw zero, 0(s1)
  sw zero, 4(s1)
  move t0, a1
  move t1, a1
SCAN:
  lbu t2, 0(t1)
  beqz t2, COPY
  addiu t3, zero, 0x78
  bne t2, t3, SCAN
  addiu t1, t1, 1
  move t0, t1
COPY:
  move t3, s1
  addiu t4, zero, 8
  addiu t5, zero, 0x5f
CL:
  lbu t2, 0(t0)
  beqz t2, OD
  nop
  beq t2, t5, OD
  nop
  sb t2, 0(t3)
  addiu t0, t0, 1
  addiu t4, t4, -1
  bnez t4, CL
  addiu t3, t3, 1
OD:
  addiu a2, zero, 1
DONE:
  lw ra, 0(sp)
  lw s0, 4(sp)
  lw s1, 8(sp)
  lw s2, 12(sp)
  lw s3, 16(sp)
  lw s4, 20(sp)
  lw s5, 24(sp)
  lw s6, 28(sp)
  lw s7, 32(sp)
  jr ra
  addiu sp, sp, 40
"""


def _hl(v):
    """lui/addiu halves of v (addiu sign-extends its 16 bits)."""
    return '0x%x' % (((v + 0x8000) >> 16) & 0xffff), str(((v & 0xffff) ^ 0x8000) - 0x8000)


def _secs(t):
    m, _, s = t.rpartition(':')
    return int(m or 0) * 60 + float(s)


def load(path=TSV):
    """[(movie, first frame, end frame, English)]; empty without the file."""
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8', newline='') as f:
        rows = [r for r in csv.reader(f, delimiter='\t') if r and not r[0].startswith('#')]
    return [(m, round(_secs(a) * FPS), round(_secs(b) * FPS), en.replace('\\n', '\n'), opt[0] if opt else '')
            for m, a, b, en, *opt in rows]


def render(text, f):
    """(w, h, 2-bit pixels, 4 a byte low bits first, rows byte-aligned): 0 clear, 1 black outline, 2 white.
    "\\n" splits rows, each centred."""
    rows = [r.encode('ascii') for r in text.split('\n')]
    w = max(vwf.width(r, f) for r in rows) + 2
    h = 18 * len(rows)
    ink = [[0] * w for _ in range(h)]
    for r, row in enumerate(rows):
        x = 1 + (w - 2 - vwf.width(row, f)) // 2
        for c in row:
            g = f[(c - 0x20) * 16:(c - 0x20) * 16 + 16]
            for y in range(16):
                for b in range(8):
                    if g[y] & (0x80 >> b):
                        ink[18 * r + y + 1][x + b] = 2
            x += f[vwf.WIDTHS + c - 0x20]
    for y in range(h):
        for x in range(w):
            if ink[y][x] != 2 and any(ink[yy][xx] == 2 for yy in (y - 1, y, y + 1) for xx in (x - 1, x, x + 1)
                                      if 0 <= yy < h and 0 <= xx < w):
                ink[y][x] = 1
    out = bytearray()
    for row in ink:
        for i in range(0, w, 4):
            out.append(sum(p << (2 * k) for k, p in enumerate(row[i:i + 4])))
    return w, h, bytes(out)


def keys(iso):
    """{movie: key}: the file's sector in lowercase hex, as the game's open path spells it."""
    import iso9660
    with open(iso, 'rb') as f:
        return {os.path.basename(p)[:-4]: '%x' % lba for p, lba, _, _ in iso9660.listing(f) if p.endswith('.pmf')}


def apply(boot, orig, iso, path=TSV):
    """BOOT.BIN with the subtitle routine and lines appended and the hooks set (after every other patch: the blob
    goes past the segment end). orig = the Japanese BOOT.BIN (its font). Unchanged when there are no lines."""
    import prxtext
    import relocs
    subs = load(path)
    if not subs:
        return bytes(boot)
    key = keys(iso)
    assert len(set(key.values())) == len(key), 'moviesubs: two movies share a sector'
    subs = [(key[m], a, b, en, opt) for m, a, b, en, opt in subs]
    rel = relocs.relocs(bytes(boot))
    for off in list(HOOKS) + list(range(*CAVE, 4)):
        assert off not in rel, 'moviesubs: relocated word at %x' % off
    for off, (old, _) in HOOKS.items():
        assert struct.unpack_from('<I', boot, CODE + off)[0] == old, 'moviesubs: code %x is not the original' % off
    f = vwf.font(bytearray(orig))
    off, filesz, memsz = prxtext._ph(bytes(boot), True)
    base = (memsz + 15) & ~15                  # blob vaddr: past .bss
    name_at, entry = base, base + 8
    probe = mips.asm(ROUTINE.format(**{k: '0' for k in (
        'e1_hi e1_lo name_hi name_lo frame_hi frame_lo buf_hi buf_lo table_hi table_lo'.split())}), entry)
    table = (entry + len(probe) + 3) & ~3
    bmp_at = table + 24 * (len(subs) + sum(bool(s[4]) for s in subs)) + 4
    rows, bmps = bytearray(), bytearray()
    for movie, a, b, en, opt in subs:  # row: key[8], first, end, w, h, bitmap (0 = black box), x, y
        assert len(movie) <= 8 and a < b, (movie, a, b)
        w, h, px = render(en, f)
        assert w <= 480, 'moviesubs: %r is %d px wide (max 480)' % (en, w)
        name = movie.encode('ascii').ljust(8, b'\0')
        x, y = (480 - w) // 2, 272 - BOTTOM - h
        if opt:  # a black box under the line: hides text burnt into the video
            kind, _, v = opt.partition('=')
            if kind == 'box':  # box=Y: from y=Y to the bottom, centred
                bw = min(480, max(w + 16, 400))
                bx, by, bh = (480 - bw) // 2, int(v), 272 - int(v)
            else:  # area=X,Y,W,H: that rectangle, the line centred in it
                assert kind == 'area', opt
                bx, by, bw, bh = map(int, v.split(','))
                x, y = bx + (bw - w) // 2, by + (bh - h) // 2
            assert 0 <= bx and bx + bw <= 480 and 0 <= by and by + bh <= 272 and by <= y and y + h <= by + bh, (en, opt)
            rows += name + struct.pack('<4HI2H', a, b, bw, bh, 0, bx, by)
        assert 0 <= x and x + w <= 480 and 0 <= y and y + h <= 272, (en, x, y)
        rows += name + struct.pack('<4HI2H', a, b, w, h, bmp_at + len(bmps), x, y)
        bmps += px
    rows += bytes(4)
    e1 = entry + 4 * (ROUTINE.split('E1:')[0].count('\n  '))
    k = {}
    for n, v in (('e1', e1), ('name', name_at), ('frame', FRAME_NO), ('buf', FRAME_BUF), ('table', table)):
        k[n + '_hi'], k[n + '_lo'] = _hl(v)
    code = mips.asm(ROUTINE.format(**k), entry)
    assert len(code) == len(probe)
    blob = bytearray(bmp_at - base) + bmps
    blob[entry - base:entry - base + len(code)] = code
    blob[table - base:table - base + len(rows)] = rows
    fl = CAVE[0] + 4 * (STUB.split('FL:')[0].count('\n  '))
    hi, lo = _hl(entry - fl)
    stub = mips.asm(STUB.format(hi=hi, lo=lo), CAVE[0])
    assert len(stub) <= CAVE[1] - CAVE[0], 'moviesubs: stub %d bytes > cave' % len(stub)
    labels = {'T1': CAVE[0], 'T2': CAVE[0] + 4 * STUB.split('T2:')[0].count('\n  ')}
    out = bytearray(prxtext.grow(bytes(boot), base - filesz + len(blob)))
    out[off + base:off + base + len(blob)] = blob
    out[CODE + CAVE[0]:CODE + CAVE[0] + len(stub)] = stub
    for at, (_, ins) in HOOKS.items():
        for lab, v in labels.items():
            ins = ins.replace(lab, hex(v))
        out[CODE + at:CODE + at + 4] = mips.asm(ins, at)
    return bytes(out)

"""Subtitles for voice-only clips (battle cheers, incantations, narrations): the original shows no text for them
(docs/re/README.md §Voices).

script/voicesubs.tsv: clip <TAB> start <TAB> end <TAB> English [<TAB> Japanese heard]    (clip = voice.bin index;
times in seconds from the clip start; end "-" = the clip's length + HOLD; "\\n" splits a line in two rows)

How: one hook at the frame swap (0x1afc, sceGuSwapBuffers before sceDisplaySetFrameBuf) calls a routine appended
past BOOT.BIN's segment through a trampoline in alignment padding (0xb504). Each frame the routine
  - looks for the newest voice.bin request (file 0x3f) in the stream ring 0x1937b0 (256 entries of 0x50 bytes,
    write index at +8, file at +0x6e, clip at +0x70); a new one (ring index or clip changed) starts its lines, timed
    with sceKernelLibcClock. Only the voice request routine 0x4dda0 writes the file field: other request types
    reuse a slot and keep its old file (and sometimes clip), so an entry counts only once the stream thread has
    stored its size (+0x74) and that size is the clip's own (CLIP_TABLE);
  - when a line is due, builds it once as untextured sprite runs (1 px rows) from the game's VWF font in RAM: a
    dilated black pass (outline) then white;
  - queues a small GE list on the finished frame (FBP = the buffer about to be shown) that turns off the states that
    would change the colours (texture, depth, blend, alpha/stencil/colour test, logic op), draws, then sets those
    states back from libgu's enabled-state mask (0x186850 + 0x44), and waits for it (sceGeDrawSync).
"""
import csv
import os
import struct

import mips
import moviesubs
import vwf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, 'script', 'voicesubs.tsv')
CODE = 0x54
HOOK = 0x1afc                 # lw v0, 0x14(s0) (gu struct +0x14 = VRAM base); delay slot 0x1b00 lw a1, 0x28(s0)
HOOK_ORIG = 0x8e020014
CAVE = (0xb504, 0xb540)       # alignment padding after a memcpy-like routine (0xb500 is a delay slot: kept)
RING = 0x1937b0
CLOCK = 0xff1c4               # UtilsForUser 0x91e4f6a7 sceKernelLibcClock (us)
ENQUEUE = 0xff2b4             # sceGe_user 0xab49e76a sceGeListEnQueue(list, stall, cbid, arg)
DRAWSYNC = 0xff2bc            # sceGe_user 0xb287bd61 sceGeDrawSync(mode)
CLIP_TABLE = 0x10d72c         # voice.bin (offset, size) pairs
VOICE_FILE = 0x3f
HOLD = 0.6                    # seconds a line stays after its clip ends
ROW_H = 17
LAST_ROW_Y = 248              # top of the last row's glyph cells

FAR = """
  move t7, ra
  bal FL
  lui t9, {hi}
FL:
  addiu t9, t9, {lo}
  addu t9, ra, t9
  jr t9
  move ra, t7
"""

# Entered with ra = 0x1b04 and s0 = the libgu struct; returns with v0, t0, a1, a3 as the hooked code expects them.
# Vars (32 bytes at VARS): +0 last request key (ring index << 16 | clip), +4 seen-once flag, +8 start clock, +12 clip
# entry, +16 line built, +20 vertex count. The key is the newest ring request that has subtitles: a clip without
# any (a grunt queued with an art call-out) must not hide the line on screen.
ROUTINE = """
ENTRY:
  addiu sp, sp, -48
  sw ra, 0(sp)
  sw s0, 4(sp)
  sw s1, 8(sp)
  sw s2, 12(sp)
  sw s3, 16(sp)
  sw s4, 20(sp)
  sw s5, 24(sp)
  sw s6, 28(sp)
  sw s7, 32(sp)
  sw fp, 36(sp)
  move s7, s0
  bal E1
  nop
E1:
  lui t0, {e1_hi}
  addiu t0, t0, {e1_lo}
  subu s0, ra, t0
  lui s1, {vars_hi}
  addiu s1, s1, {vars_lo}
  addu s1, s1, s0
  lui t0, {ring_hi}
  addiu t0, t0, {ring_lo}
  addu t0, t0, s0
  lw t1, 8(t0)
  addiu t6, zero, -1
  ori t5, zero, 0xffff
  addiu t2, zero, 16
SCAN:
  addiu t1, t1, -1
  andi t1, t1, 0xff
  sll t3, t1, 4
  sll t4, t1, 6
  addu t3, t3, t4
  addu t3, t3, t0
  lhu t4, 0x6e(t3)
  addiu t7, zero, {voice_file}
  beq t4, t7, FOUND
  addiu t2, t2, -1
NEXT:
  bnez t2, SCAN
  nop
  b SEEN
  nop
FOUND:
  lhu t5, 0x70(t3)
  lui t7, {tab_hi}
  addiu t7, t7, {tab_lo}
  addu t7, t7, s0
  ori t9, zero, 0xffff
LK:
  lhu t8, 0(t7)
  beq t8, t9, NEXT
  nop
  beq t8, t5, SZ
  nop
  b LK
  addiu t7, t7, 8
SZ:
  sll t4, t5, 3
  lui t8, {csize_hi}
  addiu t8, t8, {csize_lo}
  addu t8, t8, t4
  addu t8, t8, s0
  lw t8, 0(t8)
  lw t4, 0x74(t3)
  bne t4, t8, NEXT
  nop
KEY:
  sll t6, t1, 16
  or t6, t6, t5
SEEN:
  lw t8, 4(s1)
  bnez t8, CMP
  addiu t9, zero, 1
  sw t9, 4(s1)
  b ACTIVE
  sw t6, 0(s1)
CMP:
  addiu t8, zero, -1
  beq t6, t8, ACTIVE
  lw t8, 0(s1)
  beq t6, t8, ACTIVE
  nop
  sw t6, 0(s1)
HIT:
  sw t7, 12(s1)
  sw zero, 16(s1)
  lui t9, {clock_hi}
  addiu t9, t9, {clock_lo}
  addu t9, t9, s0
  jalr t9
  nop
  sw v0, 8(s1)
ACTIVE:
  lw s2, 12(s1)
  beqz s2, EXIT
  nop
  lui t9, {clock_hi}
  addiu t9, t9, {clock_lo}
  addu t9, t9, s0
  jalr t9
  nop
  lw t0, 8(s1)
  subu s3, v0, t0
  lhu s4, 2(s2)
  lw s5, 4(s2)
  addu s5, s5, s0
  move s6, zero
LN:
  beqz s4, LDONE
  nop
  lw t0, 0(s5)
  sltu t1, s3, t0
  bnez t1, LNEXT
  nop
  lw t0, 4(s5)
  sltu t1, s3, t0
  beqz t1, LNEXT
  nop
  lw s6, 8(s5)
  b LDONE
  addu s6, s6, s0
LNEXT:
  addiu s4, s4, -1
  b LN
  addiu s5, s5, 12
LDONE:
  beqz s6, EXIT
  nop
  lw t0, 16(s1)
  beq t0, s6, DRAW
  nop
  sw s6, 16(s1)
  lui t0, {vbuf_hi}
  addiu t0, t0, {vbuf_lo}
  addu s4, t0, s0
  lui t0, 0x4000
  or s4, s4, t0
  move s3, zero
  lui s5, 0xff00
  lui t0, {font_hi}
  addiu t0, t0, {font_lo}
  addu s2, t0, s0
PASS:
  move fp, s6
  lbu v1, 0(fp)
  sw v1, 40(sp)
  addiu fp, fp, 4
ROW:
  lhu a2, 0(fp)
  lhu t8, 2(fp)
  addiu fp, fp, 4
CH:
  lbu v1, 0(fp)
  beqz v1, ROWEND
  addiu fp, fp, 1
  addiu v1, v1, -0x20
  sll t6, v1, 4
  addu t6, t6, s2
  addiu t1, zero, -1
  beq s5, t1, WHITE
  nop
  addiu t7, zero, -1
BROW:
  move a0, zero
  addiu t1, t7, -1
  sltiu t2, t1, 16
  beqz t2, B1
  addu t3, t6, t1
  lbu t3, 0(t3)
  or a0, a0, t3
B1:
  sltiu t2, t7, 16
  beqz t2, B2
  addu t3, t6, t7
  lbu t3, 0(t3)
  or a0, a0, t3
B2:
  addiu t1, t7, 1
  sltiu t2, t1, 16
  beqz t2, B3
  addu t3, t6, t1
  lbu t3, 0(t3)
  or a0, a0, t3
B3:
  sll a0, a0, 1
  sll t1, a0, 1
  srl t2, a0, 1
  or a0, a0, t1
  or a0, a0, t2
  addiu a1, zero, 10
  addiu a2, a2, -1
  bal RUNS
  addu a3, t8, t7
  addiu a2, a2, 1
  addiu t7, t7, 1
  slti t1, t7, 17
  bnez t1, BROW
  nop
  b ADV
  nop
WHITE:
  move t7, zero
WROW:
  addu t3, t6, t7
  lbu a0, 0(t3)
  addiu a1, zero, 8
  bal RUNS
  addu a3, t8, t7
  addiu t7, t7, 1
  slti t1, t7, 16
  bnez t1, WROW
  nop
ADV:
  addu t0, s2, v1
  lbu t0, {widths}(t0)
  b CH
  addu a2, a2, t0
ROWEND:
  addiu fp, fp, 3
  srl fp, fp, 2
  sll fp, fp, 2
  lw v1, 40(sp)
  addiu v1, v1, -1
  sw v1, 40(sp)
  bnez v1, ROW
  nop
  addiu t1, zero, -1
  beq s5, t1, BUILT
  nop
  b PASS
  addiu s5, zero, -1
BUILT:
  sw s3, 20(s1)
DRAW:
  lui t0, {list_hi}
  addiu t0, t0, {list_lo}
  addu s4, t0, s0
  lui t1, 0x4000
  or t0, s4, t1
  lui t9, {vbuf_hi}
  addiu t9, t9, {vbuf_lo}
  addu t9, t9, s0
  srl t1, t9, 24
  andi t1, t1, 0xf
  sll t1, t1, 16
  lui t2, 0x1000
  or t1, t1, t2
  sw t1, 0(t0)
  lui t1, 0x1280
  ori t1, t1, 0x011c
  sw t1, 4(t0)
  lw t1, 0x24(s7)
  lui t2, 0xd200
  or t1, t1, t2
  sw t1, 8(t0)
  lw t1, 0x30(s7)
  lui t2, 0x00ff
  ori t2, t2, 0xffff
  and t3, t1, t2
  lui t4, 0x9c00
  or t3, t3, t4
  sw t3, 12(t0)
  srl t3, t1, 24
  andi t3, t3, 0xf
  sll t3, t3, 16
  lw t1, 0x28(s7)
  or t3, t3, t1
  lui t4, 0x9d00
  or t3, t3, t4
  sw t3, 16(t0)
  lui t1, 0x1e00
  sw t1, 20(t0)
  lui t1, 0x2300
  sw t1, 24(t0)
  lui t1, 0x2100
  sw t1, 28(t0)
  lui t1, 0x2200
  sw t1, 32(t0)
  lui t1, 0x2400
  sw t1, 36(t0)
  lui t1, 0x2700
  sw t1, 40(t0)
  lui t1, 0x2800
  sw t1, 44(t0)
  and t1, t9, t2
  lui t4, 0x0100
  or t1, t1, t4
  sw t1, 48(t0)
  lw t1, 20(s1)
  lui t4, 0x0406
  or t1, t1, t4
  sw t1, 52(t0)
  lw t3, 0x44(s7)
  srl t1, t3, 9
  andi t1, t1, 1
  lui t4, 0x1e00
  or t1, t1, t4
  sw t1, 56(t0)
  srl t1, t3, 1
  andi t1, t1, 1
  lui t4, 0x2300
  or t1, t1, t4
  sw t1, 60(t0)
  srl t1, t3, 4
  andi t1, t1, 1
  lui t4, 0x2100
  or t1, t1, t4
  sw t1, 64(t0)
  andi t1, t3, 1
  lui t4, 0x2200
  or t1, t1, t4
  sw t1, 68(t0)
  srl t1, t3, 3
  andi t1, t1, 1
  lui t4, 0x2400
  or t1, t1, t4
  sw t1, 72(t0)
  srl t1, t3, 17
  andi t1, t1, 1
  lui t4, 0x2700
  or t1, t1, t4
  sw t1, 76(t0)
  srl t1, t3, 18
  andi t1, t1, 1
  lui t4, 0x2800
  or t1, t1, t4
  sw t1, 80(t0)
  lui t1, 0x0f00
  sw t1, 84(t0)
  lui t1, 0x0c00
  sw t1, 88(t0)
  move a0, s4
  move a1, zero
  addiu a2, zero, -1
  move a3, zero
  lui t9, {enq_hi}
  addiu t9, t9, {enq_lo}
  addu t9, t9, s0
  jalr t9
  nop
  move a0, zero
  lui t9, {sync_hi}
  addiu t9, t9, {sync_lo}
  addu t9, t9, s0
  jalr t9
  nop
EXIT:
  move t1, s7
  lw ra, 0(sp)
  lw s0, 4(sp)
  lw s1, 8(sp)
  lw s2, 12(sp)
  lw s3, 16(sp)
  lw s4, 20(sp)
  lw s5, 24(sp)
  lw s6, 28(sp)
  lw s7, 32(sp)
  lw fp, 36(sp)
  lw v0, 0x14(t1)
  lw t0, 0x30(t1)
  lw a1, 0x28(t1)
  move a3, zero
  jr ra
  addiu sp, sp, 48
RUNS:
  move t9, ra
  move t0, zero
  addiu t5, zero, -1
RL:
  beq t0, a1, RF
  subu t2, a1, t0
  addiu t2, t2, -1
  srlv t3, a0, t2
  andi t3, t3, 1
  beqz t3, ROFF
  slt t1, t5, zero
  beqz t1, RN
  nop
  b RN
  move t5, t0
ROFF:
  bnez t1, RN
  nop
  bal EMIT
  nop
RN:
  b RL
  addiu t0, t0, 1
RF:
  slt t1, t5, zero
  bnez t1, RX
  nop
  bal EMIT
  nop
RX:
  jr t9
  nop
EMIT:
  sltiu t1, s3, {maxv}
  beqz t1, EMX
  addu t1, a2, t5
  addu t2, a2, t0
  sw s5, 0(s4)
  sh t1, 4(s4)
  sh a3, 6(s4)
  sh zero, 8(s4)
  sw s5, 12(s4)
  sh t2, 16(s4)
  addiu t1, a3, 1
  sh t1, 18(s4)
  sh zero, 20(s4)
  addiu s4, s4, 24
  addiu s3, s3, 2
EMX:
  jr ra
  addiu t5, zero, -1
"""
_hl = moviesubs._hl


def _secs(t):
    m, _, s = t.rpartition(':')
    return int(m or 0) * 60 + float(s)


def load(path=TSV):
    """[(clip, start s, end s or None, English)]; empty without the file."""
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8', newline='') as f:
        rows = [r for r in csv.reader(f, delimiter='\t') if r and not r[0].startswith('#')]
    return [(int(c), _secs(a), None if b.strip() == '-' else _secs(b), en.replace('\\n', '\n'))
            for c, a, b, en, *_ in rows]  # a 5th column (the Japanese heard) is a note


def durations(boot, iso):
    """{clip: seconds}: samples from each clip's fact chunk (ATRAC3plus at 44.1 kHz)."""
    import iso9660
    with open(iso, 'rb') as f:
        ent = {os.path.basename(p): (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}
        f.seek(ent['voice.bin'][0] * 2048)
        vd = f.read(ent['voice.bin'][1])
    out = {}
    n = 0
    while True:
        off, size = struct.unpack_from('<2I', boot, CODE + CLIP_TABLE + 8 * n)
        if n and off == 0:
            break
        i = vd.find(b'fact', off, off + 256)
        out[n] = struct.unpack_from('<I', vd, i + 8)[0] / 44100 if i >= 0 else 0
        n += 1
    return out


def layout(text, f):
    """Bytes of one line as the routine reads it: u8 rows, pad to 4; per row u16 x, u16 y, ASCII, NUL, pad to 4."""
    rows = text.split('\n')
    assert 1 <= len(rows) <= 2, text
    out = bytearray([len(rows), 0, 0, 0])
    for r, row in enumerate(rows):
        b = row.encode('ascii')
        w = vwf.width(b, f)
        assert w <= 470, 'voicesubs: %r is %d px wide (max 470)' % (row, w)
        out += struct.pack('<2H', (480 - w) // 2, LAST_ROW_Y - ROW_H * (len(rows) - 1 - r)) + b + b'\0'
        out += bytes(-len(out) % 4)
    return bytes(out)


def vertices(text, f):
    """Vertex count the routine emits for text (same runs: dilated black pass, then white)."""
    def runs(mask, w):
        n, on = 0, False
        for col in range(w):
            bit = (mask >> (w - 1 - col)) & 1
            n += on and not bit
            on = bool(bit)
        return n + on
    total = 0
    for row in text.split('\n'):
        for c in row.encode('ascii'):
            g = f[(c - 0x20) * 16:(c - 0x20) * 16 + 16]
            for y in range(-1, 17):
                m = 0
                for i in (y - 1, y, y + 1):
                    if 0 <= i < 16:
                        m |= g[i]
                m <<= 1
                total += runs(m | (m << 1) | (m >> 1), 10)
            total += sum(runs(g[y], 8) for y in range(16))
    return 2 * total


def apply(boot, orig, iso, path=TSV):
    """BOOT.BIN with the routine, lines and hook (after moviesubs: the blob goes past the segment end)."""
    import prxtext
    import relocs
    subs = load(path)
    if not subs:
        return bytes(boot)
    rel = relocs.relocs(bytes(boot))
    for off in [HOOK] + list(range(*CAVE, 4)):
        assert off not in rel, 'voicesubs: relocated word at %x' % off
    assert struct.unpack_from('<I', boot, CODE + HOOK)[0] == HOOK_ORIG, 'voicesubs: hook site changed'
    assert not any(boot[CODE + CAVE[0]:CODE + CAVE[1]]), 'voicesubs: cave not blank'
    f = vwf.font(bytearray(orig))
    dur = durations(bytes(orig), iso)
    by_clip = {}
    for clip, a, b, en in subs:
        end = dur[clip] + HOLD if b is None else b
        assert a < end, (clip, a, end)
        by_clip.setdefault(clip, []).append((round(a * 1e6), round(end * 1e6), en))
    maxv = max(vertices(en, f) for *_, en in subs) + 64
    assert maxv < 0x8000
    off, filesz, memsz = prxtext._ph(bytes(boot), True)
    base = (memsz + 15) & ~15
    names = 'e1 vars ring tab clock font vbuf list enq sync csize'.split()
    probe = mips.asm(ROUTINE.format(widths=vwf.WIDTHS, voice_file=VOICE_FILE, maxv=maxv,
                                    **{n + s: '0' for n in names for s in ('_hi', '_lo')}), base)
    vars_at = base
    entry = base + 32
    table = (entry + len(probe) + 3) & ~3
    lines_at = table + 8 * len(by_clip) + 4
    text_at = lines_at + 12 * len(subs)
    tab, lines, texts = bytearray(), bytearray(), bytearray()
    for clip in sorted(by_clip):
        tab += struct.pack('<2HI', clip, len(by_clip[clip]), lines_at + len(lines))
        for a, b, en in sorted(by_clip[clip]):
            lines += struct.pack('<3I', a, b, text_at + len(texts))
            texts += layout(en, f)
    tab += struct.pack('<HHI', 0xffff, 0, 0)[:4]
    list_at = (text_at + len(texts) + 15) & ~15
    vbuf_at = list_at + 128
    end = vbuf_at + 12 * maxv
    e1 = entry + 4 * (ROUTINE.split('E1:')[0].count('\n  '))
    k = {'widths': vwf.WIDTHS, 'voice_file': VOICE_FILE, 'maxv': maxv}
    for n, v in (('e1', e1), ('vars', vars_at), ('ring', RING), ('tab', table), ('clock', CLOCK),
                 ('font', vwf.FONT), ('vbuf', vbuf_at), ('list', list_at), ('enq', ENQUEUE), ('sync', DRAWSYNC),
                 ('csize', CLIP_TABLE + 4)):
        k[n + '_hi'], k[n + '_lo'] = _hl(v)
    code = mips.asm(ROUTINE.format(**k), entry)
    assert len(code) == len(probe)
    blob = bytearray(end - base)
    for at, data in ((entry, code), (table, tab), (lines_at, lines), (text_at, texts)):
        blob[at - base:at - base + len(data)] = data
    fl = CAVE[0] + 4 * (FAR.split('FL:')[0].count('\n  '))
    hi, lo = _hl(entry - fl)
    far = mips.asm(FAR.format(hi=hi, lo=lo), CAVE[0])
    assert len(far) <= CAVE[1] - CAVE[0]
    out = bytearray(prxtext.grow(bytes(boot), base - filesz + len(blob)))
    out[off + base:off + base + len(blob)] = blob
    out[CODE + CAVE[0]:CODE + CAVE[0] + len(far)] = far
    out[CODE + HOOK:CODE + HOOK + 4] = mips.asm('bal 0x%x' % CAVE[0], HOOK)
    return bytes(out)

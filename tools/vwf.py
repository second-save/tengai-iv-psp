"""Variable-width font for the game's ASCII text (D5): code patches in BOOT.BIN plus a re-spaced ASCII font.

Design (docs/re/README.md §Engine, VWF):
- 0x49700, the glyph blit, is rewritten: rect.x is in pixels, glyph pixels of colour 0 are skipped (the text
  buffers' background is colour 0), so narrow glyphs can sit at any x and overlap the previous cell's blank columns.
- 0x4bed0, the glyph fetch, returns the glyph's advance in pixels (the 4 callers ignored its old return value).
  The widths sit in the ASCII font at FONT + WIDTHS + glyph index, inside slots 0x70.. that no byte maps to.
- The event typing loop (0x4a7fc) and the string drawer (0x49a78) keep x in pixels and advance by that width
  (16 for kanji); the event box clear (0x4a6a4) covers the whole line, since the measure still counts 8 px a char.
- The ASCII glyphs are the game's own, shifted to column 0; advance = ink width + 1 (space 4, kana keep 8).
"""
import struct

import mips

CODE = 0x54        # BOOT.BIN file offset of code offset 0
FONT = 0x1271f8    # ASCII font (16 bytes a glyph, 1bpp, 8x16; index = byte - 0x20), code offset
WIDTHS = 0x700     # width table inside the font: glyph slots 0x70..0x7d (bytes 0x90..0x9f: never ASCII)
SPACE = 4

BLIT = """
    lh   t1, 2(a0)          ; y
    lh   t2, 6(a0)
    addu t2, t2, t1         ; y end
    slt  at, t0, t2
    movn t2, t0, at         ; clip to the buffer's rows
    lh   t3, 4(a0)
    sll  t3, t3, 2          ; glyph width in px (rect.w is in u16 = 4 px)
    sll  t4, a3, 2          ; buffer width in px
    sll  t5, a3, 1          ; buffer row bytes
    mult t1, t5
    mflo t6
    addu a1, a1, t6         ; dest row
    lh   t7, 0(a0)          ; x in px
row:
    slt  at, t1, t2
    beqz at, done
    move t6, zero
pix:
    srl  v0, t6, 1
    addu v0, a2, v0
    lbu  v0, 0(v0)
    andi v1, t6, 1
    sll  v1, v1, 2
    srlv v0, v0, v1
    andi v0, v0, 0xf        ; source pixel
    beqz v0, next
    addu v1, t7, t6         ; dest x
    sltu at, v1, t4
    beqz at, next
    srl  t8, v1, 1
    addu t8, a1, t8
    lbu  t9, 0(t8)
    andi v1, v1, 1
    sll  v1, v1, 2
    addiu at, zero, 0xf
    sllv at, at, v1
    nor  at, at, zero
    and  t9, t9, at
    sllv v0, v0, v1
    or   t9, t9, v0
    sb   t9, 0(t8)
next:
    addiu t6, t6, 1
    slt  at, t6, t3
    bnez at, pix
    nop
    srl  v0, t3, 1
    addu a2, a2, v0         ; next source row
    addu a1, a1, t5
    b    row
    addiu t1, t1, 1
done:
    jr   ra
    nop
width:                      ; tail of 0x4bed0 (its frame): s5 = glyph end, s6 = glyph index, 0x50(sp) = type
    lw   v1, 0x50(sp)
    beqz v1, back           ; kanji: no table
    addiu v0, zero, 16
    sll  v0, s6, 4
    subu v0, v0, s6
    subu v0, s5, v0         ; = FONT + 16 + idx
    lbu  v0, %d(v0)
back:
    b    0x4c068
    nop
""" % (WIDTHS - 16)

# code offset: (original word, new instruction); each one checked before it is written
EDITS = {
    0x4c064: (0x02e01021, None),  # move v0, s7 -> b width (0x4bed0 returns the advance)
    # event typing loop: x in px
    0x4b3ec: (0x00151843, 'lw a0, 0x1c(a0)'), 0x4b3f0: (0x00602821, 'sll a0, a0, 2'),
    0x4b3f4: (0x06a10003, 'addu a1, s5, a0'), 0x4b3fc: (0x26a30001, 'nop'), 0x4b400: (0x00032843, 'nop'),
    0x4b404: (0x8c84001c, 'nop'), 0x4b408: (0x00a42821, 'nop'),
    0x4b4e4: (0x26a40008, 'addiu a0, s5, 16'),
    0x4ba18: (0x26a40004, 'addu a0, s5, v0'),
    # event box clear: whole line (w = stride - x)
    0x4a6a4: (0x7c141e20, 'lw v1, 0x70(sp)'), 0x4a6a8: (0xa7a3002c, 'sra v1, v1, 2'),
    0x4a6b8: (0x24030004, 'lh a0, 0x28(sp)'), 0x4a6c0: (0x04410003, 'subu v1, v1, a0'),
    0x4a6c4: (0x00000000, 'sh v1, 0x2c(sp)'), 0x4a6c8: (0x24420003, 'nop'), 0x4a6cc: (0x00023083, 'nop'),
    # string drawer 0x49a78: x in px
    0x49ca8: (0x00038883, 'move s1, v1'), 0x49cb8: (0x00028883, 'move s1, v1'),
    0x49dd0: (0x00038883, 'move s1, v1'), 0x49de0: (0x00028883, 'move s1, v1'),
    0x49d8c: (0x26310004, 'addiu s1, s1, 16'),
    0x49e08: (0x7c111620, 'sh s1, 0x2b8(sp)'), 0x49e0c: (0xa7a202b8, 'addu s1, s1, v0'),
    0x49e5c: (0x26310002, 'nop'),
    # its pre-draw clear (0x4990c, x in 4 px units) rounds x up, not down: it must not eat the previous glyph's
    # right edge when NPC talk draws one char per call
    0x49c10: (0x24020004, 'addiu v0, v1, 3'), 0x49c14: (0x00031083, 'sra v0, v0, 2'),
    0x49e74: (0x03c01021, 'move v1, s1'),  # also return the end x in v1 (v0 stays 0: fp was always 0, v0 is 0 here)
    # choice line 0x728b4 ("a / b / c", options drawn via 0x1a968): x in px, next option at the drawn end x
    0x72964: (0x24110001, 'addiu s1, zero, 8'),
    0x729a4: (0x001110c0, 'move v0, s1'), 0x729fc: (0x001110c0, 'move v0, s1'),
    0x72a54: (0x001110c0, 'move v0, s1'), 0x72ab4: (0x001110c0, 'move v0, s1'),
    0x729bc: (0x00101880, 'move s1, v1'), 0x729c0: (0x8fa20020, 'b 0x72a88'),  # skip strlen
    0x72a14: (0x00101880, 'move s1, v1'), 0x72a18: (0x8fa20020, 'b 0x72a88'),
    0x72a6c: (0x00101880, 'move s1, v1'), 0x72a70: (0x8fa20020, 'b 0x72a88'),
    0x72adc: (0x00000000, 'move s1, v1'), 0x72ae0: (0x02228821, 'nop'),  # separator: its jal is relocated, keep it
    # cursor x (0x190e0e) after putc 0x1a7e4 (NPC talk types one char per call) and printf 0x1a874: the drawn end
    # x instead of x + strlen*8; v1 is kept at 0x10(sp) across the strlen call (its jal is relocated, kept)
    0x1a83c: (0x27a4001c, 'sh v1, 0x10(sp)'), 0x1a844: (0x00000000, 'addiu a0, sp, 0x1c'),
    0x1a848: (0x000218c0, 'lh a0, 0x10(sp)'), 0x1a84c: (0x7c032620, 'nop'), 0x1a858: (0x00642021, 'nop'),
    0x1a928: (0x27a40014, 'sh v1, 0x10(sp)'), 0x1a930: (0x00000000, 'addiu a0, sp, 0x14'),
    0x1a934: (0x000218c0, 'lh a0, 0x10(sp)'), 0x1a938: (0x7c032620, 'nop'), 0x1a944: (0x00642021, 'nop'),
}


def font(boot):
    """The ASCII font re-spaced: glyphs shifted to column 0, the width table written into the spare slots."""
    f = bytearray(boot[CODE + FONT:CODE + FONT + 0xe00])
    widths = bytearray([8] * 0xe0)
    for i in range(0x5f):  # 0x20..0x7e
        g = f[i * 16:i * 16 + 16]
        ink = 0
        for r in g:
            ink |= r
        if not ink:
            widths[i] = SPACE
            continue
        left = 8 - ink.bit_length()           # blank columns on the left (bit 7 = column 0)
        right = (ink & -ink).bit_length() - 1  # blank columns on the right
        f[i * 16:i * 16 + 16] = bytes((r << left) & 0xff for r in g)
        widths[i] = 8 - left - right + 1
    assert not any(f[WIDTHS:WIDTHS + 0xe0]), 'width table slots are not blank'
    f[WIDTHS:WIDTHS + 0xe0] = widths
    return f


LINE_PX = 352      # event box line (the 4bpp buffer's width); text past it is clipped
LINES = 3          # event box lines; no Japanese message has more
NAME_PX = 64       # shortcut: a {x1B}{xNN} name insert counts as 64 px; measure the real names when they are known


def width(line, f):
    """Pixel width of one encoded line (bytes, no \\n) with font f from font()."""
    px, i = 0, 0
    while i < len(line):
        c = line[i]
        if c == 0x1b:
            px, i = px + NAME_PX, i + 2
        elif c < 0x20 or c == 0xff:
            i += 1
        elif 0x80 <= c < 0xa0 or c >= 0xe0:
            px, i = px + 16, i + 2
        else:
            px, i = px + f[WIDTHS + c - 0x20], i + 1
    return px


CHOICE_PX = 344    # choice line: options start at x 8 of the same 352 px line (seen in-game, shop scene 253)
CHOICE_SEP = b' / '  # BOOT 0x14abcc, drawn between options


def lint(boot, prxs=None):
    """[(file, id, problem)] for every translated event or section-0 line too wide or with too many lines.
    Section 0 (S ids, drawn by 0x49a78: same 352 px clip, checked in-game on S77) pages at each {w}, 3 lines a page;
    in events {w} is a timing mark, not a page. With prxs ({area_XX_dbg.prx: Japanese module}) M lines too: each
    line <= 352 px ({x0D} breaks a line, {w} a page as in S), and a choice list whose Japanese fits one line must still fit it in English
    (options + " / " <= CHOICE_PX)."""
    import glob
    import os
    import prxtext
    import script
    f = font(bytearray(boot))
    out = []

    def line(opts):
        return sum(width(o, f) for o in opts) + width(CHOICE_SEP, f) * (len(opts) - 1)
    for p in sorted(glob.glob(os.path.join(script.SCRIPT, '*.csv'))):
        name = os.path.basename(p).replace('.csv', '.bin')
        if name in script.GAMES:  # minigame widgets, not the event box (script.apply_prx checks their length)
            continue
        tr = script.load(name)
        prx = (prxs or {}).get(script.prx_name(name))
        for lst in prxtext.choices(prx) if prx else []:
            jp = [script.encode(tr.get('M%x' % va, ('', ''))[0]) for va in lst]
            en = [script.encode(tr.get('M%x' % va, ('', ''))[1]) or j for va, j in zip(lst, jp)]
            if line(jp) <= CHOICE_PX < line(en):
                out.append((os.path.basename(p), 'M%x' % lst[0], 'choice line %d px > %d: %s' % (
                    line(en), CHOICE_PX, script.decode(CHOICE_SEP.join(en)))))
        for id_, (_, en) in tr.items():
            if not en or id_[0] not in 'ESM':
                continue
            enc = script.encode(en)
            if id_[0] == 'M':
                enc = enc.replace(b'\r', b'\n')
            pages = enc.split(b'\xff') if id_[0] in 'SM' else [enc]
            for page in pages:
                lines = page.strip(b'\n\xff').split(b'\n')
                if len(lines) > LINES:
                    out.append((os.path.basename(p), id_, '%d lines (max %d)' % (len(lines), LINES)))
            for ln in enc.replace(b'\xff', b'').split(b'\n'):
                if width(ln, f) > LINE_PX:
                    out.append((os.path.basename(p), id_, '%d px > %d: %s' % (
                        width(ln, f), LINE_PX, script.decode(ln))))
    return out


def ranges():
    """Code ranges [start, end) that apply() may change."""
    return [(0x49700, 0x49848), (FONT, FONT + 0xe00)] + [(o, o + 4) for o in EDITS]


def apply(boot):
    blit = mips.asm(BLIT, 0x49700)
    assert len(blit) <= 0x148, 'blit + width helper overflow 0x49700..0x49848'
    width_at = 0x49700 + len(mips.asm(BLIT.split('width:')[0], 0x49700))
    assert struct.unpack_from('<I', boot, CODE + 0x49700)[0] == 0x27bdffa0, '0x49700 is not the original blit'
    boot[CODE + 0x49700:CODE + 0x49700 + len(blit)] = blit
    for off, (old, ins) in EDITS.items():
        if off == 0x4c064:
            ins = 'b 0x%x' % width_at
        assert struct.unpack_from('<I', boot, CODE + off)[0] == old, 'code %x: not the original instruction' % off
        boot[CODE + off:CODE + off + 4] = mips.asm(ins, off)
    boot[CODE + FONT:CODE + FONT + 0xe00] = font(boot)


if __name__ == '__main__':  # vwf.py: list event lines that don't fit (exit 1 if any)
    import sys
    import build
    files = build.read_files(build.ISO, ['BOOT.BIN'] + [build.script.prx_name(n) for n in build.script.AREAS])
    bad = lint(files.pop('BOOT.BIN'), files)
    for row in bad:
        print('%s %s: %s' % row)
    sys.exit(1 if bad else 0)

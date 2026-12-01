"""Staff roll (BOOT.BIN B182f20..B18534c) -> script/boot.csv with the Japanese layout kept.

    staffroll.py script/staffroll.tsv   TSV "B<hex><TAB>English", cast lines "Role|Actor"

Names: Western order, Hepburn without macrons; the cast as English Wikipedia spells it, staff by the usual reading
of the kanji (unconfirmed: Yoshiaki Kon, Akihiro Juichiya, Fumi Miyake, Yuka Aono, Shinichi Satake). The glyph
stand-ins ∃ ∩ ∀ are 桜 眞 澤 (Sakurai, Shinichiro Miki, Izawa, Irisawa, Tobisawa).

Each line is drawn by the string drawer at x=0 of a 512 px strip, so the Japanese positions its text with
full-width spaces: cast lines have the role at one x and the actor at another; other lines sit centred on the
480 px screen, or start at a fixed column (song credits). The English is padded to match (pad()).
"""
import re
import sys

import boottl
import script

SPACE = boottl.px(' ')
# The roll's init (code 0xf93ac) writes a blank fill (string 0x186094, made 10 ASCII spaces by build.BOOT_PATCHES),
# then the painted girl's player-given name (area 14, code 0x18f540), into this line (Chisa Yokoyama's role) at
# byte 10: its first 10 bytes must reach the 80 px role column.
NAME_LINE = 'B183758'


def pad(x):
    """Full-width spaces (16 px), then ASCII ones (4 px): the drawer's clear counts 8 px per ASCII byte, so ASCII
    padding would push a line's clear past its 512 px strip into the next heap block (see units())."""
    x = max(0, round(x / SPACE) * SPACE)
    return '　' * (x // 16) + ' ' * (x % 16 // SPACE)


def units(text):
    """The drawer's clear width (0x49a78 pre-pass) in 4 px units: 4 per SJIS character, 2 per ASCII byte."""
    b, u, i = script.encode(text), 0, 0
    while i < len(b):
        two = 0x80 <= b[i] < 0xa0 or b[i] >= 0xe0
        u, i = u + (4 if two else 2), i + (2 if two else 1)
    return u


def layout(id_, jp, en):
    if id_ == NAME_LINE:  # 5 full-width spaces (bytes 0..9, 80 px), then the name slot: bytes 10..19
        actor = en.split('|')[1]
        return '　' * 5 + ' ' * 10 + pad(320 - 80 - 10 * SPACE) + actor
    lead = len(jp) - len(jp.lstrip('　 '))
    x0 = boottl.px(jp[:lead])
    if '|' in en:  # two columns: the actor column starts after the widest gap in the Japanese
        role, actor = en.split('|')
        m = max(re.finditer('　{2,}', jp), key=lambda m: len(m.group()))
        x1 = boottl.px(jp[:m.end()])
        line = (pad(x0) + role) if role else ''
        return line + pad(x1 - boottl.px(line)) + actor
    if x0 <= 224:  # headings, roles and names: centred
        return pad(240 - boottl.px(en) / 2) + en
    if '：' not in jp:  # a second lyricist under "作詞：　長山　豊": under the first name
        return pad(240 + boottl.px('Lyrics: ')) + en
    return pad(x0) + en  # the song credits' indented column (Lyrics:, Vocals:...): same left edge


def main():
    rows = boottl.load()
    en = dict(l.rstrip('\n').split('\t', 1) for l in open(sys.argv[1], encoding='utf-8') if l.strip())
    for r in rows:
        if r['id'] in en:
            r['en'] = layout(r['id'], r['jp'], en.pop(r['id']))
            assert boottl.px(r['en']) <= 472 and units(r['en']) <= 128, (units(r['en']), r)
    assert not en, en
    boottl.save(rows)


if __name__ == '__main__':
    main()

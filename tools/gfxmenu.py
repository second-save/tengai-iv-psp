"""English menu/battle graphics (onmem.bin section 3) drawn from the Japanese textures.

    gfxmenu.py [--show]     writes gfx/en/onmem_03_NN.png (the build puts them back: tools/tex.py, build.py)
Buttons: each style group (same frame and gradient) gives a blank button = per pixel the brightest colour over the
group (the text is always darker than the button), then the English label is drawn on it in the game's own ASCII
font (BOOT.BIN, made bold by OR-ing each row with itself shifted one pixel). --show also writes a 2x zoom of each
texture next to its original in work/gfx/.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import tex  # noqa: E402
import vwf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'gfx', 'en')
INK = (16, 16, 16, 255)

# texture entry -> [(style group: [(x, y, w, h, label)], ink)]; rects measured on the decoded textures
MENU_TABS = ['Items', 'Magic', 'Equip', 'Arts', 'Status', 'Loot', 'Config']
PACK_TABS = ['Items', 'Gear', 'Key']
SUB = ['Use', 'Swap', 'Sort', 'Drop', 'Edit', 'Save', 'AI', 'SYS']
SHOP = ['Buy', 'Sell', 'Exit']
BUTTONS = {
    (3, 2): [  # gold tabs (y 0 normal, 32 lit), green pack tabs beside them, blue sub-buttons (66, 98), shop (128)
        ([(48 * i, 0, 46, 32, s) for i, s in enumerate(MENU_TABS)], INK),
        ([(48 * i, 32, 46, 32, s) for i, s in enumerate(MENU_TABS)], INK),
        ([(337 + 48 * i, 0, 44, 32, s) for i, s in enumerate(PACK_TABS)], INK),
        ([(337 + 48 * i, 32, 44, 32, s) for i, s in enumerate(PACK_TABS)], INK),
        ([(48 * i, 66, 46, 28, s) for i, s in enumerate(SUB)], INK),
        ([(48 * i, 98, 46, 28, s) for i, s in enumerate(SUB)], INK),
        ([(48 * i, 128, 46, 32, s) for i, s in enumerate(SHOP)], INK),
        ([(144 + 48 * i, 128, 46, 32, s) for i, s in enumerate(SHOP)], INK),
    ],
}


# Button capitals: 9 rows, 2-pixel stems (drawn for this project; no licence to track)
CAPS = {
    'A': ['.###.', '##.##', '##.##', '##.##', '#####', '##.##', '##.##', '##.##', '##.##'],
    'B': ['####.', '##.##', '##.##', '##.##', '####.', '##.##', '##.##', '##.##', '####.'],
    'C': ['.####', '##...', '##...', '##...', '##...', '##...', '##...', '##...', '.####'],
    'D': ['####.', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '####.'],
    'E': ['#####', '##...', '##...', '##...', '####.', '##...', '##...', '##...', '#####'],
    'F': ['#####', '##...', '##...', '##...', '####.', '##...', '##...', '##...', '##...'],
    'G': ['.####', '##...', '##...', '##...', '##.##', '##.##', '##.##', '##.##', '.####'],
    'H': ['##.##', '##.##', '##.##', '##.##', '#####', '##.##', '##.##', '##.##', '##.##'],
    'I': ['##', '##', '##', '##', '##', '##', '##', '##', '##'],
    'K': ['##.##', '##.##', '##.##', '####.', '###..', '####.', '##.##', '##.##', '##.##'],
    'L': ['##...', '##...', '##...', '##...', '##...', '##...', '##...', '##...', '#####'],
    'M': ['##...##', '###.###', '#######', '##.#.##', '##.#.##', '##...##', '##...##', '##...##', '##...##'],
    'N': ['##..##', '###.##', '###.##', '######', '##.###', '##.###', '##..##', '##..##', '##..##'],
    'O': ['.###.', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '.###.'],
    'P': ['####.', '##.##', '##.##', '##.##', '####.', '##...', '##...', '##...', '##...'],
    'Q': ['.###.', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.#.', '.##.#'],
    'R': ['####.', '##.##', '##.##', '##.##', '####.', '##.##', '##.##', '##.##', '##.##'],
    'S': ['.####', '##...', '##...', '##...', '.###.', '...##', '...##', '...##', '####.'],
    'T': ['######', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..'],
    'U': ['##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '.###.'],
    'V': ['##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '##.##', '.###.', '..#..'],
    'W': ['##...##', '##...##', '##...##', '##...##', '##.#.##', '##.#.##', '#######', '###.###', '##...##'],
    'X': ['##.##', '##.##', '##.##', '.###.', '..#..', '.###.', '##.##', '##.##', '##.##'],
    'Y': ['##..##', '##..##', '##..##', '.####.', '..##..', '..##..', '..##..', '..##..', '..##..'],
    ' ': ['..', '..', '..', '..', '..', '..', '..', '..', '..'],
}


def caps_w(s, track=1):
    return sum(len(CAPS[c][0]) for c in s) + track * (len(s) - 1)


def draw_caps(im, x, y, s, ink, track=1):
    for c in s:
        g = CAPS[c]
        for r, row in enumerate(g):
            for k, ch in enumerate(row):
                if ch == '#':
                    im.putpixel((x + k, y + r), ink)
        x += len(g[0]) + track


def font():
    boot = bytearray(open(os.path.join(ROOT, 'work', 'jp', 'BOOT.BIN'), 'rb').read())
    return vwf.font(boot)


def glyph(f, c, bold):
    i = ord(c) - 0x20
    rows = f[i * 16:i * 16 + 16]
    w = f[vwf.WIDTHS + i] - 1  # ink width
    if bold:
        rows, w = bytes(r | r >> 1 for r in rows), w + 1
    return rows, w


def text_w(f, s, bold, track):
    return sum(3 if c == ' ' else glyph(f, c, bold)[1] for c in s) + track * (len(s) - 1)


def draw(im, f, x, y, s, ink, bold, track):
    for c in s:
        if c == ' ':
            x += 3 + track
            continue
        rows, w = glyph(f, c, bold)
        for r, b in enumerate(rows):
            for k in range(8):
                if b & 0x80 >> k:
                    im.putpixel((x + k, y + r), ink)
        x += w + track


def lum(c):
    return c[0] * 3 + c[1] * 6 + c[2] if c[3] else -1


def blank(im, rects):
    """Per pixel, the brightest colour over the group's buttons: a button with no text."""
    w, h = rects[0][2], rects[0][3]
    out = im.crop((rects[0][0], rects[0][1], rects[0][0] + w, rects[0][1] + h))
    for x0, y0, _, _, _ in rects[1:]:
        other = im.crop((x0, y0, x0 + w, y0 + h))
        for y in range(h):
            for x in range(w):
                a, b = out.getpixel((x, y)), other.getpixel((x, y))
                if lum(b) > lum(a):
                    out.putpixel((x, y), b)
    # ink every button had at the same spot: buttons are left-right symmetric, then smooth away dark specks
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            a, b = out.getpixel((x, y)), out.getpixel((w - 1 - x, y))
            if lum(b) > lum(a):
                out.putpixel((x, y), b)
    for _ in range(3):
        for y in range(5, h - 5):
            for x in range(5, w - 5):
                nb = sorted((out.getpixel((x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                             if dx or dy), key=lum)
                if lum(out.getpixel((x, y))) < lum(nb[4]) - 60:
                    out.putpixel((x, y), nb[5])
    return out


def label(im, x0, y0, w, h, s, ink, pad=4):
    """Draw s in button capitals, centred."""
    s = s.upper()
    tw = caps_w(s)
    if tw > w - 2 * pad:
        raise ValueError('%r is %d px, the button holds %d' % (s, tw, w - 2 * pad))
    draw_caps(im, x0 + (w - tw + 1) // 2, y0 + (h - 9) // 2, s, ink)


def build(show=False):
    from PIL import Image
    boot = open(os.path.join(ROOT, 'work', 'jp', 'BOOT.BIN'), 'rb').read()
    data = open(os.path.join(ROOT, 'work', 'jp', 'onmem.bin'), 'rb').read()
    toc = arc.toc(boot, 'onmem.bin')
    f = font()
    os.makedirs(OUT, exist_ok=True)
    for (sec, ent), groups in BUTTONS.items():
        o, s = toc[sec]
        raw = tex.unpack(data[o:o + s])[ent]
        orig = tex.to_image(raw)
        im = orig.copy()
        for rects, ink in groups:
            b = blank(orig, rects)
            for x0, y0, w, h, text in rects:
                im.paste(b, (x0, y0))
                label(im, x0, y0, w, h, text, ink)
        name = 'onmem_%02d_%02d.png' % (sec, ent)
        im.save(os.path.join(OUT, name))
        if show:
            both = Image.new('RGBA', (im.width, im.height * 2), (40, 40, 60, 255))
            both.alpha_composite(orig, (0, 0))
            both.alpha_composite(im, (0, im.height))
            both.resize((both.width * 2, both.height * 2), Image.NEAREST).save(
                os.path.join(ROOT, 'work', 'gfx', 'cmp_' + name))
        print(name)


if __name__ == '__main__':
    build('--show' in sys.argv)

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
    'J': ['...##', '...##', '...##', '...##', '...##', '...##', '...##', '##.##', '.###.'],
    'K': ['##.##', '##.##', '##.##', '####.', '###..', '####.', '##.##', '##.##', '##.##'],
    'Z': ['#####', '...##', '...##', '..##.', '.##..', '##...', '##...', '##...', '#####'],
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


def blank(im, rects, mirror=True):
    """Per pixel, the brightest colour over the group's buttons: a button with no text (mirror: the button is
    left-right symmetric, which fills ink every member had at the same spot)."""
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
    for y in range(4, h - 4) if mirror else ():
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


# 4x7 micro capitals for the 16x12 stat labels (攻防早), drawn with a 1-pixel outline
TINY = {
    'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'T': ['####', '.##.', '.##.', '.##.', '.##.', '.##.', '.##.'],
    'K': ['#..#', '#.#.', '##..', '##..', '#.#.', '#..#', '#..#'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'F': ['####', '#...', '#...', '###.', '#...', '#...', '#...'],
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
}
WHITE, BLACK, CLEAR = (251, 248, 247, 255), (10, 10, 10, 255), (0, 0, 0, 0)


def pixels_of(rows_fn):
    """[(x, y)] lit by a drawing function that calls put(x, y)."""
    pts = []
    rows_fn(lambda x, y: pts.append((x, y)))
    return pts


def outlined(im, pts, ink, line):
    """Draw pts in ink with a one-pixel outline (8 neighbours) in line."""
    on = set(pts)
    for x, y in on:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in on:
                    im.putpixel((x + dx, y + dy), line)
    for x, y in on:
        im.putpixel((x, y), ink)


def caps_pts(x, y, s, track=1, scale=1):
    def go(put):
        cx = x
        for c in s:
            for r, row in enumerate(CAPS[c]):
                for k, ch in enumerate(row):
                    if ch == '#':
                        for i in range(scale):
                            for j in range(scale):
                                put(cx + k * scale + i, y + r * scale + j)
            cx += (len(CAPS[c][0]) + track) * scale
    return pixels_of(go)


def tiny_pts(x, y, s):
    def go(put):
        cx = x
        for c in s:
            for r, row in enumerate(TINY[c]):
                for k, ch in enumerate(row):
                    if ch == '#':
                        put(cx + k, y + r)
            cx += 5
    return pixels_of(go)


def font_pts(f, x, y, s, bold=True, track=1):
    def go(put):
        cx = x
        for c in s:
            if c == ' ':
                cx += 3 + track
                continue
            rows, w = glyph(f, c, bold)
            for r, b in enumerate(rows):
                for k in range(8):
                    if b & 0x80 >> k:
                        put(cx + k, y + r)
            cx += w + track
    return pixels_of(go)


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def centre(pts, x0, y0, w, h):
    """pts moved so their ink box is centred in the rect."""
    a, b, c, d = bbox(pts)
    dx, dy = x0 + (w - (c - a)) // 2 - a, y0 + (h - (d - b)) // 2 - b
    return [(x + dx, y + dy) for x, y in pts]


def fill_rows(im, x0, y0, w, h, margin=40):
    """Text off a banner whose shading runs top to bottom: per row, pixels clearly darker than the row's commonest
    bright colour take that colour."""
    from collections import Counter
    for y in range(y0, y0 + h):
        row = [im.getpixel((x, y)) for x in range(x0, x0 + w)]
        common = Counter(c for c in row if c[3]).most_common()
        ref = max((c for c, n in common[:4]), key=lum)
        for x in range(x0, x0 + w):
            c = im.getpixel((x, y))
            if lum(c) < lum(ref) - margin * 10 or (c[0] > 200 and c[1] > 200 and c[2] > 200 and ref[2] < 150):
                im.putpixel((x, y), ref)


def inpaint(im, cx, cy, r, is_text):
    """Fill the pixels within radius r of (cx, cy) that is_text(c) says are lettering, from their neighbours
    (repeated averaging: the ball's shading is smooth)."""
    hole = {(x, y) for x in range(cx - r, cx + r + 1) for y in range(cy - r, cy + r + 1)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and is_text(im.getpixel((x, y)))}
    known = {}
    for x in range(cx - r - 1, cx + r + 2):
        for y in range(cy - r - 1, cy + r + 2):
            if (x, y) not in hole:
                known[(x, y)] = im.getpixel((x, y))
    todo = set(hole)
    while todo:
        done = {}
        for x, y in todo:
            nb = [known[p] for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if p in known]
            if len(nb) >= 2 or (nb and len(todo) < 8):
                done[(x, y)] = tuple(sum(c[i] for c in nb) // len(nb) for i in range(4))
        if not done:
            break
        known.update(done)
        todo -= set(done)
    for p in hole:
        if p in known:
            im.putpixel(p, known[p])


HUD_NAMES = ['Raijin', 'Yuno', 'Yumemi', 'Zengo', 'Ace', 'Bear', 'Bob', 'Seiya', 'Kamon']
HUD_NAMES2 = ['Billy', 'Cherry']
BANNERS = [['RAIJIN', 'YUNO', 'YUMEMI', 'ZENGO', 'ACE', 'BEAR'], ['BOB', 'SEIYA', 'KAMON', 'BILLY', 'CHERRY']]
STATUS_BALLS = ['PO', 'AC', 'SI', 'BL', 'CO', 'DM', 'SL', 'CF', 'PA']   # 毒 酸 黙 闇 カゼ 殺 眠 乱 痺
ELEMENTS = [(0, 'LI'), (24, 'TH'), (48, 'WA'), (72, 'EA'), (96, 'WI'), (120, 'FI'), (336, 'DA')]  # 光雷水地風火 闇
BATTLE = ['Attack', 'Magic', 'Arts', 'Items', 'Guard', 'Flee', 'AI']
BUTTONS[(3, 1)] = [([(48 * i, 0, 46, 32, s) for i, s in enumerate(BATTLE)], INK),
                   ([(48 * i, 32, 46, 32, s) for i, s in enumerate(BATTLE)], INK)]


def texture_00(im, f):
    """HUD names (white, outlined, 56x24 cells: the HUD shows the whole cell), status balls, 攻防早 labels."""
    for row, (y0, names) in enumerate(((18, HUD_NAMES), (47, HUD_NAMES2))):
        for i, s in enumerate(names):
            x0 = 56 * i
            for x in range(x0, x0 + 56):
                for y in range(y0, y0 + 27):
                    im.putpixel((x, y), CLEAR)
            outlined(im, centre(font_pts(f, 0, 0, s), x0, y0, 56, 25), WHITE, BLACK)
    for i, s in enumerate(STATUS_BALLS):  # 24x24 balls at y 136: lettering is white or black outline
        cx, cy = 24 * i + 11, 147
        inpaint(im, cx, cy, 8, lambda c: (min(c[:3]) > 200) or max(c[:3]) < 60)
        outlined(im, centre(caps_pts(0, 0, s), 24 * i, 136, 23, 23), WHITE, BLACK)
    for x0, s in ((384, 'ATK'), (400, 'DEF'), (416, 'SPD')):
        for x in range(x0, x0 + 16):
            for y in range(128, 140):
                im.putpixel((x, y), CLEAR)
        pts = tiny_pts(0, 0, s)
        outlined(im, centre(pts, x0, 128, 16, 12), WHITE, BLACK)


def texture_01(im, f):
    """Element badges (black disc, coloured kanji) -> two capitals in the kanji's colour."""
    from collections import Counter
    for x0, s in ELEMENTS:
        cx, cy = x0 + 11, 99
        ink = max((im.getpixel((x, y)) for x in range(cx - 7, cx + 8) for y in range(cy - 7, cy + 8)),
                  key=lambda c: max(c[:3]) + (max(c[:3]) - min(c[:3])))  # the brightest, most saturated stroke
        disc = Counter(im.getpixel((cx + dx, cy + dy)) for dx, dy in ((-8, 0), (8, 0), (0, -8), (0, 8))
                       ).most_common(1)[0][0]
        for x in range(cx - 8, cx + 9):
            for y in range(cy - 8, cy + 9):
                if (x - cx) ** 2 + (y - cy) ** 2 <= 64:
                    im.putpixel((x, y), disc)
        for x, y in centre(caps_pts(0, 0, s), x0, 88, 23, 23):
            im.putpixel((x, y), ink)


def texture_03(im, f):
    """Status-screen name banners (80x30 cells, one template: blank() over all eleven) and the 装備 / 勲章 plates."""
    from collections import Counter
    rects = [(80 * i, 32 * row, 80, 30, s) for row, names in enumerate(BANNERS) for i, s in enumerate(names)]
    # the kanji have white highlight edges, so take the commonest colour per pixel over the eleven banners
    def gold(c):
        return c[3] and c[0] > 120 and c[0] - c[2] > 60

    b = im.crop((0, 0, 80, 30))
    for y in range(30):
        # the plate is flat along a row between its curled ends: one colour per row, the commonest over all banners
        row = Counter(c for x0, y0, _, _, _ in rects for x in range(8, 72)
                      for c in [im.getpixel((x0 + x, y0 + y))] if gold(c))
        for x in range(80):
            if 8 <= x < 72 and row:
                b.putpixel((x, y), row.most_common(1)[0][0])
            else:
                b.putpixel((x, y), Counter(im.getpixel((x0 + x, y0 + y))
                                           for x0, y0, _, _, _ in rects).most_common(1)[0][0])
    for x0, y0, w, h, s in rects:
        im.paste(b, (x0, y0))
        pts = centre(caps_pts(0, 0, s, scale=2), x0, y0, w, h)
        assert bbox(pts)[2] - bbox(pts)[0] <= w - 4, s
        for x, y in pts:
            im.putpixel((x, y), INK)
    for y0, s in ((64, 'EQUIP'), (88, 'MEDALS')):
        fill_rows(im, 262, y0 + 3, 62, 16)
        for x, y in centre(caps_pts(0, 0, s), 248, y0, 84, 22):
            im.putpixel((x, y), INK)
    # the game's own "NEXTEXP" label (10 px letter cells from x 337; LEVEL 32 rows above) -> "NEXT LV" (user ruling)
    cell = lambda x, y: im.crop((x, y, x + 10, y + 13))
    blank_, l_, v_ = cell(407, 96), cell(337, 64), cell(357, 64)
    for x, c in ((377, blank_), (387, blank_), (397, blank_), (382, l_), (392, v_)):  # half-cell word gap
        im.paste(c, (x, 96))


def texture_logo(im, f):
    """Title logo: the Japanese stays (D7); 天外魔境's English name goes beside it, as "The Apocalypse IV" sits under
    第四の黙示録 (x 196..319, rows 0..34 are empty; below the logo there is room only under the title menu)."""
    pts = centre(font_pts(f, 0, 0, 'Far East of Eden', track=0), 200, 8, 118, 26)
    assert all(im.getpixel((x + dx, y + dy))[3] == 0 for x, y in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    outlined(im, pts, WHITE, BLACK)


EXTRA = {(3, 0): texture_00, (3, 1): texture_01, (3, 3): texture_03, (1, 14): texture_logo}


def build(show=False):
    from PIL import Image
    boot = open(os.path.join(ROOT, 'work', 'jp', 'BOOT.BIN'), 'rb').read()
    data = open(os.path.join(ROOT, 'work', 'jp', 'onmem.bin'), 'rb').read()
    toc = arc.toc(boot, 'onmem.bin')
    f = font()
    os.makedirs(OUT, exist_ok=True)
    for sec, ent in sorted(set(BUTTONS) | set(EXTRA)):
        o, s = toc[sec]
        raw = tex.unpack(data[o:o + s])[ent]
        orig = tex.to_image(raw)
        im = orig.copy()
        for rects, ink in BUTTONS.get((sec, ent), []):
            b = blank(orig, rects)
            for x0, y0, w, h, text in rects:
                im.paste(b, (x0, y0))
                label(im, x0, y0, w, h, text, ink)
        if (sec, ent) in EXTRA:
            EXTRA[sec, ent](im, f)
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

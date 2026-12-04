"""English prop signs, chapter captions and minigame art (area archives and minigame packs), drawn over the
Japanese textures.

    gfxprops.py [--show] [--orig]   writes gfx/en/<file>_<sec>_<entry>.png (build.py puts them back)
--show also writes the original over the redraw at 2x into work/gfx/props/ (after a round trip through the
texture's CLUT, so the preview shows the colours the game will). --orig only dumps the originals there.
Lettering: the game's 8x16 font (gfxmenu.font_pts) for small text, TrueType from fonts/ (typeset) for big text.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import build  # noqa: E402
import gfxmenu as gm  # noqa: E402
import tex  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
os.environ.setdefault('TYPESET_FONTS', os.path.join(gm.ROOT, 'fonts'))
import typeset as ts  # noqa: E402

ROOT = gm.ROOT
OUT = gm.OUT
WORK = os.path.join(ROOT, 'work', 'gfx', 'props')
_files = {}


def raw_of(name, sec, ent):
    """The raw texture entry of (archive or minigame file, section, entry); minigame files are section 0."""
    if name not in _files:
        _files[name] = build.read_files(build.ISO, [name, 'BOOT.BIN'])
    d = _files[name]
    if name in build.MINI_FILES:
        return tex.unpack(d[name])[ent]
    o, s = arc.toc(d['BOOT.BIN'], name)[sec]
    return tex.unpack(d[name][o:o + s])[ent]


def roundtrip(raw, im):
    """im as the game will show it: through from_image (colours snap to the CLUT) and back."""
    return tex.to_image(tex.from_image(raw, 0, im.size, list(im.getdata())))


def todo(im, f):
    pass


def caption(text):
    """Chapter caption (352x32, grey-ramp white on black, thin 13 px anti-aliased lettering), centred."""
    def go(im, f):
        im.paste((0, 0, 0, 255), (0, 0) + im.size)
        ts.text_image(im.width, 17, text, 'sans-b', size=16, tracking=1, canvas=im, box=(0, 4, im.width, 18))
    return go


def dark(limit):
    return lambda c: c[3] and gm.lum(c) < limit


def erase(im, x0, y0, w, h, is_text):
    """Fill the lettering pixels inside the rect from their neighbours (repeated averaging, outside in)."""
    fill_hole(im, {(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h) if is_text(im.getpixel((x, y)))})


def erase_noise(im, x0, y0, w, h, is_text, seed=1):
    """For textured grounds (cork): each lettering pixel in the rect takes a random clean pixel from the rect."""
    import random
    rnd = random.Random(seed)
    box = [(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)]
    near = lambda x, y: any(is_text(im.getpixel((x + dx, y + dy))) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    hole = [p for p in box if near(*p)]
    clean = [im.getpixel(p) for p in box if p not in set(hole)]
    for p in hole:
        im.putpixel(p, rnd.choice(clean))


def put(im, pts, ink):
    for p in pts:
        im.putpixel(p, ink)


def art_pts(x, y, rows):
    return [(x + k, y + r) for r, row in enumerate(rows) for k, ch in enumerate(row) if ch == '#']


FEMALE = ['..###..', '.#...#.', '#.....#', '#.....#', '#.....#', '.#...#.', '..###..', '...#...', '.#####.',
          '...#...', '...#...']
MALE = ['....####', '......##', '.....#.#', '..###..#', '.#...#..', '#.....#.', '#.....#.', '#.....#.', '.#...#..',
        '..###...']


def bath(im, f):
    """Bathhouse hall: tags 姫 / 殿 (women / men) on the door posts -> ♀ / ♂, plaque 桧風呂 (cypress bath) -> BATH.
    The kanji are dark ink on orange wood: fill them from the wood around, then draw in the same ink."""
    ink = min((im.getpixel((x, y)) for x in range(97, 112) for y in range(35, 46)), key=gm.lum)
    for rect in ((95, 33, 18, 15), (415, 33, 19, 15), (240, 33, 50, 16)):
        erase(im, *rect, dark(1300))
    put(im, gm.centre(art_pts(0, 0, FEMALE), 96, 34, 17, 13), ink)
    put(im, gm.centre(art_pts(0, 0, MALE), 416, 34, 17, 13), ink)
    put(im, gm.centre(gm.caps_pts(0, 0, 'BATH', track=2), 240, 34, 50, 13), ink)


def lottery(im, f):
    """Chinatown lottery stall (day and night copies, same layout): yellow board 宝くじ in red -> LOTTERY; red side
    board, 宝くじ in yellow down it -> LOT / TO. Flat boards: refill with the board colour, colours read at fixed
    pixels so the night copy gets its own."""
    for (x0, y0, w, h), board, ink, text in (((35, 65, 100, 19), (36, 82), (56, 65), 'LOTTERY'),
                                             ((280, 101, 29, 38), (281, 137), (300, 105), 'LOT\nTO')):
        b, c = im.getpixel(board), im.getpixel(ink)
        im.paste(b, (x0, y0, x0 + w, y0 + h))
        ts.text_image(0, 0, text, 'sans-b', fill=c, tracking=1, spacing=-3, canvas=im, box=(x0 + 1, y0, w - 2, h))


def torai(im, f):
    """Torai's intro card: the yellow plaque 都来 (his name, two big black kanji) -> TORAI stacked the same way."""
    from collections import Counter
    yellow = lambda c: c[0] > 200 and c[1] > 200 and c[2] < 120
    for y in range(40, 233):  # flat along a row inside its 2 px rim, shaded top to bottom: commonest yellow per row
        ref = Counter(c for x in range(95, 191) for c in [im.getpixel((x, y))] if yellow(c)).most_common(1)[0][0]
        im.paste(ref, (97, y, 189, y + 1))
    for i, c in enumerate('TORAI'):
        fit_ink(im, (100, 45 + 37 * i, 86, 36), c, 'impact', (7, 7, 7, 255), width=0, stretch=2.6)


def fit_ink(im, box, text, font_name, fill, line=None, width=2, stretch=1.0, spacing=0):
    """Draw text so its ink fills box (x, y, w, h) as far as the aspect allows (stretch > 1 lets it widen), centred,
    with an outline `width` px wide in `line` added after scaling."""
    from PIL import Image, ImageFilter
    x, y, w, h = box
    w0, h0 = w - 2 * width, h - 2 * width
    big = ts.text_image(2000, 600, text, font_name, size=160, fill=(255, 255, 255, 255), spacing=spacing)
    big = big.crop(big.getbbox())
    sy = min(h0 / big.height, w0 / big.width)
    sx = min(w0 / big.width, sy * stretch)
    sw, sh = round(big.width * sx), round(big.height * sy)
    mask = big.resize((sw, sh), Image.LANCZOS).split()[3]
    pad = Image.new('L', (sw + 2 * width, sh + 2 * width))
    pad.paste(mask, (width, width))
    ox, oy = x + (w - pad.width) // 2, y + (h - pad.height) // 2
    if line:
        im.paste(Image.new('RGBA', pad.size, line), (ox, oy), pad.filter(ImageFilter.MaxFilter(2 * width + 1)))
    im.paste(Image.new('RGBA', pad.size, fill), (ox, oy), pad)
    return ox + width, sx  # the ink's left edge and the scale from the 160 px rendering


def recolour_words(im, text, font_name, left, scale, box, words, old):
    """After fit_ink(text): pixels of colour old under each (word, colour) in words get that colour (word = its
    first occurrence in text; x from the 160 px font's advance widths)."""
    f = ts.font(font_name, 160)
    ink0 = f.getbbox(text)[0]
    for word, c in words:
        i = text.index(word)
        a = left + (f.getlength(text[:i]) + f.getbbox(word)[0] - ink0) * scale
        b = left + (f.getlength(text[:i]) + f.getbbox(word)[2] - ink0) * scale
        for x in range(int(a) - 1, int(b) + 2):
            for y in range(box[1], box[1] + box[3]):
                if im.getpixel((x, y)) == old:
                    im.putpixel((x, y), c)


def sumo(text):
    """Sumo calls: one word sprite on a clear texture, in its colour (the commonest opaque one) with the dark outline,
    fitted to the Japanese ink box."""
    def go(im, f):
        from collections import Counter
        fill = Counter(c for c in im.getdata() if c[3] and c != (24, 24, 24, 255)).most_common(1)[0][0]
        clear = next(c for c in im.getdata() if not c[3])
        x0, y0, x1, y1 = im.getbbox()
        im.paste(clear, (0, 0) + im.size)
        fit_ink(im, (x0, y0, x1 - x0, y1 - y0), text, 'impact', fill, (24, 24, 24, 255), 2, stretch=1.3)
    return go


def shadowed(im, f, x, y, s, ink, shade):
    pts = gm.font_pts(f, x, y, s)
    put(im, [(a + 1, b + 1) for a, b in pts], shade)
    put(im, pts, ink)


def cork_labels(labels, x0, x1):
    """Lottery panels (cork board): white bold labels with a dark drop shadow between x0 and x1, one per ink row
    band found there; each is filled from the cork around it and redrawn left-aligned in the game font."""
    def go(im, f):
        white, shadow = lambda c: gm.lum(c) > 2000, lambda c: c[3] and gm.lum(c) < 500
        rows = [y for y in range(im.height) if any(white(im.getpixel((x, y))) for x in range(x0, x1))]
        bands = []
        for y in rows:
            if bands and y - bands[-1][1] <= 2:
                bands[-1][1] = y
            else:
                bands.append([y, y])
        bands = [b for b in bands if b[1] - b[0] >= 8]
        assert len(bands) == len(labels), bands
        ink = max((im.getpixel((x, y)) for y in rows for x in range(x0, x1)), key=gm.lum)
        shade = min((im.getpixel((x, y)) for y in rows for x in range(x0, x1 + 2)), key=gm.lum)
        for (a, b), s in zip(bands, labels):
            box = (x0 - 2, a - 3, x1 - x0 + 4, b - a + 11)
            cork = sorted(gm.lum(im.getpixel((x, y))) for x in range(box[0], box[0] + box[2])
                          for y in range(box[1], box[1] + box[3]))[box[2] * box[3] // 2]  # median: the bare cork
            erase_noise(im, *box, lambda c: white(c) or gm.lum(c) < cork * 0.8, seed=a)
            ts.text_image(0, 0, s, 'sans-b', size=14, fill=ink, shadow=(1, 1, shade), align='l', pad=0,
                          canvas=im, box=(x0, a - 2, x1 - x0, b - a + 4))
    return go


def robo_title(im, f):
    """Robo fight title bar: dark band (rows 10-49, shaded top to bottom) with ゲイシャロボ 対 キングマントー. Each row
    of the band is refilled with its own dark colour, then the names go back in italic with a grey drop."""
    from collections import Counter
    for y in range(10, 50):
        c = Counter(im.getpixel((x, y)) for x in range(480) if gm.lum(im.getpixel((x, y))) < 300).most_common(1)[0][0]
        im.paste(c, (20, y, 460, y + 1))
    italic = os.path.join(ROOT, 'fonts', 'LiberationSans-BoldItalic.ttf')
    for box, text, fill in (((28, 12, 186, 36), 'GEISHA ROBO', gm.WHITE), ((222, 18, 30, 26), 'vs', (0, 104, 248, 255)),
                            ((262, 12, 190, 36), 'KING MANTO', (248, 248, 0, 255))):
        x, y, w, h = box
        fit_ink(im, (x + 2, y + 2, w, h), text, italic, (80, 80, 80, 255), None, 1)
        fit_ink(im, box, text, italic, fill, (0, 0, 0, 255), 1)


def fill_hole(im, hole):
    """Fill the pixel set from its neighbours, outside in (smooth grounds: cloth, sky gradients)."""
    hole = set(hole)
    while hole:
        done = {}
        for x, y in hole:
            nb = [im.getpixel(p) for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if p not in hole]
            if len(nb) >= 2 or (nb and len(hole) < 8):
                done[(x, y)] = tuple(sum(c[i] for c in nb) // len(nb) for i in range(4))
        assert done, 'fill_hole: hole with no edge'
        for p, c in done.items():
            im.putpixel(p, c)
        hole -= set(done)


def slanted(im, centre, angle, size, text, fill):
    """Text fitted to size (w, h), rotated by angle degrees (counter-clockwise), centred on centre."""
    from PIL import Image
    layer = Image.new('RGBA', size, (0, 0, 0, 0))
    fit_ink(layer, (0, 0) + size, text, 'sans-b', fill, None, 0, stretch=1.2)
    layer = layer.rotate(angle, Image.BICUBIC, expand=True)
    im.alpha_composite(layer, (centre[0] - layer.width // 2, centre[1] - layer.height // 2))


def manto_ribbons(im, f):
    """King Manto's ribbons 宇宙一 / 町内一 (best in the universe / best on the block): black brush kanji along
    slanted cream cloth, with Manto's head between them. The kanji are the small grey/black components in each
    ribbon's zone (the head outline is one big component, so it stays); they are filled from the cloth, then the
    English goes along the same slant."""
    # ink and its anti-aliased rim on the cream (cream lum ~2450; the navy sky is bluer than it is red)
    is_ink = lambda c: c[2] - c[0] < 30 and gm.lum(c) < 2150
    manto = lambda c: (c[2] > c[0] + 40 and gm.lum(c) > 800) or (c[0] > 180 and c[1] < 120)  # light fur, pink skin
    near = lambda x, y: any(manto(im.getpixel((x + dx, y + dy))) for dx in range(-2, 3) for dy in range(-2, 3))
    kanji = [(70, 50, 124, 100), (120, 18, 170, 86), (168, 12, 222, 42),     # 宇 宙 一, then 町 内 一
             (260, 2, 318, 52), (310, 22, 360, 88), (355, 60, 410, 90)]
    fill_hole(im, {(x, y) for x0, y0, x1, y1 in kanji for x in range(x0, x1) for y in range(y0, y1)
                   if is_ink(im.getpixel((x, y))) and not near(x, y)})
    slanted(im, (143, 54), 23, (140, 24), 'No.1 IN SPACE', (0, 0, 0, 255))
    slanted(im, (342, 56), -21, (142, 20), 'No.1 ON THE BLOCK', (0, 0, 0, 255))


def robo_caption(text):
    """Robo saying of the day: white lettering on the black bar at rows 248-271."""
    def go(im, f):
        im.paste((0, 0, 0, 255), (0, 248, im.width, 272))
        ts.text_image(0, 0, text, 'sans-b', size=17, fill=(255, 255, 255, 255), canvas=im, box=(0, 248, im.width, 24))
    return go


SECTORS = ['FOOD', 'LUMBER', 'ELECTRONICS', 'STEEL', 'LEISURE']  # as in the script (S293, S528)
# 4x7 thin capitals (gfxmenu.TINY plus the letters the legend needs)
MICRO = {**gm.TINY,
         'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
         'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
         'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
         'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#', '#...#', '#...#'],
         'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.'],
         'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
         'C': ['.###', '#...', '#...', '#...', '#...', '#...', '.###'],
         'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
         'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###']}


def micro_pts(x, y, s):
    pts = []
    for c in s:
        pts += art_pts(x, y, MICRO[c])
        x += len(MICRO[c][0]) + 1
    return pts


def micro_w(s):
    return sum(len(MICRO[c][0]) + 1 for c in s) - 1


def market_legend(dx, dy):
    """Stock market legend (black strip x 27-272, rows 0-17 of money entry 4; entry 0 has it at +dx, +dy): a
    coloured dash then 食品 木材 電子 鉄鋼 娯楽 in orange. "Electronics" does not fit the game font or the 9 px
    button capitals, so dashes shrink to 6 px and the names go in 4x7 thin capitals, spread evenly."""
    def go(im, f):
        dashes = [im.getpixel((dx + x + 5, dy + 8)) for x in (28, 77, 127, 178, 229)]
        ink = im.getpixel((dx + 45, dy + 5))
        x0, x1 = dx + 27, dx + 273
        im.paste((0, 0, 0, 255), (x0, dy, x1, dy + 18))
        widths = [6 + 2 + micro_w(s) for s in SECTORS]
        gap = (x1 - x0 - 2 - sum(widths)) / len(SECTORS)
        assert gap >= 3, 'market legend: %.1f px between entries' % gap
        x = x0 + 1 + gap / 2
        for s, c, w in zip(SECTORS, dashes, widths):
            im.paste(c, (round(x), dy + 8, round(x) + 6, dy + 10))
            put(im, micro_pts(round(x) + 8, dy + 6, s), ink)
            x += w + gap
    return go


def face_header(lines, rects):
    """Name / gag entry header on the oval wood plaque: dark brown lettering, white rim, dark drop below, one word
    picked out in colour. Everything in rects that is not plaque wood (~(180, 112, 78)) is filled from the wood,
    then lines = [(box, text, {word: colour})] are drawn."""
    brown, rim, drop = (81, 58, 31, 255), (251, 244, 237, 255), (120, 70, 45, 255)

    def go(im, f):
        wood = lambda c: abs(c[0] - 180) <= 16 and abs(c[1] - 112) <= 16 and abs(c[2] - 78) <= 16
        fill_hole(im, {(x, y) for x0, y0, x1, y1 in rects for x in range(x0, x1) for y in range(y0, y1)
                       if not wood(im.getpixel((x, y)))})
        for (x, y, w, h), text, accents in lines:
            fit_ink(im, (x + 1, y + 2, w, h), text, 'sans-b', drop, drop, 1)
            left, k = fit_ink(im, (x, y, w, h), text, 'sans-b', brown, rim, 1)
            recolour_words(im, text, 'sans-b', left, k, (x, y, w, h), accents.items(), brown)
    return go


# (file, section, entry) -> drawing function(im, font)
DRAW = {('area_01.bin', 8, 14): caption('1893   New Orleans, Louisiana'), ('area_02.bin', 8, 7): caption('1899   Alaska'),
        ('area_02.bin', 95, 6): torai, ('area_03.bin', 151, 0): bath,
        ('area_04.bin', 108, 0): lottery, ('area_04.bin', 108, 1): lottery,
        **{('sumou.bin', 0, e + 10): sumo(s) for e, s in enumerate(['FIGHT!', 'STILL IN!!', 'WIN', 'LOSE',
                                                                    'THIS BOUT'])},
        ('takara.bin', 0, 8): cork_labels(['Grand', '1st', '2nd', '3rd', '4th', '5th'], 43, 86),
        ('takara.bin', 0, 9): cork_labels(['Draws left'], 10, 84),
        ('robo.bin', 0, 7): robo_title,
        ('robo.bin', 0, 12): robo_caption('Saying of the day: "A talent will see you through!"'),
        ('robo.bin', 0, 13): lambda im, f: (manto_ribbons(im, f), robo_caption(
            'Saying of the day: "The pot calling the kettle black!"')(im, f)),
        ('money.bin', 0, 0): market_legend(182, 18), ('money.bin', 0, 4): market_legend(0, 0),
        ('face.bin', 0, 1): face_header([((140, 25, 78, 18), 'Enter a', {}),
                                         ((258, 30, 84, 13), 'name.', {'name': (40, 90, 210, 255)})],  # x-height
                                        [(136, 20, 222, 48), (252, 20, 350, 48)]),
        ('face.bin', 0, 2): face_header([((200, 9, 82, 20), 'Enter', {}),
                                         ((180, 32, 122, 25), 'a gag.', {'gag': (40, 160, 60, 255)})],
                                        [(150, 5, 330, 57)])}


def build_all(show=False, orig_only=False):
    from PIL import Image
    f = gm.font()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    for (name, sec, ent), fn in sorted(DRAW.items()):
        raw = raw_of(name, sec, ent)
        orig = tex.to_image(raw)
        out = '%s_%02d_%02d.png' % (name.split('.')[0], sec, ent)
        if orig_only:
            orig.resize((orig.width * 2, orig.height * 2), Image.NEAREST).save(os.path.join(WORK, 'orig_' + out))
            continue
        if fn is todo:
            continue
        im = orig.copy()
        fn(im, f)
        im = roundtrip(raw, im)
        im.save(os.path.join(OUT, out))
        if show:
            both = Image.new('RGBA', (im.width, im.height * 2), (40, 40, 60, 255))
            both.alpha_composite(orig, (0, 0))
            both.alpha_composite(im, (0, im.height))
            both.resize((both.width * 2, both.height * 2), Image.NEAREST).save(os.path.join(WORK, 'cmp_' + out))
        print(out)


if __name__ == '__main__':
    build_all('--show' in sys.argv, '--orig' in sys.argv)

"""The game's textures and the packs that hold them (onmem.bin sections, ...).

Pack (one archive section): 12-byte entries (offset, stored size, raw size) until offset 0; stored != raw means
LZ-compressed (tools/lz.py). Texture (a raw entry): 32-byte header
    u32 0x20 | u16 clut format (3 = RGBA8888, 1 = RGBA5551) | u16 colours-1 | u16 0 | u16 clut size / 32 |
    u32 pixel offset | u16 pixel format (4 = 4-bit, 5 = 8-bit CLUT) | u16 swizzled | u16 width | u16 height
then the CLUT (at 0x20) and the pixels (PSP swizzle: 16-byte x 8-row blocks). The game turns the offsets into
pointers in RAM. The pixel data often stops short of the declared height (rows() gives the rows present).
    entries(section) -> [(offset, stored, raw)]        unpack(section) -> [raw bytes]
    textures(raw) -> [(offset, header dict)]           to_image(raw, off) -> PIL RGBA      from_image(...)
CLI: tex.py dump FILE OUTDIR    every texture of every pack section of FILE as PNG (FILE in arc.TOCS)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import lz  # noqa: E402

HDR = struct.Struct('<IHHHHIHHHH')


def entries(sec):
    out = []
    for j in range(0, 0x800, 12):
        a, size, raw = struct.unpack_from('<3I', sec, j)
        if not a:
            break
        out.append((a, size, raw))
    return out


def unpack(sec):
    return [lz.decompress(sec[a:a + s], r) if s != r else sec[a:a + s] for a, s, r in entries(sec)]


def header(raw, off=0):
    if len(raw) < off + 32:
        return None
    hs, cfmt, cn, z, coff, poff, pfmt, swz, w, h = HDR.unpack_from(raw, off)
    if hs != 0x20 or z or cfmt > 3 or pfmt not in (4, 5) or swz > 1 or not (8 <= w <= 1024 and 1 <= h <= 1024):
        return None
    # +0x18: the stored row width in pixels (w is the power-of-two texture size); swizzled rows are whole 16 bytes
    stored, = struct.unpack_from('<H', raw, off + 0x18)
    bpp = 8 if pfmt == 5 else 4
    wb = (stored or w) * bpp // 8
    if swz:
        wb = (wb + 15) // 16 * 16
    return dict(cfmt=cfmt, colours=cn + 1, clut=coff, pixels=poff, fmt=pfmt, swizzled=swz, w=wb * 8 // bpp, h=h,
                tw=w)


def textures(raw):
    """Textures in a raw entry: one at 0 (the common case)."""
    h = header(raw)
    return [(0, h)] if h else []


def _swz(px, wbytes, h, back=False):
    o = bytearray(len(px))
    i = 0
    for by in range(0, h, 8):
        for bx in range(wbytes // 16):
            for y in range(min(8, h - by)):
                r = (by + y) * wbytes + bx * 16
                if back:
                    o[i:i + 16] = px[r:r + 16]
                else:
                    o[r:r + 16] = px[i:i + 16]
                i += 16
    return bytes(o)


def rows(raw, off, h):
    """(width in bytes, rows that have data): many textures stop short of their declared height."""
    wb = h['w'] * (8 if h['fmt'] == 5 else 4) // 8
    avail = len(raw) - off - h['pixels']
    return wb, min(h['h'], avail // wb // 8 * 8 if h['swizzled'] else avail // wb)


def clut(raw, off, h):
    """[(r, g, b, a)]: format 3 = RGBA8888, 1 = RGBA5551 (16-bit, alpha in the top bit); always at +0x20."""
    if h['cfmt'] == 3:
        c = raw[off + 0x20:off + 0x20 + 4 * h['colours']]
        return [tuple(c[i:i + 4]) for i in range(0, len(c), 4)]
    assert h['cfmt'] == 1, 'clut format %d' % h['cfmt']
    out = []
    for i in range(h['colours']):
        v, = struct.unpack_from('<H', raw, off + 0x20 + 2 * i)
        out.append(tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) + (255 if v >> 15 else 0,))
    return out


def to_image(raw, off=0):
    from PIL import Image
    h = header(raw, off)
    wb, n = rows(raw, off, h)
    px = raw[off + h['pixels']:off + h['pixels'] + wb * n]
    if h['swizzled']:
        px = _swz(px, wb, n)
    if h['fmt'] == 4:
        px = bytes(v for b in px for v in (b & 15, b >> 4))
    pal = clut(raw, off, h)
    pal += [(255, 0, 255, 255)] * (256 - len(pal))
    im = Image.new('RGBA', (h['w'], n))
    im.putdata([pal[p] for p in px])
    return im


def from_image(raw, off, size, pixels):
    """raw with the texture at off replaced by an image (size (w, h), RGBA pixels row-major; same size as
    to_image gives), colours mapped to the nearest CLUT entry."""
    h = header(raw, off)
    wb, n = rows(raw, off, h)
    pal = clut(raw, off, h)
    cache = {}

    def idx(c):
        if c not in cache:
            if c[3] == 0:
                zero = [i for i, p in enumerate(pal) if p[3] == 0]
                if zero:
                    cache[c] = zero[0]
                    return cache[c]
            cache[c] = min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
        return cache[c]
    assert tuple(size) == (h['w'], n), (size, h['w'], n)
    ix = [idx(c) for c in pixels]
    if h['fmt'] == 4:
        px = bytes(ix[i] | ix[i + 1] << 4 for i in range(0, len(ix), 2))
    else:
        px = bytes(ix)
    if h['swizzled']:
        px = _swz(px, wb, n, back=True)
    a = off + h['pixels']
    return raw[:a] + px + raw[a + len(px):]


def repack(sec, new):
    """sec with entries replaced: new = {entry index: raw bytes}. Each goes back compressed (if it was) into its own
    slot (up to the next entry), so nothing else moves; unchanged entries keep their original bytes."""
    sec = bytearray(sec)
    ents = entries(sec)
    for e, raw in new.items():
        a, s, r = ents[e]
        assert len(raw) == r, 'entry %d: raw size changed' % e
        data = lz.compress(raw) if s != r else raw
        end = ents[e + 1][0] if e + 1 < len(ents) else len(sec)
        assert a + len(data) <= end, 'entry %d: %d bytes do not fit its %d-byte slot' % (e, len(data), end - a)
        sec[a:end] = data + bytes(end - a - len(data))
        struct.pack_into('<I', sec, 12 * e + 4, len(data))
    return bytes(sec)


def put_pngs(secs, stem, folder):
    """secs (a list of pack sections, changed in place and returned) with every folder/<stem>_<sec>_<entry>.png put
    in (the texture redrawn at its size). A minigame .bin is one pack: pass [whole file], PNGs <stem>_00_<entry>."""
    import png
    todo = {}
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        parts = fn[:-4].rsplit('_', 2)
        if fn.endswith('.png') and parts[0] == stem:
            todo.setdefault(int(parts[1]), {})[int(parts[2])] = os.path.join(folder, fn)
    for k, pngs in todo.items():
        raws = unpack(secs[k])
        new = {}
        for e, p in pngs.items():
            w, h, px = png.read(p)
            new[e] = from_image(raws[e], 0, (w, h), px)
        secs[k] = repack(secs[k], new)
    return secs


def dump(name, outdir):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    boot = open(os.path.join(root, 'work/jp/BOOT.BIN'), 'rb').read()
    d = open(os.path.join(root, 'work/jp', name), 'rb').read()
    os.makedirs(outdir, exist_ok=True)
    n = 0
    for k, (o, s) in enumerate(arc.toc(boot, name)):
        sec = d[o:o + s]
        try:
            raws = unpack(sec)
        except Exception:
            continue
        for e, raw in enumerate(raws):
            for off, h in textures(raw):
                bg = __import__('PIL.Image', fromlist=['Image']).new('RGBA', (h['w'], rows(raw, off, h)[1]),
                                                                       (40, 40, 60, 255))
                bg.alpha_composite(to_image(raw, off))
                bg.convert('RGB').save(os.path.join(outdir, '%s_%02d_%02d.png' % (name.split('.')[0], k, e)))
                n += 1
    print(name, n, 'textures')


if __name__ == '__main__':
    if sys.argv[1:2] == ['dump']:
        dump(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)

"""Section archives (area_XX.bin, battle.bin, onmem.bin ...) and their TOCs in BOOT.BIN.

Each archive is a run of sections, each 2048-aligned. Its TOC is a list of (offset, size) u32 pairs in BOOT.BIN
(the decrypted ELF), found by tools/toc_scan.py. Library:
    toc(boot, name) -> [(off, size)]           sections(boot, name, data) -> [bytes]
    build(sections) -> (archive bytes, [(off, size)])      put_toc(boot bytearray, name, entries)
CLI: arc.py BOOT.BIN NAME ARCHIVE   lists sections with a Shift-JIS density guess.
"""
import struct
import sys

# archive name -> (file offset of its TOC in BOOT.BIN, number of sections)
TOCS = {
    'area_01.bin': (0x105c00, 159), 'area_02.bin': (0x1060f8, 247), 'area_03.bin': (0x1068b0, 416),
    'area_04.bin': (0x1075b0, 469), 'area_05.bin': (0x108458, 416), 'area_06.bin': (0x109158, 341),
    'area_07.bin': (0x109c00, 242), 'area_08.bin': (0x10a390, 378), 'area_09.bin': (0x10af60, 246),
    'area_10.bin': (0x10b710, 245), 'area_11.bin': (0x10beb8, 80), 'area_12.bin': (0x10c138, 129),
    'area_13.bin': (0x10c540, 148), 'area_14.bin': (0x10c9e0, 184), 'onmem.bin': (0x10cfa0, 6),
    'battle.bin': (0x10cfd0, 246),
}


def toc(boot, name):
    off, n = TOCS[name]
    return [struct.unpack_from('<2I', boot, off + 8 * i) for i in range(n)]


def sections(boot, name, data):
    return [data[o:o + s] for o, s in toc(boot, name)]


def build(secs, tail=b''):
    out = bytearray()
    ents = []
    for s in secs:
        ents.append((len(out), len(s)))
        out += s
        out += b'\0' * (-len(out) % 0x800)
    return bytes(out + tail), ents


def put_toc(boot, name, ents):
    off, n = TOCS[name]
    assert len(ents) == n
    for i, (o, s) in enumerate(ents):
        struct.pack_into('<2I', boot, off + 8 * i, o, s)


def sjis_density(b):
    """Share of bytes that sit in Shift-JIS kana/kanji pairs: a cheap 'is this text' guess."""
    k = hits = 0
    while k < len(b) - 1:
        c = b[k]
        if (0x81 <= c <= 0x9f or 0xe0 <= c <= 0xea) and 0x40 <= b[k + 1] <= 0xfc:
            hits += 2
            k += 2
        else:
            k += 1
    return hits / max(1, len(b))


if __name__ == '__main__':
    boot = open(sys.argv[1], 'rb').read()
    data = open(sys.argv[3], 'rb').read()
    for i, (o, s) in enumerate(toc(boot, sys.argv[2])):
        d = sjis_density(data[o:o + s])
        print(i, hex(o), hex(s), '%.2f' % d, data[o:o + 8].hex())

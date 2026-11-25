"""PRX relocations of BOOT.BIN: which code offsets the loader patches (R_MIPS_26 jal, HI16 lui, LO16, 32).

    relocs.py [BOOT.BIN] [START END]     list relocated offsets in [START, END) (code offsets = vaddr)
A code patch must leave every relocated word as it was (the loader rewrites it at load time), so
`build.check_relocs` refuses patches that touch one.
"""
import struct
import sys

TYPES = {2: 'R_MIPS_32', 4: 'R_MIPS_26', 5: 'R_MIPS_HI16', 6: 'R_MIPS_LO16'}


def relocs(boot):
    """{vaddr: type} from every 0x700000a0 (PSP REL) section; one PT_LOAD at vaddr 0, so vaddr = code offset."""
    shoff, = struct.unpack_from('<I', boot, 0x20)
    shnum, = struct.unpack_from('<H', boot, 0x30)
    out = {}
    for i in range(shnum):
        _, typ, _, _, off, size = struct.unpack_from('<6I', boot, shoff + 40 * i)
        if typ != 0x700000a0:
            continue
        for j in range(off, off + size, 8):
            r_off, info = struct.unpack_from('<2I', boot, j)
            out[r_off] = info & 0xff
    return out


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'work/jp/BOOT.BIN'
    lo, hi = (int(x, 0) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (0, 1 << 32)
    for a, t in sorted(relocs(open(path, 'rb').read()).items()):
        if lo <= a < hi:
            print('%06x %s' % (a, TYPES.get(t, t)))

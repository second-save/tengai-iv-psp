"""Section 0 of each area_XX.bin: u32 offset table (first offset = table size, last entry 0), then NUL-terminated
Shift-JIS strings ("\n" = line break).
    parse(sec) -> [bytes]   (strings without their NUL; the table's final 0 entry is not a string)
    pack(strs) -> bytes     (same layout, 4-byte aligned like the original)
"""
import struct


def parse(sec):
    n = struct.unpack_from('<I', sec, 0)[0] // 4
    offs = struct.unpack_from('<%dI' % n, sec, 0)
    assert offs[-1] == 0
    return [sec[o:sec.index(b'\0', o)] for o in offs[:-1]]


def pack(strs, align=4):
    n = len(strs) + 1
    out = bytearray(4 * n)
    offs = []
    for s in strs:
        offs.append(len(out))
        out += s + b'\0'
        out += b'\0' * (-len(out) % align)
    struct.pack_into('<%dI' % n, out, 0, *offs, 0)
    return bytes(out)

"""Import stubs of BOOT.BIN: stubs.py [BOOT.BIN] -> 'code_off library nid' per imported function.

A stub is the 8-byte jr/syscall pair the game jals into for a firmware call; its code offset is where a debugger
breakpoint catches every call (tools/debug/warp.py hooks sceDisplayWaitVblankStart this way).
"""
import struct
import sys

CODE = 0x54
LIB_STUB = (0xff510, 0x384)  # .lib.stub section (vaddr, size)


def stubs(boot):
    d = boot[CODE:]
    out = {}
    o, end = LIB_STUB[0], LIB_STUB[0] + LIB_STUB[1]
    while o < end:
        name_p, _, _, entsize, _, nfunc, nids, funcs = struct.unpack_from('<IHHBBHII', d, o)
        name = d[name_p:d.index(b'\0', name_p)].decode()
        for k in range(nfunc):
            out[funcs + 8 * k] = (name, struct.unpack_from('<I', d, nids + 4 * k)[0])
        o += entsize * 4
    return out


def find(boot, nid):
    return next(off for off, (_, n) in stubs(boot).items() if n == nid)


if __name__ == '__main__':
    b = open(sys.argv[1] if len(sys.argv) > 1 else 'work/jp/BOOT.BIN', 'rb').read()
    for off, (lib, nid) in sorted(stubs(b).items()):
        print('%06x %s %08x' % (off, lib, nid))

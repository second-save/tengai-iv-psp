"""Check a built area module in RAM: every string reference, as the PSP loader relocated it, reaches its text.

    prxcheck.py ISO STATE AREA      (STATE: a scene of that area, e.g. from tools/debug/warp.py --state-out)
Finds the module's load base by its code bytes, then for each `M` string of the built module follows each reference
(pointer word, or lui + lo pair) in RAM and compares the bytes there with the string the build wrote. Exit 1 on a miss.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso9660  # noqa: E402
import prxtext  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import psp  # noqa: E402

RAM, RAM_END = 0x08800000, 0x0a000000


def main():
    iso, state, area = sys.argv[1], sys.argv[2], int(sys.argv[3])
    name = 'area_%02d_dbg.prx' % area
    with open(iso, 'rb') as f:
        lba, ln = next((lba, ln) for p, lba, ln, _ in iso9660.listing(f) if p.endswith('/' + name))
        f.seek(lba * 2048)
        prx = f.read(ln)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rom', 'tengai4_jp.iso'),
              'rb') as f:
        lba, ln = next((lba, ln) for p, lba, ln, _ in iso9660.listing(f) if p.endswith('/' + name))
        f.seek(lba * 2048)
        orig = f.read(ln)
    base_off = prxtext._ph(prx)[0]
    rl = {va for va, _ in prxtext.relocs(prx)}
    # 64-byte code windows with no relocated word: one found exactly once in RAM gives the load base
    wins = [va for va in range(0x100, 0x10000, 4) if not any(va + k in rl for k in range(0, 64, 4))]
    r = psp.Run(os.environ['PPSSPP_HEADLESS'], iso, 'work/qa/prxcheck', state=state)
    try:
        r.run_to(1)
        ram = b''.join(r.ws.mem(a, 0x100000) for a in range(RAM, RAM_END, 0x100000))
        for win in wins[:200]:
            key = prx[base_off + win:base_off + win + 64]
            at = ram.find(key)
            if at >= 0 and ram.find(key, at + 1) < 0:
                break
        else:
            raise AssertionError('module %s not found once in RAM (is the state in area %d?)' % (name, area))
        load = RAM + at - win
        print('%s loaded at %08x' % (name, load))

        def rd(addr, n):
            return ram[addr - RAM:addr - RAM + n]

        bad = n = 0
        refs = prxtext.refs(prx)
        old = dict(prxtext.strings(orig))
        old_refs = prxtext.refs(orig)
        for va in old:
            for kind, at_va, lui in old_refs[va]:
                if kind == 'w32':
                    addr = struct.unpack('<I', rd(load + at_va, 4))[0]
                else:
                    hi = struct.unpack('<I', rd(load + lui, 4))[0] & 0xffff
                    lo = struct.unpack('<I', rd(load + at_va, 4))[0] & 0xffff
                    addr = ((hi << 16) + (lo ^ 0x8000) - 0x8000) & 0xffffffff
                to = [t for t, lst in refs.items() if at_va in {a for _, a, _ in lst}]
                want = prx[base_off + to[0]:prx.index(b'\0', base_off + to[0])]
                got = rd(addr, len(want) + 1)
                n += 1
                if got != want + b'\0':
                    bad += 1
                    print('ref %x (M%x): RAM %08x has %r, want %r' % (at_va, va, addr, got[:24], want[:24]))
        print('%d references checked, %d wrong' % (n, bad))
        sys.exit(1 if bad else 0)
    finally:
        r.close()


if __name__ == '__main__':
    main()

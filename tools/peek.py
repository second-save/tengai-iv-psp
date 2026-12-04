"""Read RAM from a PPSSPP state: peek.py ISO STATE CODEOFF:SIZE.. [--frames N] [--out F.bin]

Addresses are BOOT.BIN code offsets (RAM = 0x08804000 + off) unless they are >= 0x04000000 (raw VRAM/RAM).
Prints a hex dump of each range after running N frames (default 1). --out saves the last range raw.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import psp  # noqa: E402

LOAD = 0x08804000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('iso')
    ap.add_argument('state')
    ap.add_argument('ranges', nargs='+')
    ap.add_argument('--frames', type=int, default=1)
    ap.add_argument('--out')
    a = ap.parse_args()
    r = psp.Run(os.environ['PPSSPP_HEADLESS'], a.iso, 'work/qa/peek', state=a.state)
    try:
        r.run_to(a.frames)
        for rg in a.ranges:
            off, size = (int(x, 0) for x in rg.split(':'))
            addr = off if off >= 0x04000000 else LOAD + off
            data = r.ws.mem(addr, size)
            print('== %08x (code %x) +%x' % (addr, addr - LOAD, size))
            for i in range(0, size, 16):
                print('%08x  %s' % (addr + i, data[i:i + 16].hex(' ')))
            if a.out:
                open(a.out, 'wb').write(data)
    finally:
        r.close()


if __name__ == '__main__':
    main()

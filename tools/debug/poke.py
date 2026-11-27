"""Load a state, write RAM, play a short route, take shots: a probe for flags and menus.

    poke.py STATE CODEOFF=HEXBYTES [CODEOFF=HEXBYTES ...] [--route "30 -;8 triangle;60 -"] [--iso ISO]
            [--out DIR] [--state-out F] [--every N]
CODEOFF is a BOOT.BIN code offset (RAM = 0x08804000 + off), e.g. 0x192ad8=01. Route steps as in emu.py.
Shots: DIR/pNNNN.png every --every frames and DIR/final.png.
"""
import argparse
import base64
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp  # noqa: E402
from warp import psp  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('state')
    ap.add_argument('pokes', nargs='*')
    ap.add_argument('--route', default='60 -')
    ap.add_argument('--iso', default=warp.ISO)
    ap.add_argument('--out', default=os.path.join(warp.ROOT, 'work', 'qa', 'poke'))
    ap.add_argument('--state-out')
    ap.add_argument('--every', type=int, default=0)
    a = ap.parse_args()
    run = psp.Run(os.environ['PPSSPP_HEADLESS'], a.iso, a.out, state=a.state)
    run.ws.s.settimeout(60)
    try:
        run.run_to(2)
        for p in a.pokes:
            off, _, data = p.partition('=')
            run.ws.call('memory.write', address=warp.LOAD + int(off, 0),
                        base64=base64.b64encode(bytes.fromhex(data)).decode())
        f = 2
        for n, keys in psp.parse_route(a.route.replace(';', '\n')):
            run.press(set(keys))
            for g in range(f + 1, f + n + 1):
                if a.every and g % a.every == 0:
                    run.run_to(g)
                    run.shot('p%04d.png' % g)
            f += n
            run.run_to(f)
        run.press(set())
        print(run.shot('final.png'))
        if a.state_out:
            run.save_state(a.state_out)
    finally:
        run.close()


if __name__ == '__main__':
    main()

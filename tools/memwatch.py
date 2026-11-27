"""Who reads (or writes) a RAM range: break on each access from a PPSSPP state, log the PC and caller, resume.

    memwatch.py ISO STATE ADDR [SIZE] [--write | --exec] [--press circle] [--hits 40] [--find TEXT]
--find TEXT prints where TEXT sits in user RAM first (ADDR may then be given as find+N, e.g. find+3).
Code offsets: BOOT.BIN loads at 0x08804000, so code offset = PC - 0x08804000 (file offset = that + 0x54).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import psp  # noqa: E402

LOAD = 0x08804000


def resume(ws):
    ws.ticket += 1
    ws._send(1, json.dumps({'event': 'cpu.resume', 'ticket': ws.ticket}).encode())  # no ticketed reply


def regs(ws):
    r = ws.call('cpu.getAllRegs')
    return {n: v for c in r['categories'] if c['name'] == 'GPR' for n, v in zip(c['registerNames'], c['uintValues'])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('iso')
    ap.add_argument('state')
    ap.add_argument('addr')
    ap.add_argument('size', nargs='?', type=lambda s: int(s, 0), default=1)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--exec', action='store_true', help='break when code at ADDR runs (ADDR >= 0x08000000 or code offset)')
    ap.add_argument('--press', default='')
    ap.add_argument('--hits', type=int, default=40)
    ap.add_argument('--find')
    a = ap.parse_args()
    # STATE "none": cold boot (the debugger stops at the module entry, before any game code: boot-time loads)
    r = psp.Run(os.environ['PPSSPP_HEADLESS'], a.iso, 'work/qa/memwatch', state=None if a.state == 'none' else a.state)
    ws = r.ws
    ws.s.settimeout(60)
    try:
        base = 0
        if a.find:
            ram = b''.join(ws.mem(0x08800000 + o, 0x100000) for o in range(0, 0x1800000, 0x100000))
            hits = []
            i = ram.find(a.find.encode('cp932'))
            while i >= 0:
                hits.append(0x08800000 + i)
                i = ram.find(a.find.encode('cp932'), i + 1)
            print('found at', ' '.join(hex(h) for h in hits))
            base = hits[0] if hits else 0
        addr = base + int(a.addr.split('+')[1], 0) if a.addr.startswith('find') else int(a.addr, 0)
        if addr < 0x08000000:
            addr += LOAD
        if a.exec:
            ws.call('cpu.breakpoint.add', address=addr, enabled=True)
        else:
            ws.call('memory.breakpoint.add', address=addr, size=a.size, read=not a.write, write=a.write, enabled=True)
        if a.press:
            r.press(set(a.press.split('+')))
        seen = {}
        resume(ws)
        for n in range(a.hits):
            try:
                ev = ws.wait('cpu.stepping')
            except TimeoutError:
                print('no more hits in 60 s')
                break
            g = regs(ws)
            key = (ev.get('pc'), g['ra'])
            seen[key] = seen.get(key, 0) + 1
            if seen[key] == 1:
                print('pc %08x (code %05x)  ra %08x (code %05x)' % (key[0], key[0] - LOAD, g['ra'], g['ra'] - LOAD),
                      ' '.join('%s=%x' % (k, g[k]) for k in ('a0', 'a1', 'a2', 'a3', 'v0', 'v1', 's0', 's1', 's2')))
            if n == 3:
                r.press(set())
            resume(ws)
    finally:
        r.close()


if __name__ == '__main__':
    main()

"""Warp to any scene from a base state: the debug tool (phase 2).

    warp.py SCENE [--entrance N] [--entry N] [--iso ISO] [--base STATE] [--frames N] [--walk K] [--out DIR]
                  [--state-out F]
    warp.py --make-base [--iso ISO]           cold boot -> NEW GAME -> park free roam (scene 12): the base state
    (the warp needs free roam: during a dialogue the request is stored but not acted on)

How: the game changes scenes with 0x818bc(scene, dir, entrance, x, y) (map exits, event scripts). We stop the CPU
at the sceDisplayWaitVblankStart import stub, the once-a-frame vblank wait, and turn that call into a call to
0x818bc with our arguments (ra stays: it returns to the game's loop; one vblank wait is skipped). The game then
runs its own fade and scene load. Scene ids: tools/debug/scenes.tsv. Current scene: RAM 0x08996720.
"""
import argparse
import base64
import json
import os
import struct
import subprocess
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import psp  # noqa: E402

ROOT = os.path.dirname(TOOLS)
LOAD = 0x08804000
VBLANK_STUB = 0xff274   # sceDisplayWaitVblankStart (nid 984c27e7), tools/stubs.py
GOTO_SCENE = 0x818bc
SCENE = 0x08996720      # global struct (code 0x190e90) + 0x1890
BASE = os.path.join(ROOT, 'work', 'states', 'park.ppst')
ISO = os.path.join(ROOT, 'build', 'tengai4_en.iso')


def resume(ws):
    ws.ticket += 1
    ws._send(1, json.dumps({'event': 'cpu.resume', 'ticket': ws.ticket}).encode())  # no ticketed reply


def scene(ws):
    return int.from_bytes(ws.mem(SCENE, 4), 'little', signed=True)


def goto(run, scene_id, entrance=0, xy=(-1.0, -1.0), entry=0):
    """Make the game call 0x818bc(scene_id, 0, entrance, x, y) at its next vblank wait (-1, -1: default spot).
    entry: scene-entry script index (0 = default, -1 = none: no player)."""
    ws = run.ws
    ws.call('cpu.breakpoint.add', address=LOAD + VBLANK_STUB, enabled=True)
    resume(ws)
    while ws.wait('cpu.stepping') and ws.call('cpu.status')['pc'] != LOAD + VBLANK_STUB:
        resume(ws)
    ws.call('cpu.breakpoint.remove', address=LOAD + VBLANK_STUB)
    # what the map-exit caller (code 0x187a0) writes before it calls 0x818bc, plus the scene-entry script index
    # 0x1908fc (the event callers set it after 0x818bc; the loader 0x15388 runs entry script [idx] if idx < count).
    # 0 = the scene's own entry: spawns the player. The park leaves 99 (none), which loads the map without a player.
    for off, data in ((0x190d4e, b'\0'), (0x190d58, b'\0' * 4), (0x190e38, b'\0\0\0'), (0x11def8, b'\xd3\x02'),
                      (0x1908fc, bytes([entry & 0xff]))):
        ws.call('memory.write', address=LOAD + off, base64=base64.b64encode(data).decode())
    for reg, val in ((4, scene_id), (5, 0), (6, entrance)):  # a0 a1 a2
        ws.call('cpu.setReg', category=0, register=reg, value=val & 0xffffffff)
    for reg, v in zip((12, 13), xy):  # f12 f13, raw float bits
        ws.call('cpu.setReg', category=1, register=reg, value=struct.unpack('<I', struct.pack('<f', v))[0])
    ws.call('cpu.setReg', category=0, register=32, value=LOAD + GOTO_SCENE)  # pc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scene', nargs='?', type=lambda s: int(s, 0))
    ap.add_argument('--entrance', type=int, default=0)
    ap.add_argument('--x', type=float, default=-1.0, help='spawn x (map units); -1 = default')
    ap.add_argument('--y', type=float, default=-1.0)
    ap.add_argument('--entry', type=int, default=0, help='scene-entry script index (0 = default, -1 = none)')
    ap.add_argument('--walk', help='after the shot, hold this direction 60 frames and shot again (control check)')
    ap.add_argument('--iso', default=ISO)
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--frames', type=int, default=400, help='frames to run after the warp before the shot')
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'qa', 'warp'))
    ap.add_argument('--state-out')
    ap.add_argument('--make-base', action='store_true')
    a = ap.parse_args()
    if a.make_base:
        sys.exit(subprocess.call([sys.executable, '-X', 'utf8', os.path.join(SCRIPTS, 'emu.py'), a.iso,
                                  '--out', os.path.join(ROOT, 'work', 'qa', 'base'),
                                  '--route', os.path.join(TOOLS, 'routes', 'field.txt'), '--state-out', a.base]))
    run = psp.Run(os.environ['PPSSPP_HEADLESS'], a.iso, a.out, state=a.base)
    run.ws.s.settimeout(60)
    try:
        run.run_to(2)
        before = scene(run.ws)
        goto(run, a.scene, a.entrance, (a.x, a.y), a.entry)
        run.base = run.ws.call('cpu.status')['us']
        run.run_to(a.frames)
        now = scene(run.ws)
        shot = run.shot('scene_%d.png' % a.scene)
        print('scene %d -> %d (asked %d)  %s' % (before, now, a.scene, shot))
        if a.state_out and now == a.scene:
            run.save_state(a.state_out)
        if a.walk:
            run.press({a.walk})
            run.run_to(a.frames + 60)
            run.press(set())
            run.run_to(a.frames + 90)
            print('after walk', run.shot('scene_%d_walk.png' % a.scene))
        sys.exit(0 if now == a.scene else 1)
    finally:
        run.close()


if __name__ == '__main__':
    main()

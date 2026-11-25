"""Write tools/debug/scenes.tsv from the scene table in BOOT.BIN (code 0x14cf28, 12 bytes a scene, 713 scenes).

Entry: archive file id (0x42 = area_01.bin, +2 per area), map section, event section (the E<n> of the script ids,
-1 = none), then three fields not decoded yet. `name` is filled in by hand as scenes are identified.
"""
import csv
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE, COUNT = 0x14cf28, 713
OUT = os.path.join(ROOT, 'tools', 'debug', 'scenes.tsv')


def table(boot):
    code = boot[0x54:]
    return [struct.unpack_from('<6h', code, TABLE + 12 * i) for i in range(COUNT)]


def main():
    boot = open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'jp', 'BOOT.BIN'), 'rb').read()
    names = {}
    if os.path.exists(OUT):
        names = {r['scene']: r['name'] for r in csv.DictReader(open(OUT, encoding='utf-8'), delimiter='\t')}
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['scene', 'area', 'map_sec', 'event_sec', 'f3', 'f4', 'f5', 'name'])
        for i, (arc, msec, esec, f3, f4, f5) in enumerate(table(boot)):
            w.writerow([i, 'area_%02d' % ((arc - 0x42) // 2 + 1), msec, esec, f3, f4, f5, names.get(str(i), '')])


if __name__ == '__main__':
    main()

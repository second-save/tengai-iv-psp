"""Marker build experiment: separate marker widths for section 0 (S) and event (E) lines.

    marker_exp.py S_WIDTH E_WIDTH OUT.iso [AREA ...]    (width 0 = keep Japanese; AREA e.g. area_01, default all)
"""
import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import script  # noqa: E402


def main():
    sw, ew, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    areas = [a + '.bin' for a in sys.argv[4:]] or script.AREAS
    files = build.read_files(build.ISO, ['BOOT.BIN'] + script.AREAS)
    with tempfile.TemporaryDirectory() as d:
        script.SCRIPT = d
        for name in areas:
            with open(script.path(name), 'w', encoding='utf-8', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(['id', 'jp', 'en'])
                for id_, jp in script.rows(files['BOOT.BIN'], name, files[name]):
                    width = sw if id_[0] == 'S' else ew
                    en = ('[%s]' % id_).ljust(width, '.') + '{w}' * jp.count('{w}') if width else ''
                    w.writerow([id_, jp, en])
        build.write_iso(build.replacements(files), out)


if __name__ == '__main__':
    main()

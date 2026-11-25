"""Build the English ISO: script/*.csv into the area archives, TOCs re-pointed in BOOT.BIN, the patched BOOT.BIN
written as a plain-ELF EBOOT.BIN (PPSSPP only; release signs it), all swapped into a copy of the Japanese ISO.

  build.py [OUT]      -> build/tengai4_en.iso
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import check_rom  # noqa: E402
import iso9660  # noqa: E402
import script  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.path.join(ROOT, 'rom', 'tengai4_jp.iso')
DATA = '/PSP_GAME/USRDIR/data/'
SYSDIR = '/PSP_GAME/SYSDIR/'


def read_files(iso, names):
    with open(iso, 'rb') as f:
        ent = {os.path.basename(p): (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}
        out = {}
        for n in names:
            f.seek(ent[n][0] * 2048)
            out[n] = f.read(ent[n][1])
    return out


def replacements(files):
    """{iso path: new bytes} for every file the script changes; {} when nothing is translated."""
    boot = bytearray(files['BOOT.BIN'])
    repl = {}
    for name in (n for n in script.AREAS if n in files):
        data, ents = arc.build(script.apply(files['BOOT.BIN'], name, files[name]))
        if data != files[name]:
            repl[DATA + name] = data
            arc.put_toc(boot, name, ents)
    if boot != files['BOOT.BIN']:
        repl[SYSDIR + 'BOOT.BIN'] = repl[SYSDIR + 'EBOOT.BIN'] = bytes(boot)
    return repl


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'tengai4_en.iso')
    check_rom.check()
    repl = replacements(read_files(ISO, ['BOOT.BIN'] + script.AREAS))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    iso9660.patch(ISO, out, repl)
    print('%s: %d files replaced' % (out, len(repl)))


if __name__ == '__main__':
    main()

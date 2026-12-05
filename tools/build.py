"""Build the English ISO: script/*.csv into the area archives, TOCs re-pointed in BOOT.BIN, the patched BOOT.BIN
signed into EBOOT.BIN (sign_np, built by tools/build_sign_np.sh), all swapped into a copy of the Japanese ISO.

  build.py [--markers[=N]] [OUT]  -> build/tengai4_en.iso   (--markers: every line shows its script id, dot-padded
                                                             to N chars to test line widths)
"""
import os
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import check_rom  # noqa: E402
import iso9660  # noqa: E402
import moviesubs  # noqa: E402
import voicesubs  # noqa: E402
import relocs  # noqa: E402
import script  # noqa: E402
import tex  # noqa: E402
import vwf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GFX = os.path.join(ROOT, 'gfx', 'en')
SUBS = moviesubs.TSV  # movie subtitles (tools/moviesubs.py)
VSUBS = voicesubs.TSV  # voice-only clip subtitles (tools/voicesubs.py)
GFX_FILES = ['onmem.bin']  # archives with a BOOT.BIN TOC whose textures get redrawn
MINI_FILES = ['sumou.bin', 'takara.bin', 'robo.bin', 'money.bin', 'face.bin']  # one pack per file, no TOC
ISO = os.path.join(ROOT, 'rom', 'tengai4_jp.iso')
DATA = '/PSP_GAME/USRDIR/data/'
SYSDIR = '/PSP_GAME/SYSDIR/'


# Text-window buffer sizes (docs/re/README.md "Line/buffer limits"), the bumps the machine patch made: chars per line
# 0x40 -> 0x6c, message bytes 0x160 -> 0x200, 0x150 -> 0x1c0, window buffer 0x2520 -> 0xa200. Code offset: (old, new).
# 0x1a998 is where the machine patch meant to write (it hit 0x1a988, the andi before it, by mistake).
_LEN = (0x24080160, 0x34080200)
_TRIO = {0: (0x24060150, 0x340601c0), 8: _LEN}
BOOT_PATCHES = {0x197b8: (0x24052520, 0x3405a200), 0x19864: (0x24030040, 0x3403006c),
                0x19874: (0x24030160, 0x34030200), 0x19c24: (0x24062520, 0x3406a200),
                0x1a82c: _LEN, 0x1a918: _LEN, 0x1a998: _LEN, 0x1b39c: _LEN, 0x1b3fc: _LEN, 0x1b4f0: _LEN, 0x1b5f8: _LEN,
                **{base + k: v for base in (0x1b020, 0x1b05c, 0x1b098) for k, v in _TRIO.items()},
                # staff roll name-slot fill (staffroll.NAME_LINE): 5 full-width spaces -> 10 ASCII ones, so an
                # odd-length name leaves no half character behind
                0x186094: (0x40814081, 0x20202020), 0x186098: (0x40814081, 0x20202020),
                0x18609c: (0x00004081, 0x00002020)}
CODE = 0x54  # BOOT.BIN file offset of code offset 0
# Save screen (PSP system dialog) text: UTF-8 strings in BOOT file 0x151054..0x151330, read through pointer tables,
# so they are overwritten in place (English is shorter). Title, the area per chapter, "<name> Level", play time.
SAVE_BLOCK = (0x151000, 0x151340)
SAVE_TEXT = [('天外魔境　第四の黙示録', 'Tengai Makyou: The Apocalypse IV'),
             ('ニューオリンズ　1893', 'New Orleans 1893'), ('アラスカ', 'Alaska'), ('モンタナ', 'Montana'),
             ('カリフォルニア', 'California'), ('アリゾナ', 'Arizona'), ('テキサス', 'Texas'), ('メキシコ', 'Mexico'),
             ('ミネソタ', 'Minnesota'), ('ソルトレイク', 'Salt Lake'), ('ミシガン', 'Michigan'),
             ('フロリダ', 'Florida'), ('ルイジアナ', 'Louisiana'), ('ニューヨーク', 'New York'),
             ('メリーランド', 'Maryland'), ('ビマーナ', 'Vimana'), ('アラモ', 'Alamo'),
             ('トータルプレイ時間　', 'Play Time ')] + [
    (jp + '　' * (4 - len(jp)) + 'レベル', en + '  Level') for jp, en in
    (('雷神', 'Raijin'), ('夢見', 'Yumemi'), ('エース', 'Ace'), ('夕能', 'Yuno'), ('火門', 'Kamon'),
     ('禅剛', 'Zengo'), ('星夜', 'Seiya'), ('ボブ', 'Bob'), ('ベア', 'Bear'))] + [
    (chr(0xff10 + d), str(d)) for d in range(10)]  # full-width digits of the level and play time


def patch_save_text(boot):
    for jp, en in SAVE_TEXT:
        old, new = jp.encode('utf-8') + b'\0', en.encode('ascii')
        i = boot.find(b'\0' + old, *SAVE_BLOCK) + 1
        assert i and boot.find(b'\0' + old, i, SAVE_BLOCK[1]) < 0 and len(new) < len(old), jp
        boot[i:i + len(old)] = new.ljust(len(old), b'\0')


def patch_code(boot):
    orig = bytes(boot)
    for off, (old, new) in BOOT_PATCHES.items():
        assert struct.unpack_from('<I', boot, CODE + off)[0] == old, 'code %x: not the original instruction' % off
        struct.pack_into('<I', boot, CODE + off, new)
    patch_save_text(boot)
    vwf.apply(boot)
    # the PRX loader rewrites relocated words at load time: a patch must leave every one of them as it was
    hit = [o for o in relocs.relocs(orig) if boot[CODE + o:CODE + o + 4] != orig[CODE + o:CODE + o + 4]]
    assert not hit, 'code patch overwrites relocated words at %s' % ', '.join(hex(o) for o in hit[:8])


def read_files(iso, names):
    with open(iso, 'rb') as f:
        ent = {os.path.basename(p): (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}
        out = {}
        for n in names:
            f.seek(ent[n][0] * 2048)
            out[n] = f.read(ent[n][1])
    return out


def replacements(files):
    """{iso path: new bytes} for every file the script changes, plus BOOT.BIN/EBOOT.BIN with the code patches."""
    boot = bytearray(files['BOOT.BIN'])
    patch_code(boot)
    boot = bytearray(script.apply_boot(boot))  # after the reloc check: moving strings rewrites relocated words
    boot = bytearray(moviesubs.apply(boot, files['BOOT.BIN'], ISO, SUBS))  # last: its blob goes past the segment end
    boot = bytearray(voicesubs.apply(boot, files['BOOT.BIN'], ISO, VSUBS))  # same, after it
    repl = {}
    for name in (n for n in script.AREAS if n in files):
        secs = script.apply(files['BOOT.BIN'], name, files[name])
        data, ents = arc.build(tex.put_pngs(secs, name.split('.')[0], GFX))
        if data != files[name]:
            repl[DATA + name] = data
            arc.put_toc(boot, name, ents)
        prx = script.prx_name(name)
        if prx in files:
            data = script.apply_prx(name, files[prx])
            if data != files[prx]:
                repl[DATA + prx] = data
    # redrawn textures: gfx/en/<file>_<sec>_<entry>.png (tools/gfxmenu.py, tools/gfxprops.py)
    for name in (n for n in GFX_FILES if n in files):
        secs = arc.sections(files['BOOT.BIN'], name, files[name])
        data, ents = arc.build(tex.put_pngs(secs, name.split('.')[0], GFX))
        if data != files[name]:
            repl[DATA + name] = data
            arc.put_toc(boot, name, ents)
    for prx in (script.prx_name(n) for n in script.GAMES if script.prx_name(n) in files):
        data = script.apply_prx(prx.replace('_dbg.prx', '.bin'), files[prx])
        if data != files[prx]:
            repl[DATA + prx] = data
    for name in (n for n in MINI_FILES if n in files):
        data = tex.put_pngs([files[name]], name.split('.')[0], GFX)[0]
        if data != files[name]:
            repl[DATA + name] = data
    if boot != files['BOOT.BIN']:
        repl[SYSDIR + 'BOOT.BIN'] = repl[SYSDIR + 'EBOOT.BIN'] = bytes(boot)
    return repl


def main():
    args = sys.argv[1:]
    for a in args:
        if a.startswith('--markers'):
            script.MARKERS = int(a.partition('=')[2] or 1)
    args = [a for a in args if not a.startswith('--markers')]
    out = args[0] if args else os.path.join(ROOT, 'build', 'tengai4_en.iso')
    check_rom.check()
    repl = replacements(read_files(ISO, ['BOOT.BIN'] + script.AREAS + [script.prx_name(n) for n in script.AREAS]
                                   + GFX_FILES + MINI_FILES + [script.prx_name(n) for n in script.GAMES]))
    write_iso(repl, out)
    print('%s: %d files replaced' % (out, len(repl)))


def write_iso(repl, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    iso9660.patch(ISO, out, repl)
    if repl:
        # the game opens data files by (LBA, size) from a table in BOOT.BIN (~0x115600, 16-byte entries with name
        # pointers), not by the ISO directory: point every replaced file's entry at where the ISO now has it
        with open(ISO, 'rb') as f:
            old = {p: (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}
        with open(out, 'rb') as f:
            new = {p: (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}
        boot = bytearray(repl[SYSDIR + 'BOOT.BIN'])
        for p in repl:
            if p.startswith(DATA):
                key = struct.pack('<2I', *old[p])
                at = boot.find(key)
                assert at > 0 and boot.find(key, at + 1) < 0, p + ': file table entry not found once'
                boot[at:at + 8] = struct.pack('<2I', *new[p])
        # BOOT.BIN stays a plain ELF (as the original ships it); EBOOT.BIN is the same ELF signed for a PSP / Vita
        iso9660.patch(out, out, {SYSDIR + 'BOOT.BIN': bytes(boot), SYSDIR + 'EBOOT.BIN': sign(bytes(boot))})


SIGN_NP = os.environ.get('SIGN_NP') or os.path.join(ROOT, 'work', 'src', 'sign_np', 'sign_np')  # tools/build_sign_np.sh


def sign(elf):
    """Plain ELF -> signed ~PSP EBOOT.BIN for a real PSP / Vita. sign_np cannot make the original's UMD tag
    (0xC0CB167C); tag 2 (0xD9160BF0) is the one tengai-makyou-collection-psp ships with."""
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 'in.elf'), os.path.join(d, 'EBOOT.BIN')
        with open(src, 'wb') as f:
            f.write(elf)
        subprocess.run([SIGN_NP, '-elf', src, out, '2'], check=True, stdout=subprocess.DEVNULL)
        with open(out, 'rb') as f:
            b = f.read()
    assert b[:4] == b'~PSP' and b[0xD0:0xD4] == bytes.fromhex('f00b16d9'), 'sign_np output is not a tag-2 ~PSP file'
    return b


if __name__ == '__main__':
    main()

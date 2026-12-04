"""Roundtrip tests for the archive and text formats, read straight from the Japanese ISO (skipped without it)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import arc  # noqa: E402
import build  # noqa: E402
import evsec  # noqa: E402
import iso9660  # noqa: E402
import script  # noqa: E402
import textsec  # noqa: E402

ISO = os.path.join(ROOT, 'rom', 'tengai4_jp.iso')


@unittest.skipUnless(os.path.exists(ISO), 'no ISO in rom/')
class Formats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = open(ISO, 'rb')
        cls.ent = {os.path.basename(p): (lba, ln) for p, lba, ln, _ in iso9660.listing(cls.f)}

    @classmethod
    def tearDownClass(cls):
        cls.f.close()

    def read(self, name):
        lba, ln = self.ent[name]
        self.f.seek(lba * 2048)
        return self.f.read(ln)

    def test_archives_rebuild_identical(self):
        boot = self.read('BOOT.BIN')
        for name in arc.TOCS:
            data = self.read(name)
            out, ents = arc.build(arc.sections(boot, name, data))
            self.assertEqual(out, data, name)
            self.assertEqual(ents, arc.toc(boot, name), name)

    def test_text_sections_roundtrip(self):
        boot = self.read('BOOT.BIN')
        msgs = 0
        for i in range(1, 15):
            name = 'area_%02d.bin' % i
            secs = arc.sections(boot, name, self.read(name))
            self.assertEqual(textsec.pack(textsec.parse(secs[0])), secs[0], name)
            for s in secs:
                r = evsec.parse(s)
                if r:
                    self.assertEqual(evsec.pack(r), s, name)
                    msgs += len(r)
        self.assertEqual(msgs, 5033)

    def test_script_codec_roundtrip(self):
        boot = self.read('BOOT.BIN')
        for name in script.AREAS:
            secs = arc.sections(boot, name, self.read(name))
            raw = textsec.parse(secs[0]) + [r[0] for s in secs for r in (evsec.parse(s) or [])]
            for b in raw:
                self.assertEqual(script.encode(script.decode(b)), b, name)

    def test_identity_build(self):
        """Every line 'translated' to its own Japanese: no archive changes, BOOT.BIN only by the code patches."""
        files = build.read_files(ISO, ['BOOT.BIN'] + script.AREAS + [script.prx_name(n) for n in script.AREAS])
        orig = script.load
        try:
            script.load = lambda name: {i: (jp, jp) for i, jp in (
                script.boot_rows(files['BOOT.BIN']) if name == script.BOOT else
                script.rows(files['BOOT.BIN'], name, files[name]) + script.prx_rows(files[script.prx_name(name)]))}
            build.GFX, gfx = '/nonexistent', build.GFX  # text only: redrawn textures change the archives too
            build.SUBS, subs = '/nonexistent', build.SUBS  # and movie/voice subtitles append code to BOOT.BIN
            build.VSUBS, vsubs = '/nonexistent', build.VSUBS
            repl = build.replacements(files)
        finally:
            script.load, build.GFX, build.SUBS, build.VSUBS = orig, gfx, subs, vsubs
        self.assertEqual(set(repl), {build.SYSDIR + 'BOOT.BIN', build.SYSDIR + 'EBOOT.BIN'})
        diff = [i for i, (a, b) in enumerate(zip(files['BOOT.BIN'], repl[build.SYSDIR + 'BOOT.BIN'])) if a != b]
        vwf_ranges = build.vwf.ranges()
        self.assertTrue(all((i - build.CODE) // 4 * 4 in build.BOOT_PATCHES or build.SAVE_BLOCK[0] <= i < build.SAVE_BLOCK[1]
                            or any(a <= i - build.CODE < b for a, b in vwf_ranges) for i in diff))

    def test_movie_subs(self):
        """A subtitle line lands past the segment end: the hooks bal into the stub, the table row carries the
        movie's sector key and timing, the bitmap has ink of both colours (seen in VRAM: work/qa/subs4/vid.png)."""
        import struct
        import tempfile
        import moviesubs
        import prxtext
        orig = build.read_files(ISO, ['BOOT.BIN'])['BOOT.BIN']
        boot = bytearray(orig)
        build.patch_code(boot)
        with tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False) as t:
            t.write('g0001\t1\t2\tRed Bear!\n')
        try:
            new = moviesubs.apply(bytes(boot), orig, ISO, t.name)
        finally:
            os.unlink(t.name)
        off, _, memsz = prxtext._ph(new, True)
        old_mem = prxtext._ph(bytes(boot), True)[2]
        base = (old_mem + 15) & ~15
        self.assertGreater(memsz, base)
        for at, target in ((0x55808, moviesubs.CAVE[0]), (0x57498, 0x49810)):
            w = struct.unpack_from('<I', new, build.CODE + at)[0]
            self.assertEqual(w >> 16, 0x0411, hex(at))  # bal
            self.assertEqual(at + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4, target)
        blob = new[off + base:]
        row = blob.index(b'84e0\0\0\0\0')
        name, a, b, w, h, bmp = struct.unpack_from('<8s4HI', blob, row)
        self.assertEqual((a, b, h), (30, 60, 18))
        px = blob[bmp - base:bmp - base + (w + 3) // 4 * h]
        self.assertEqual({p >> s & 3 for p in px for s in (0, 2, 4, 6)}, {0, 1, 2})

    def test_voice_subs(self):
        """The shipped voice lines fit (apply asserts widths and rows), the swap hook bals into the cave, and
        Diamond Dust's clip has a table row (seen on screen: work/qa/vs3/f014115.png)."""
        import struct
        import voicesubs
        orig = build.read_files(ISO, ['BOOT.BIN'])['BOOT.BIN']
        boot = bytearray(orig)
        build.patch_code(boot)
        new = voicesubs.apply(bytes(boot), orig, ISO)
        w = struct.unpack_from('<I', new, build.CODE + voicesubs.HOOK)[0]
        self.assertEqual(w >> 16, 0x0411)  # bal
        self.assertEqual(voicesubs.HOOK + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4, voicesubs.CAVE[0])
        self.assertIn(struct.pack('<2H', 2989, 1), new[len(boot):])

    def test_vwf_font(self):
        boot = bytearray(build.read_files(ISO, ['BOOT.BIN'])['BOOT.BIN'])
        f = build.vwf.font(boot)
        w = {c: f[build.vwf.WIDTHS + ord(c) - 0x20] for c in ' ilmMW.A'}
        self.assertEqual(w[' '], build.vwf.SPACE)
        self.assertTrue(w['i'] < w['A'] <= w['m'] and w['l'] <= 3 and w['.'] <= 4, w)
        self.assertEqual(build.vwf.width(b'ii\x81\x40', f), 2 * w['i'] + 16)   # + a full-width space
        self.assertEqual(build.vwf.width(b'i\x1b\x0fi\xff', f), 2 * w['i'] + build.vwf.NAME_PX)

    def test_event_lines_fit(self):
        """Every translated line fits its box: <= 352 px, <= 3 lines, choice lists on one line (vwf.py lists them)."""
        files = build.read_files(ISO, ['BOOT.BIN'] + [script.prx_name(n) for n in script.AREAS])
        self.assertEqual(build.vwf.lint(files.pop('BOOT.BIN'), files), [])

    def test_shipped_english(self):
        """Every translated line passes batches.py check (codes, glossary, box) and wrapping it again changes nothing."""
        import batches
        self.assertEqual(batches.main(['check']), 0)
        idx = batches.index()
        self.assertEqual([k for k, e in idx.items() if e['en'] and batches.wrap(e, e['en']) != e['en']], [])

    def test_lint_choices(self):
        """A choice list that fits one line in Japanese must fit it in English; lists already too long (vertical
        menus) are only checked per option."""
        name = 'area_05_dbg.prx'
        files = build.read_files(ISO, ['BOOT.BIN', name])
        boot, prx = files['BOOT.BIN'], files[name]
        strs = dict(script.prx_rows(prx))
        fake = {i: (jp, '') for i, jp in strs.items()}
        fake['M70088'] = (strs['M70088'], 'Buy goods from the shop ABC')    # 買う / 売り上げ / やめる: 1 line
        fake['M70090'] = (strs['M70090'], 'Hear about the sales figures XYZ')
        fake['M70178'] = (strs['M70178'], 'Long ' * 20)                     # in a vertical list: one option
        fake['M70190'] = (strs['M70190'], 'Long ' * 5)                      # same list, fits
        orig = script.load
        try:
            script.load = lambda n: fake if n == 'area_05.bin' else {}
            bad = sorted((i, msg.split()[0]) for _, i, msg in build.vwf.lint(boot, {name: prx}))
        finally:
            script.load = orig
        self.assertEqual([b[0] for b in bad], ['M70088', 'M70178'])
        self.assertEqual(bad[0][1], 'choice')

    def test_prx_strings_move(self):
        """A longer string moves (here past the old segment end: the pool has no room); each reference (lui/lo pair
        or pointer word) of every string still reaches its text."""
        import prxtext
        name = 'area_05_dbg.prx'
        prx = build.read_files(ISO, [name])[name]
        old = dict(prxtext.strings(prx))
        va = next(v for v, b in old.items() if b == 'はい'.encode('cp932'))
        new = prxtext.apply(prx, {va: b'Yes, of course I will'})
        refs_old, refs_new = prxtext.refs(prx), prxtext.refs(new)
        base = prxtext._ph(new)[0]
        for v, b in old.items():  # every reference site of every string reaches the right text
            want = b'Yes, of course I will' if v == va else b
            for _, at, _ in refs_old[v]:
                to = [t for t, lst in refs_new.items() if at in {a for _, a, _ in lst}]
                self.assertEqual(len(to), 1)
                self.assertEqual(new[base + to[0]:new.index(b'\0', base + to[0])], want, hex(at))

    def test_boot_strings_move(self):
        """Every BOOT.BIN string replaced by a longer marker: each reference (pointer word or lui/lo pair) reaches
        its own marker; the skipped LO16s (two callbacks) keep their instruction."""
        import prxtext
        boot = build.read_files(ISO, ['BOOT.BIN'])['BOOT.BIN']
        o = script.BOOT_OPTS
        old = dict(prxtext.strings(boot, **o))
        mark = {v: b'<%x:%s>' % (v, b'x' * (len(b) // 2)) for v, b in old.items()}
        new = prxtext.apply(boot, mark, **o)
        refs_old = prxtext._refs(boot, o['unresolved_ok'], o['false_lo'])
        refs_new = prxtext._refs(new, o['unresolved_ok'], o['false_lo'])
        site = {a: t for t, lst in refs_new.items() for _, a, _ in lst}
        base = prxtext._ph(new)[0]
        for v in old:
            for _, at, _ in refs_old[v]:
                t = site[at]
                self.assertEqual(new[base + t:new.index(b'\0', base + t)], mark[v], hex(at))
        for va in o['false_lo'] + (0x5c724, 0x60c28):
            self.assertEqual(prxtext.word(new, va), prxtext.word(boot, va), hex(va))

    def test_lz_roundtrip(self):
        import lz
        import tex
        files = build.read_files(ISO, ['BOOT.BIN', 'onmem.bin'])
        sec = arc.sections(files['BOOT.BIN'], 'onmem.bin', files['onmem.bin'])[3]
        for (a, s, r), plain in zip(tex.entries(sec), tex.unpack(sec)):
            self.assertEqual(len(plain), r)
            self.assertEqual(lz.decompress(lz.compress(plain), r), plain)
        self.assertEqual(tex.repack(sec, {}), sec)

    def test_lint_pages(self):
        """S lines page at {w} (3 lines a page); in E lines {w} is a timing mark."""
        boot = build.read_files(ISO, ['BOOT.BIN'])['BOOT.BIN']
        fake = {'S1': ('', 'a\\nb\\nc\\n{w}d\\ne\\nf\\n'), 'S2': ('', 'a\\nb\\nc\\nd\\n'),
                'E3': ('', 'a\\nb{w}\\nc\\n'), 'E4': ('', 'a\\nb\\nc\\n{w}d\\n'), 'S5': ('', 'W' * 80)}
        orig = script.load
        try:
            script.load = lambda name: fake if name == 'area_01.bin' else {}
            bad = sorted(i for _, i, _ in build.vwf.lint(boot))
        finally:
            script.load = orig
        self.assertEqual(bad, ['E4', 'S2', 'S5'])

    def test_redrawn_textures_land(self):
        """gfx/en PNGs of an area archive and of a minigame pack come back out of the built files as drawn."""
        import png
        import tex
        files = build.read_files(ISO, ['BOOT.BIN', 'area_03.bin', 'sumou.bin'])
        repl = build.replacements(files)
        boot = repl[build.SYSDIR + 'EBOOT.BIN']
        for name, old, new, sec, ent in (('area_03_151_00', files['area_03.bin'], repl[build.DATA + 'area_03.bin'],
                                          151, 0),
                                         ('sumou_00_10', files['sumou.bin'], repl[build.DATA + 'sumou.bin'], 0, 10)):
            if sec:
                old = arc.sections(files['BOOT.BIN'], 'area_03.bin', old)[sec]
                new = arc.sections(boot, 'area_03.bin', new)[sec]
            w, h, px = png.read(os.path.join(build.GFX, name + '.png'))
            raw = tex.unpack(old)[ent]
            self.assertNotEqual(tex.unpack(new)[ent], raw, name)
            self.assertEqual(tex.unpack(new)[ent], tex.from_image(raw, 0, (w, h), px), name)
        self.assertEqual(len(repl[build.DATA + 'sumou.bin']), len(files['sumou.bin']))

    def test_grown_line_moves_sections(self):
        files = build.read_files(ISO, ['BOOT.BIN', 'area_01.bin'])
        rows = dict(script.rows(files['BOOT.BIN'], 'area_01.bin', files['area_01.bin']))
        orig = script.load
        try:
            script.load = lambda name: {'S1': (rows['S1'], 'x' * 3000 + '\\n')}
            build.GFX, gfx = '/nonexistent', build.GFX  # text only
            repl = build.replacements(files)
        finally:
            script.load, build.GFX = orig, gfx
        boot = repl[build.SYSDIR + 'EBOOT.BIN']
        data = repl[build.DATA + 'area_01.bin']
        secs = arc.sections(boot, 'area_01.bin', data)
        self.assertEqual(textsec.parse(secs[0])[1], b'x' * 3000 + b'\n')
        self.assertEqual(secs[1:], arc.sections(files['BOOT.BIN'], 'area_01.bin', files['area_01.bin'])[1:])


if __name__ == '__main__':
    unittest.main()

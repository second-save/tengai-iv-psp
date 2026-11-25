"""Roundtrip tests for the archive and text formats, read straight from the Japanese ISO (skipped without it)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import arc  # noqa: E402
import evsec  # noqa: E402
import iso9660  # noqa: E402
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


if __name__ == '__main__':
    unittest.main()

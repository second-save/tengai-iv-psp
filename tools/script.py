"""Story script: area_XX.bin text <-> script/area_XX.csv (columns id, jp, en; UTF-8).

ids: `S<n>` = section 0 string n (tools/textsec.py); `E<sec>.<n>` = event section <sec>, message n (tools/evsec.py).
Text codes: `\\n` line break, `{w}` a 0xFF timing mark, `{xHH}` any other byte that is not Shift-JIS text.
An empty `en` cell means "keep the Japanese".
    decode(bytes) -> str        encode(str) -> bytes        (roundtrip exact)
    rows(boot, name, data) -> [(id, jp)]     load(name) -> {id: (jp, en)}     apply(boot, name, data) -> secs
CLI: script.py extract   writes script/area_XX.csv from the Japanese ISO (keeps any `en` already there).
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arc  # noqa: E402
import evsec  # noqa: E402
import textsec  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'script')
AREAS = ['area_%02d.bin' % i for i in range(1, 15)]
MARKERS = 0  # build.py --markers[=N]: every line becomes "[id]" padded with dots to N chars, plus its {w} marks


def _lead(c):
    return 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc


def decode(b):
    out = []
    i = 0
    while i < len(b):
        c = b[i]
        if _lead(c) and i + 1 < len(b):
            try:
                out.append(b[i:i + 2].decode('cp932'))
                i += 2
                continue
            except UnicodeDecodeError:
                pass
        if c == 0xff:
            out.append('{w}')
        elif c == 0x0a:
            out.append('\\n')
        elif 0x20 <= c < 0x7f and c not in b'{\\' or 0xa1 <= c <= 0xdf:
            out.append(b[i:i + 1].decode('cp932'))
        else:
            out.append('{x%02X}' % c)
        i += 1
    return ''.join(out)


_CODE = re.compile(r'\{w\}|\{x([0-9A-F]{2})\}|\\n')


def encode(s):
    out = bytearray()
    pos = 0
    for m in _CODE.finditer(s):
        out += s[pos:m.start()].encode('cp932')
        t = m.group(0)
        out += b'\xff' if t == '{w}' else b'\n' if t == '\\n' else bytes([int(m.group(1), 16)])
        pos = m.end()
    out += s[pos:].encode('cp932')
    return bytes(out)


def rows(boot, name, data):
    secs = arc.sections(boot, name, data)
    out = [('S%d' % n, decode(s)) for n, s in enumerate(textsec.parse(secs[0]))]
    for k, sec in enumerate(secs):
        for n, rec in enumerate(evsec.parse(sec) or []):
            out.append(('E%d.%d' % (k, n), decode(rec[0])))
    return out


def path(name):
    return os.path.join(SCRIPT, name.replace('.bin', '.csv'))


def load(name):
    p = path(name)
    if not os.path.exists(p):
        return {}
    with open(p, encoding='utf-8', newline='') as f:
        return {r['id']: (r['jp'], r['en']) for r in csv.DictReader(f)}


def apply(boot, name, data):
    """Sections of `name` with every translated line from script/ put in; checks each against the original."""
    tr = load(name)
    secs = arc.sections(boot, name, data)

    def put(id_, orig):
        jp, en = tr.get(id_, ('', ''))
        if MARKERS:
            jp, en = decode(orig), ('[%s]' % id_).ljust(MARKERS, '.') + '{w}' * orig.count(b'\xff')
        if not en:
            return orig
        assert encode(jp) == orig, '%s %s: jp column differs from the ISO' % (name, id_)
        new = encode(en)
        assert new.count(b'\xff') == orig.count(b'\xff'), '%s %s: {w} count must stay %d' % (
            name, id_, orig.count(b'\xff'))
        return new

    secs[0] = textsec.pack([put('S%d' % n, s) for n, s in enumerate(textsec.parse(secs[0]))])
    for k, sec in enumerate(secs):
        recs = evsec.parse(sec)
        if recs:
            secs[k] = evsec.pack([(put('E%d.%d' % (k, n), t), a, b, mid) for n, (t, a, b, mid) in enumerate(recs)])
    return secs


def extract(iso):
    import iso9660
    with open(iso, 'rb') as f:
        ent = {os.path.basename(p): (lba, ln) for p, lba, ln, _ in iso9660.listing(f)}

        def read(n):
            f.seek(ent[n][0] * 2048)
            return f.read(ent[n][1])
        boot = read('BOOT.BIN')
        os.makedirs(SCRIPT, exist_ok=True)
        for name in AREAS:
            old = load(name)
            with open(path(name), 'w', encoding='utf-8', newline='') as out:
                w = csv.writer(out, lineterminator='\n')
                w.writerow(['id', 'jp', 'en'])
                for id_, jp in rows(boot, name, read(name)):
                    w.writerow([id_, jp, old.get(id_, ('', ''))[1]])


if __name__ == '__main__':
    if sys.argv[1:] != ['extract']:
        sys.exit(__doc__)
    extract(os.path.join(ROOT, 'rom', 'tengai4_jp.iso'))

"""Story script: area_XX.bin text <-> script/area_XX.csv (columns id, jp, en; UTF-8).

ids: `S<n>` = section 0 string n (tools/textsec.py); `E<sec>.<n>` = event section <sec>, message n (tools/evsec.py);
`M<vaddr>` = a string in the area's code module area_XX_dbg.prx (tools/prxtext.py; keep its {x03}, %d/%s, {x0D}).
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
import prxtext  # noqa: E402
import textsec  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'script')
AREAS = ['area_%02d.bin' % i for i in range(1, 15)]
# Minigame modules with text (script/<game>.csv, M ids; module = prx_name). Their strings are pointer-table entries
# drawn through a widget whose text buffer is 0x40 bytes (money 0xfba8): English must fit the Japanese byte length.
# Except money's news: a ticker that copies a 22-byte window of the string at a time (money 0xd710), any length.
GAMES = ['money.bin', 'bj.bin', 'roulette.bin', 'poker.bin']
TICKER = ('money.bin', 0x144e8, 0x14974)  # first and last news string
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


def prx_name(name):
    """area_01.bin -> area_01_dbg.prx, the area's code module (its menus, choices and shop text: `M<vaddr>` ids)."""
    return name.replace('.bin', '_dbg.prx')


def prx_rows(prx):
    return [('M%x' % va, decode(b)) for va, b in prxtext.strings(prx)]


# BOOT.BIN text (items, skills, spells, menus, battle messages: `B<vaddr>` ids in script/boot.csv). Six LO16s keep
# their base register across jumps (no lui found): all point into .bss. KEEP: relocation targets that decode as
# text but are data (garbage near the archive TOCs, a font character table, two hex-digit tables code indexes into).
BOOT = 'boot.bin'
# FALSE_LO: LO16s reached at run time with `lui v0, 1` (two callbacks, code 0xaabc / 0xaaec) whose nearest lui in the
# code is another one: not text references (code 0x5c724 / 0x60c28); the loader's own HI16->LO16 pairing confirms
# every other text reference. KEEP also holds the line-break character tables (0x149090..).
BOOT_UNRESOLVED = (0x5ad3c, 0x6d1fc, 0x6dcd8, 0x6dd20, 0x6dd64, 0x6e2b0)
BOOT_KEEP = (0x105af0, 0x123da8, 0x149090, 0x149098, 0x1490a8, 0x1490b4, 0x14ac58, 0x14ac80)
BOOT_FALSE_LO = (0x5c73c, 0x5c744, 0x60c40, 0x60c48)
# BOOT_SHORT: one-character strings (prxtext.strings `short`): weekdays, loot names 牙 種 羽 歯 胆 骨 and their sell-list
# entries (full-width spaces + name + √), the 塔 / 祭 / 雪 items, the element names after なし (weakness display).
BOOT_SHORT = (tuple(range(0x11e10c, 0x11e128, 4)) + (0x121f04, 0x121f14, 0x121f28, 0x121f2c, 0x121f38, 0x121f54)
              + (0x1235a0, 0x1235c4, 0x1235e4) + (0x15a4fc, 0x15a51c, 0x15a54c, 0x15a55c, 0x15a57c, 0x15a5ac)
              + tuple(range(0x15a6d8, 0x15a6f8, 4)))
BOOT_OPTS = dict(unresolved_ok=BOOT_UNRESOLVED, keep=BOOT_KEEP, false_lo=BOOT_FALSE_LO, short=BOOT_SHORT)


def boot_rows(boot):
    return [('B%x' % va, decode(b)) for va, b in prxtext.strings(boot, **BOOT_OPTS)]


def apply_boot(boot):
    """BOOT.BIN with every translated `B` line from script/boot.csv put in."""
    return apply_prx(BOOT, boot, 'B', BOOT_OPTS)


def apply_prx(name, prx, prefix='M', opts={}):
    """The module with every translated `M` line put in (prxtext.apply moves strings and re-points references)."""
    tr = load(name)
    new = {}
    for va, orig in prxtext.strings(prx, **opts):
        id_ = '%s%x' % (prefix, va)
        jp, en = tr.get(id_, ('', ''))
        if MARKERS:
            jp = decode(orig)  # marker: "[id]" plus the original's codes and printf fields, in order
            codes = re.findall(r'\{w\}|\{x[0-9A-F]{2}\}|%[-0-9]*[a-zA-Z]', jp)
            lead = codes.pop(0) if jp.startswith('{x03}') else ''
            en = lead + '[%s]' % id_ + ''.join(codes)
        if not en:
            continue
        assert encode(jp) == orig, '%s %s: jp column differs from the ISO' % (name, id_)
        b = encode(en)
        for code in (b'\xff', b'%', b'\x03', b'\x0d'):
            assert b.count(code) == orig.count(code), '%s %s: keep the %r codes (%d)' % (
                name, id_, code, orig.count(code))
        if name in GAMES and not (name == TICKER[0] and TICKER[1] <= va <= TICKER[2]):
            assert len(b) <= len(orig), '%s %s: %d bytes, the Japanese has %d (widget buffer)' % (
                name, id_, len(b), len(orig))
        new[va] = b
    return prxtext.apply(prx, new, **opts)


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
        for name in AREAS + GAMES:
            old = load(name)
            with open(path(name), 'w', encoding='utf-8', newline='') as out:
                w = csv.writer(out, lineterminator='\n')
                w.writerow(['id', 'jp', 'en'])
                for id_, jp in (rows(boot, name, read(name)) if name in AREAS else []) + prx_rows(read(prx_name(name))):
                    w.writerow([id_, jp, old.get(id_, ('', ''))[1]])
        old = load(BOOT)
        with open(path(BOOT), 'w', encoding='utf-8', newline='') as out:
            w = csv.writer(out, lineterminator='\n')
            w.writerow(['id', 'jp', 'en'])
            for id_, jp in boot_rows(boot):
                w.writerow([id_, jp, old.get(id_, ('', ''))[1]])


if __name__ == '__main__':
    if sys.argv[1:] != ['extract']:
        sys.exit(__doc__)
    extract(os.path.join(ROOT, 'rom', 'tengai4_jp.iso'))

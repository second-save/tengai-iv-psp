"""BOOT.BIN text (script/boot.csv): list, merge and check translations.

    boottl.py todo [FROM [TO]]        untranslated rows (id range in hex, e.g. 11e000 120000)
    boottl.py merge FILE.tsv..         fill `en` from TSV lines "B<hex><TAB>English" (overwrites)
    boottl.py check                    codes kept, encodable, every line no wider than the Japanese one
    boottl.py uses JP                  English of story lines (script/area_*.csv) whose Japanese contains JP
Width rule (budget()): boxes are sized for the longest Japanese entry of their kind: labels (<= 48 px of Japanese)
keep their width, names may take 112 px, descriptions 256 px, messages (%-fields, {x03}) the 352 px window line.
WIDE overrides per id once a box is measured in-game. Spell abbreviations (record +0xc) only feed an existence
check (code 0x71568), so they are probably never drawn.
"""
import csv
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'script', 'boot.csv')
CODES = re.compile(r'\{w\}|\{x[0-9A-F]{2}\}|%[-0-9]*[a-zA-Z]|\\n')
# id -> px allowed: みんな / 雷神たち are names put into messages; 防御力 sits in the stat box, the number far right
WIDE = {'B120bcc': 112, 'B122170': 112, 'B123dc0': 112, 'B126590': 56}


def load():
    with open(PATH, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def save(rows):
    with open(PATH, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['id', 'jp', 'en'])
        w.writerows([r['id'], r['jp'], r['en']] for r in rows)


_font = None


def px(text):
    global _font
    import build
    if _font is None:
        _font = build.vwf.font(bytearray(build.read_files(build.ISO, ['BOOT.BIN'])['BOOT.BIN']))
    return build.vwf.width(script.encode(text), _font)


_roles = None
# Each table's boxes are sized for its widest Japanese entry: the budget of a name/desc is the widest Japanese
# string of that role in its table (equipment names: 96 px = the equipment screen's name column, x 227..325,
# work/qa/entab0_zoom.png). TABLES: (first, last) vaddr of each record array's strings.
TABLES = [(0x11e5fc, 0x11fd8c), (0x120d30, 0x1217e4), (0x121efc, 0x121fa0), (0x122200, 0x1227e8),
          (0x122ae4, 0x1235e8), (0x126600, 0x126d68)]
_table_max = None


def table_budget(id_, role):
    global _table_max
    if _table_max is None:
        _table_max = {}
        for r in load():
            va, ro = int(r['id'][1:], 16), roles().get(r['id'])
            for t, (lo, hi) in enumerate(TABLES):
                if ro and lo <= va <= hi:
                    _table_max[t, ro] = max(_table_max.get((t, ro), 0), px(r['jp']))
    va = int(id_[1:], 16)
    for t, (lo, hi) in enumerate(TABLES):
        if lo <= va <= hi:
            return _table_max[t, role]
    return {'abbr': 48, 'name': 96, 'desc': 256}[role]


def roles():
    """{id: 'abbr' | 'name' | 'desc'} from the pointer records: items and arts are (name, desc) word pairs, spells
    (abbr, name, desc) triples; a string whose pointer has no string pointer beside it gets no role."""
    global _roles
    if _roles is None:
        import build
        import prxtext
        boot = build.read_files(build.ISO, ['BOOT.BIN'])['BOOT.BIN']
        o = script.BOOT_OPTS
        strs = {va for va, _ in prxtext.strings(boot, **o)}
        refs = prxtext._refs(boot, o['unresolved_ok'], o['false_lo'])
        _roles = {}
        for va in strs:
            for kind, at, _ in refs[va]:
                if kind != 'w32':
                    continue
                p, n, nn = (prxtext.word(boot, at + d) in strs for d in (-4, 4, 8))
                role = 'abbr' if n and nn and not p else 'name' if n else 'desc' if p else None
                if role:
                    _roles['B%x' % va] = role
    return _roles


def budget(id_, jp, line):
    """px an English line may take: boxes are sized for the longest Japanese entry of their kind (names get a name
    column, descriptions a help line), messages the window line; other short labels keep their own width."""
    n = px(line)
    if re.search(r'%|\{x03\}|\{x0D\}', jp):
        return max(n, 352)
    if 0x17d5f8 <= int(id_[1:], 16) <= 0x17eb1c:  # enemy action table: names go into "%s's action: %s"
        return max(n, 256)
    if 0x15a71c <= int(id_[1:], 16) <= 0x15b8f0:  # enemy roster (name, signature move): up to 8 Japanese chars
        return max(n, 128)
    if 0x182f20 <= int(id_[1:], 16) <= 0x18534c:  # staff roll: one line per 512 px strip, laid out by staffroll.py
        return 472
    role = roles().get(id_)
    if role:
        return max(n, table_budget(id_, role))
    return n if n <= 48 else max(n, 112) if n <= 128 else max(n, 256)


def problems(r):
    jp, en = r['jp'], r['en']
    out = []
    fields = re.compile(r'%[-0-9]*[a-zA-Z]')  # printf fields map to arguments: same ones, same order
    if fields.findall(jp) != fields.findall(en) or jp.count('%') != en.count('%'):
        out.append('printf fields %s -> %s' % (fields.findall(jp), fields.findall(en)))
    if sorted(CODES.findall(jp)) != sorted(CODES.findall(en)):  # line breaks and codes: same ones, may move
        out.append('codes %s -> %s' % (CODES.findall(jp), CODES.findall(en)))
    staff = 0x182f20 <= int(r['id'][1:], 16) <= 0x18534c  # staff roll: full-width space padding (staffroll.pad)
    keep = '％√　' if staff else '％√'
    bad = sorted({c for c in en if not (' ' <= c <= '~' or c in keep)})  # full-width glyphs kept from the JP
    if bad:
        out.append('unencodable %s' % bad)
        return out
    jl, el = re.split(r'\\n|\{x0D\}', jp), re.split(r'\\n|\{x0D\}', en)  # {x0D}: a message line break
    for i, line in enumerate(el):
        lim = WIDE.get(r['id']) or budget(r['id'], jp, jl[i] if i < len(jl) else '')
        if px(line) > lim:
            out.append('line %d: %d px > %d: %r' % (i + 1, px(line), lim, line))
    return out


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    rows = load()
    if cmd == 'todo':
        lo = int(args[0], 16) if args else 0
        hi = int(args[1], 16) if len(args) > 1 else 1 << 32
        for r in rows:
            if not r['en'] and lo <= int(r['id'][1:], 16) < hi:
                print('%s\t%s' % (r['id'], r['jp']))
    elif cmd == 'merge':
        new = {}
        for p in args:
            for ln in open(p, encoding='utf-8'):
                ln = ln.rstrip('\n')
                if ln and not ln.startswith('#'):
                    i, _, en = ln.partition('\t')
                    new[i] = en
        ids = {r['id'] for r in rows}
        unknown = sorted(set(new) - ids)
        assert not unknown, 'unknown ids %s' % unknown[:10]
        for r in rows:
            if r['id'] in new:
                r['en'] = new[r['id']]
        save(rows)
        print('merged', len(new))
    elif cmd == 'check':
        n = 0
        for r in rows:
            if r['en']:
                for p in problems(r):
                    print('%s: %s  [%s]' % (r['id'], p, r['jp']))
                    n += 1
        done = sum(1 for r in rows if r['en'])
        print('%d of %d translated, %d problems' % (done, len(rows), n))
        sys.exit(1 if n else 0)
    elif cmd == 'uses':
        for p in sorted(glob.glob(os.path.join(ROOT, 'script', 'area_*.csv'))):
            for r in csv.DictReader(open(p, encoding='utf-8')):
                if args[0] in r['jp'] and r['en']:
                    print('%s %s: %s' % (os.path.basename(p)[5:7], r['id'], r['en'][:150]))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()

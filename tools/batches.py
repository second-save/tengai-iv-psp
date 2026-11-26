"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python3 -X utf8 tools/batches.py split [--size 3500] [--only REGEX]  work/tl/bNNN.tsv + build/terms_bNNN.txt
    python3 -X utf8 tools/batches.py check [bNNN ...]   a batch's .out.tsv; with no batch, all shipped English
    python3 -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, wrap, then write the English into script/
    python3 -X utf8 tools/batches.py wrap "English"     the lines merge would make (pixel widths, VWF font)
    python3 -X utf8 tools/batches.py reuse bNNN ...      out.tsv from earlier batches' same-JP lines; prints the rest
                                                          (their English goes in bNNN.add.tsv)

Adapted from the skill's assets/batches.py. Script: script/area_XX.csv (id, jp, en). Batch TSV: id, speaker, form,
limit, JP; `--only` keeps ids matching REGEX as "area_01:E7\\." etc. Output: work/tl/bNNN.out.tsv, id<TAB>English.
Translators write unwrapped English (a `\\n` forces a break); merge wraps it to the 352 px line (S/M lines: a `{w}`
starts a new page), adds the JP's final `\\n`, and gives an S line that repeats an event line (same JP without
{w}) the same English without {w}. Every {w}, {xHH} and %d/%s of the JP must be in the English, as many times.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
sys.path.insert(0, str(ROOT / "tools"))

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\{w\}|\{x[0-9A-F]{2}\}|%[-0-9]*[a-zA-Z]|\\n")  # must survive translation
FREE = {"\\n", "{x98}"}  # merge wraps the lines itself; x98 = one invalid stray byte in area_06 E306.7
VARIABLE = r"%[-0-9]*[ds]"  # a number or name the game prints in
HONORIFICS = {}  # D2: honorifics dropped
LINES = 3
STUB_PX = 64  # a last line narrower than this takes the previous line's last word
_font = None


def font():
    global _font
    if _font is None:
        import build
        _font = build.vwf.font(bytearray(build.read_files(build.ISO, ["BOOT.BIN"])["BOOT.BIN"]))
    return _font


def px(text):
    import build
    import script
    return build.vwf.width(script.encode(text), font())


def docs():
    """(path, rows, entries): rows as read; entries are E, then S, then M rows (story order within an area)."""
    for path in sorted(SCRIPT.glob("area_*.csv")):
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["file"] = path.stem
        yield path, rows, sorted(rows, key=lambda r: "ESM".index(r["id"][0]))


def save(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "jp", "en"])
        w.writerows([r["id"], r["jp"], r["en"]] for r in rows)


def twins(rows):
    """{S id: E id} for section-0 lines that repeat an event line (same JP without its {w} marks)."""
    ev = {}
    for r in rows:
        if r["id"][0] == "E":
            ev.setdefault(r["jp"].replace("{w}", ""), r["id"])
    return {r["id"]: ev[r["jp"]] for r in rows if r["id"][0] == "S" and r["jp"] in ev}


def needs_english(entry):
    return bool(entry.get("jp")) and not entry.get("en") and not entry.get("twin")


def group_of(entry):
    return entry["id"]


def limit_label(entry):
    return ""


def form(entry):
    return {"E": "dlg", "S": "talk", "M": "menu"}[entry["id"][0]]


def wrap(entry, en):
    """English as the game gets it: lines broken at LINE_PX, the JP's final \\n kept. S/M: {w} = new page."""
    import build
    lim = build.vwf.LINE_PX
    paged = entry["id"][0] in "SM"
    if entry["id"][0] == "M" and "{w}" not in en and all(px(s) <= lim for s in en.split("\\n")):
        # module text is often a menu or table: its spacing is layout, so keep lines that already fit
        return en + "\\n" if entry["jp"].endswith("\\n") and not en.endswith("\\n") else en
    body = re.sub(r"(\\n)+$", "", en.strip())
    out = []
    for page in body.split("{w}") if paged else [body]:
        lines = []
        for forced in re.sub(r"^(\\n|\s)+|(\\n|\s)+$", "", page).split("\\n"):
            first = len(lines)
            cur = ""
            for word in forced.split():
                cand = word if not cur else cur + " " + word
                if cur and px(cand) > lim:
                    lines.append(cur)
                    cur = word
                else:
                    cur = cand
            lines.append(cur)
            if len(lines) - first > 1 and px(lines[-1]) < STUB_PX and " " in lines[-2]:  # no lone last word
                head, word = lines[-2].rsplit(" ", 1)
                if px(word + " " + lines[-1]) <= lim:
                    lines[-2:] = [head, word + " " + lines[-1]]
        out.append("\\n".join(lines))
    text = ("\\n{w}" if paged else "{w}").join(out)
    if entry["jp"].endswith("\\n") and not text.endswith("\\n"):
        text += "\\n"
    return text


def width_problems(entry, en):
    import build
    text = wrap(entry, en)
    out = []
    pages = text.split("{w}") if entry["id"][0] in "SM" else [text]
    for page in pages:
        page = re.sub(r"^(\\n)+|(\\n)+$", "", page.replace("{w}", ""))
        lines = page.split("\\n") if page else []
        if len(lines) > LINES:
            out.append(f"{len(lines)} lines in a box (max {LINES}): {text}")
    for ln in text.replace("{w}", "").split("\\n"):
        if px(ln) > build.vwf.LINE_PX:
            out.append(f"a word wider than the line: {ln}")
    return out


PUZZLE = set("←↑→↓。") | {chr(c) for c in range(0xFF10, 0xFF1A)} | {chr(c) for c in range(0xFF21, 0xFF3B)}


def encodable(char):
    # ASCII, plus the full-width letters/digits/arrows of the area 10 grid puzzle (16 px cells keep the columns)
    return " " <= char <= "~" or char in PUZZLE
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも."""
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid forms, required)] from glossary.md's | JP | EN | max | notes | Avoid | tables.
    Names (## Characters) are not required in the English: Japanese says the name where English says "you"."""
    rows, section = [], ""
    if not GLOSSARY.exists():
        return rows
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        section = line if line.startswith("## ") else section
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            avoid = [x.strip() for x in cells[4].split("/") if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid,
                         section != "## Characters"))
    return rows


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"]
    out = []
    plain = TOKEN.sub("", en)
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n"}):
        return [f"unencodable characters {bad}"]  # the width check below cannot encode them either
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en or "{" in plain or "}" in plain:
        out.append("escape sequence, tab or stray brace in the English")
    want = Counter(t for t in TOKEN.findall(jp) if t not in FREE)
    have = Counter(t for t in TOKEN.findall(en) if t not in FREE)
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. %d")')
    jp_plain = TOKEN.sub("", jp)
    flat = " ".join(TOKEN.sub(" ", en).split()).lower()  # wrapped lines read as one
    for jps, ens, avoid, required in terms:
        if required and any(has_term(jp_plain, j) for j in jps) and not any(e.lower() in flat for e in ens):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        out += [f"glossary Avoid: {a}" for a in avoid if re.search(rf"\b{re.escape(a)}\b", en)]
    for jp_form, en_form in HONORIFICS.items():
        if jp_form in jp_plain and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    return out + width_problems(entry, en)


def index():
    out = {}
    for _, rows, entries in docs():
        tw = twins(rows)
        for e in entries:
            e["twin"] = tw.get(e["id"])
            out[f"{e['file']}:{e['id']}"] = e
    return out


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size, only=None):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    for key, e in index().items():
        if needs_english(e) and key not in taken and (not only or re.search(only, key)):
            groups.setdefault(group_of(e), []).append((key, e))
    batches, cur, chars = [], [], 0
    for group in groups.values():
        c = sum(len(TOKEN.sub("", e["jp"])) for _, e in group)
        if cur and (chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{k}\t\t{form(e)}\t{limit_label(e)}\t{e['jp']}" for k, e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        jps = " ".join(TOKEN.sub("", e["jp"]) for _, e in batch)
        used = [(j, ens[0]) for jpl, ens, *_ in terms for j in jpl if has_term(jps, j)]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                      or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def reuse(batch):
    """Writes bNNN.out.tsv with the lines whose JP an earlier batch already translated (letters and other text
    repeat across areas), and prints the rest: their English goes in bNNN.add.tsv."""
    known = {}
    for p in existing():
        out = TL / f"{p.stem}.out.tsv"
        if p.stem != batch and out.exists():
            en = {r[0]: "\t".join(r[1:]) for r in read_tsv(out)}
            for r in read_tsv(p):
                if r[0] in en:
                    known.setdefault(r[4], en[r[0]])
    have, todo = [], []
    for r in read_tsv(TL / f"{batch}.tsv"):
        (have if r[4] in known else todo).append(r)
    (TL / f"{batch}.out.tsv").write_text("".join(f"{r[0]}\t{known[r[4]]}\n" for r in have), encoding="utf-8",
                                         newline="\n")
    print(f"{batch}: {len(have)} reused, {len(todo)} to translate")
    for r in todo:
        print(f"{r[0].split(':')[1]}\t{r[4]}")


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = [(r[0], "\t".join(r[1:])) for f in (f"{batch}.out.tsv", f"{batch}.add.tsv") if (TL / f).exists()
            for r in read_tsv(TL / f)]
    got = [r[0] for r in rows]
    rows.sort(key=lambda r: want.index(r[0]) if r[0] in want else len(want))
    bad = []
    if sorted(got) != sorted(want):
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]}")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Wraps, writes the English and its S twins; refuses to replace different English unless told to."""
    plan = {}
    for _, rows, _ in docs():
        tw = twins(rows)
        by = {r["id"]: r for r in rows}
        for r in rows:
            key = f"{r['file']}:{r['id']}"
            if key in new:
                plan[key] = wrap(r, new[key])
        for s, e in tw.items():
            key = f"{by[e]['file']}:{e}"
            if key in new:  # from the translator's text, not the event line's wrapping
                plan[f"{by[s]['file']}:{s}"] = wrap(by[s], new[key].replace("{w}", ""))
    changed = 0
    for path, rows, _ in docs():
        for r in rows:
            key = f"{r['file']}:{r['id']}"
            if key in plan and r["en"] and r["en"] != plan[key] and not overwrite:
                sys.exit(f"{key} would lose {r['en']!r}: pass --overwrite if that is meant")
        touched = False
        for r in rows:
            key = f"{r['file']}:{r['id']}"
            if key in plan and r["en"] != plan[key]:
                r["en"] = plan[key]
                touched = True
                changed += 1
        if touched:
            save(path, rows)
    print(f"merged: {changed} entries changed")


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "split":
        return split(int(args[args.index("--size") + 1]) if "--size" in args else 3500,
                     args[args.index("--only") + 1] if "--only" in args else None)
    if cmd == "reuse":
        for b in args:
            reuse(b)
        return 0
    if cmd == "wrap":
        print(wrap({"id": "E", "jp": ""}, args[0]).replace("\\n", "\n"))
        return 0
    overwrite = "--overwrite" in args
    names = [a for a in args if a != "--overwrite"]
    entries, terms = index(), glossary()
    if cmd == "check" and not names:
        bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") and not e.get("twin")
               for p in problems(e, e["en"], terms)]
        print(f"{len(entries)} entries, {len(bad)} problems")
        print("\n".join(bad[:200]))
        return 1 if bad else 0
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    new, failed = {}, 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms)
        new.update(rows)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
    if failed:
        return 1
    if cmd == "merge":
        merge(new, overwrite)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split SECTION ... [--size 9000]   work/tl/bNNN.txt (what the translator reads),
                                                      bNNN.ids and build/terms_bNNN.txt for text without English
    python -X utf8 tools/batches.py check [bNNN ...]  a batch's output; with no batch, the whole script: every rule, and
                                                      no text without English (the phase check runs this)
    python -X utf8 tools/batches.py lint              the same as check with no batch (tools/check.py runs it)
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English: check, then overwrite.
                                                      --since: skip and list rows whose English changed after that file
                                                      was made (default: the work/review/ file FILE is named after)
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE   reviewer pairs file, with 2 context lines either side
    python -X utf8 tools/batches.py chapters [--out work/qa/story/chapters]   one story-pass file per section
    python -X utf8 tools/batches.py fit "text" [--box GROUP | --id ID]   dry run: message boxes, or width in a window
    python -X utf8 tools/batches.py terms             katakana names in 2+ sections missing from glossary.md

After the skill's assets/batches.py; tools/text.py knows the rows, the story order (its SECTIONS) and the limits.
Batch rows are numbered: `n<TAB>speaker<TAB>Japanese`, or `n<TAB>kind<TAB>limit<TAB>Japanese` for tables.
Output work/tl/bNNN.out.tsv: `n<TAB>English`, every n once, in order.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from functools import cache
from pathlib import Path

import fit as fitting
import text

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
GLOSSARY = ROOT / "glossary.md"
KEEP = ROOT / "script/keep_jp.txt"
MAX_ENTRIES = 360
JAPANESE = re.compile(r"[぀-ヿ㐀-鿿ｦ-ﾟ]")
SYMBOLS = set("♪☆★♥○×△□◯◇◆→←↑↓＼～α")  # in both the cp932 table and the PSP font; ♥ is not: see problems()
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "君": "-kun", "くん": "-kun", "様": "-sama", "さま": "-sama",
              "先輩": "-senpai", "氏": "-shi"}
SPOKEN = "Characters"  # glossary section whose names a message may replace by a pronoun; only Avoid is enforced there


@cache
def state():
    files, source = text.load()
    return files, text.entries(files, source)


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "latin" if char.isalnum() else "other"


def has_term(jp, term):
    """term occurs as a whole kana, kanji or letter run: ミン isn't in タイミング, 優 isn't in 優先."""
    if term not in jp:
        return False
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


@cache
def glossary():
    """[(section, JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables."""
    rows, section = [], ""
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append((section, [x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows


@cache
def drawn_out(honorific):
    """-san, and a shouted -saaan."""
    return re.compile(re.sub(r"([aeiou])", r"\1+", honorific))


def problems(e, en):
    """Every rule, on one text."""
    jp = e["jp"]
    if not en.strip():
        return ["empty English"]
    out = []
    message = e["box"] == "dialogue"
    plain = re.sub(r"(\\n)+", " ", en.replace(fitting.PAGE, " "))
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not " " <= c <= "~" and c not in SYMBOLS and not JAPANESE.match(c)} | set(plain) & {"\\", "♥"}):
        out.append(f"characters the game can't draw {bad}")
    if re.search(r" {2,}", plain.strip()) and not re.search("[　 ]{2,}", jp):
        out.append("double space")
    if en != en.strip() and (message or jp == jp.strip("　 ")):
        out.append("blank at the start or end")
    if e["box"] == "interface" and jp != jp.lstrip("　 ") and en == en.lstrip():
        out.append("keep the leading space: it separates joined fields")
    lower = f" {plain.lower()} "
    for section, jps, ens, avoid in glossary():
        hit = any(has_term(jp, j) for j in jps)
        if hit and not (message and section == SPOKEN) and not any(x.lower() in lower for x in ens):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        out += [f"glossary Avoid: {a} (write {ens[0]})" for a in avoid if hit and re.search(rf"\b{re.escape(a)}\b", plain)]
        if message and section == SPOKEN:   # not `hit`: a kanji honorific (様, 氏, 君) is one run with the name
            # a line may say "you" for the name, but a name that stays keeps its honorific
            named = any(re.search(rf"\b{re.escape(x)}\b", plain) for x in ens)
            out += [f"honorific {j}{h} needs {want}" for j in jps for h, want in HONORIFICS.items()
                    if j + h in jp and not drawn_out(want).search(lower) and (named or "you" not in lower)][:1]
    if message:
        if re.search("[。！？…]", jp) and len(en) < 0.55 * len(jp):
            out.append(f"{len(en)} characters for {len(jp)} of Japanese: something left out?")
        if not e["speaker"] and jp.startswith("「") and '"' not in en:
            out.append('a quote without a name plate keeps its "quotation marks"')
        if e["speaker"] and jp.startswith("「") and en.startswith('"') and en.endswith('"') and en.count('"') == 2 and "『" not in jp:
            out.append("no quotation marks around a line with a speaker")
    return out + text.problems(e, en)


def ids(batch):
    return (TL / f"{batch}.ids").read_text(encoding="utf-8").split()


def existing():
    return sorted(p.stem for p in TL.glob("b[0-9][0-9][0-9].ids"))


def split(names, size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    files, todo = state()
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {i for b in existing() for i in ids(b)}
    n = max((int(b[1:]) for b in existing()), default=0)
    sections = dict(text.sections(files))
    for name in names:
        mine = [todo[i] for i in sections[name] if i in todo and not todo[i]["en"] and i not in taken]
        total = sum(len(e["jp"]) for e in mine)
        count = max(1, -(-total // size), -(-len(mine) // MAX_ENTRIES))
        batches, chars = [[]], 0
        for e in mine:
            if chars >= total / count * len(batches) and batches[-1] or len(batches[-1]) >= MAX_ENTRIES:
                batches.append([])
            batches[-1].append(e)
            chars += len(e["jp"])
        done = []
        for batch in filter(None, batches):
            n += 1
            tag = f"b{n:03d}"
            (TL / f"{tag}.ids").write_text("\n".join(e["id"] for e in batch) + "\n", encoding="utf-8", newline="\n")
            rows = [f"{k}\t{e['speaker']}\t{e['jp']}" if e["box"] == "dialogue"
                    else f"{k}\t<{' '.join(e['groups']) or e['box']}>\t{text.room(e)}\t{e['jp']}" for k, e in enumerate(batch, 1)]
            (TL / f"{tag}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
            jps = "\n".join(f"{e['jp']}" for e in batch)
            used = [f"{j}\t{ens[0]}" for _, jpl, ens, _ in glossary() for j in jpl if has_term(jps, j)]
            (ROOT / f"build/terms_{tag}.txt").write_text("\n".join(used) + "\n", encoding="utf-8", newline="\n")
            done.append(f"{tag}({len(batch)})")
        print(name, *done)


def read_rows(path):
    return [line.split("\t", 1) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_out(batch):
    """[(id, English)]; a number that isn't in the batch stays as it is and fails the check."""
    path = TL / f"{batch}.out.tsv"
    if not path.exists():
        return []
    want = ids(batch)
    return [(want[int(r[0]) - 1] if r[0].isdigit() and 0 < int(r[0]) <= len(want) else r[0], r[1] if len(r) > 1 else "")
            for r in read_rows(path)]


def check_batch(batch):
    todo = state()[1]
    want, rows = ids(batch), read_out(batch)
    number = {i: n for n, i in enumerate(want, 1)}
    bad = []
    if [r[0] for r in rows] != want:
        got = Counter(r[0] for r in rows)
        bad.append(f"rows differ: missing {[number[i] for i in want if i not in got][:12]} unknown "
                   f"{[i for i in got if i not in number][:8]} twice {[number.get(i) for i, c in got.items() if c > 1][:8]} "
                   "(the order must match too)")
    questions = [(("？" in todo[i]["jp"]) != ("?" in en)) for i, en in rows if i in todo and todo[i]["box"] == "dialogue"]
    if len(questions) > 40 and sum(questions) > 0.2 * len(questions):
        bad.append(f"{sum(questions)} of {len(questions)} lines have a question mark on one side only: are rows shifted?")
    for i, en in rows:
        if i in todo:
            bad += [f"{number.get(i, i)}: {p}: {en!r}" for p in problems(todo[i], en)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written."""
    files, todo = state()
    if not overwrite and (lost := [i for i, en in new.items() if todo[i]["en"] not in ("", en)]):
        sys.exit(f"{len(lost)} rows already have other English ({lost[:3]}): pass --overwrite if that is meant")
    changed = 0
    for path, rows in files:
        touched = False
        for r in rows:
            if r["id"] in new and r["en"] != new[r["id"]]:
                r["en"], r["status"] = new[r["id"]], "done"
                touched = True
                changed += 1
        if touched:
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    state.cache_clear()
    print(f"merged: {changed} rows changed")


@cache
def keep_jp():
    rows = [x.split(None, 1) for x in KEEP.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"] if KEEP.exists() else []
    if short := [r[0] for r in rows if len(r) < 2]:
        sys.exit(f"keep_jp.txt: no reason for {short}")
    return {r[0] for r in rows}


def check_all():
    todo = state()[1]
    keep = keep_jp()
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in todo.items() if e["en"] and i not in keep for p in problems(e, e["en"])]
    missing = [i for i, e in todo.items() if not e["en"] and i not in keep]
    bad += text.joined() if not missing else []
    print(f"{len(todo)} texts, {len(missing)} without English, {len(bad)} problems")
    print("\n".join(bad[:60] + missing[:5]))
    return 1 if bad or missing else 0


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the reviewed file was written, and the rest."""
    seen = dict(read_rows(Path(f"{since}.hashes")))
    todo = state()[1]
    old = [r for r in rows if r[0] in seen and todo[r[0]]["en"] != r[1] and digest(todo[r[0]]["en"]) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def write_pairs(wanted, order, out):
    """`>> id | speaker | JP` then the English, in reading order; lines around the wanted ones have no >>."""
    todo = state()[1]
    show = sorted({j for n, i in enumerate(order) if i in wanted for j in range(max(0, n - 2), min(len(order), n + 3))})
    lines = []
    for k, n in enumerate(show):
        if k and n != show[k - 1] + 1:
            lines.append("...")
        e = todo[order[n]]
        lines += [f"{'>> ' if order[n] in wanted else ''}{e['id']} | {e['speaker'] or '-'} | {e['jp']}", f"   {e['en']}"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + f"\n## END - {len(wanted)} entries\n", encoding="utf-8", newline="\n")
    Path(f"{out}.hashes").write_text("".join(f"{i}\t{digest(todo[i]['en'])}\n" for i in sorted(wanted)),
                                     encoding="utf-8", newline="\n")


def reading_order():
    files, todo = state()
    return [(name, [i for i in rows if i in todo]) for name, rows in text.sections(files)]


def pairs(batches, out):
    wanted = {i for b in batches for i in ids(b)}
    write_pairs(wanted, [i for _, rows in reading_order() for i in rows], out)
    print(f"{len(wanted)} entries to {out}")


def chapters(out):
    """Story-pass files. The tables have no story: their review is the batch review."""
    for n, (name, rows) in enumerate(reading_order(), 1):
        if name != "TABLES":
            write_pairs(set(rows), rows, out / f"{n:02d}_{name}.txt")
    print(f"{n - 1} chapters in {out}")


def fit(words, box, key):
    e = state()[1][key] if key else {"box": box or "dialogue", "groups": [box] if box else [], "jp": "", "bytes": None, "speaker": "?"}
    if e["box"] == "dialogue":
        try:
            for page in fitting.pages(words):
                print("\n".join(f"{len(x):3} {x}" for x in page) + "\n--")
        except ValueError as err:
            print(err)
    bad = problems(e, words) if key else text.problems(e, words)
    print("; ".join(bad) or "OK")
    return 1 if bad else 0


def terms():
    files, todo = state()
    known = {j for _, jps, _, _ in glossary() for j in jps}
    seen = {}
    for name, rows in reading_order():
        jp = "\n".join(todo[i]["jp"] for i in rows)
        for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}|『[^』\n]{1,12}』|[Ａ-ＺA-Z][Ａ-ＺA-Z０-９0-9]{2,}", jp):
            if t.strip("『』") not in known:
                seen.setdefault(t.strip("『』"), Counter())[name] += 1
    rows = sorted(((sum(c.values()), t, c) for t, c in seen.items() if len(c) > 1), key=lambda r: -r[0])
    for n, t, c in rows:
        print(f"{t}\t{n}\t{' '.join(list(c)[:4])}")
    print(f"{len(rows)} terms in 2+ sections missing from {GLOSSARY.name}")


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if not argv or "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(args, int(opt(args, "--size", "9000")))
    if cmd == "terms":
        return terms()
    if cmd == "fit":
        box, key = opt(args, "--box"), opt(args, "--id")
        return fit(" ".join(args), box, key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out = ROOT / opt(args, "--out")
        return pairs(args, out)
    if cmd == "fix":
        dry, since = "--dry" in args, opt(args, "--since")
        name = Path(next(a for a in args if a != "--dry"))
        rows = [tuple(r) for r in read_rows(name)]
        guess = ROOT / f"work/review/{name.stem.removeprefix('fix_')}.txt"
        since = ROOT / since if since and since != "none" else guess if since != "none" and Path(f"{guess}.hashes").exists() else None
        if since:
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, their English changed since the review:", *(i for i, _ in old))
        todo = state()[1]
        bad = [f"{i}: {p}: {en!r}" for i, en in rows for p in (problems(todo[i], en) if i in todo else ["unknown id"])]
        print(f"{name}: " + ("OK" if not bad else f"{len(bad)} problems"), *bad, sep="\n  ")
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    names = [a for a in args if a != "--overwrite"]
    if cmd in ("check", "lint") and not names:
        return check_all()
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed, new = 0, {}
    for batch in names:
        bad, rows = check_batch(batch)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"), *bad[:80], sep="\n  ")
        if not bad:
            new.update(rows)
    if cmd == "merge" and new:
        merge(new, overwrite)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

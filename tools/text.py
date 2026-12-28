"""The translation list: which rows of script/ take English, what limits them, and the story order they are read in.

A row's English is its own `en`, else that of the row it stands for: `ref` (same message elsewhere), or the first row
with the same Japanese for names and other table text, which the game compares or repeats across files.
"""
import json
import re
from bisect import bisect_right
from pathlib import Path

import fit
import layout

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
EBOOT = "SYSDIR/EBOOT.BIN"
KEYS = {("production", "SAGE"), ("army", "SAGE")}  # compared by the battle setup (docs/re/marker.md)
CSV = {"unit", "weapon", "terrain"}                 # comma-separated tables
CHAPTERS = ("0_00 1_00 2_00 3_A0 4_A0 5_A1 6_A1 7_A1 5_A2 6_A2 7_A2 3_B0 4_B0 5_B3 6_B3 7_B3 5_B4 6_B4 7_B4").split()
# INTER/SUBEV by story arc: the chapter heading each arc opens with
ARCS = [("SUB_SAGE", "もうすぐお祭り"), ("SUB_ARIANRHOD", "連戦"), ("SUB_HRF", "駆け抜けるバカ"),
        ("SUB_ARMTEC", "牟田口先生の紛争講座"), ("SUB_SISTERS", "トリック・オア・トリート"),
        ("SUB_WHITEWATER", "接触篇"), ("SUB_UNION", "ユニオンの二人"), ("SUB_MANABI", "天才少女"),
        ("SUB_YUU", "おかしい司令官殿"), ("SUB_TSUKASA", "One"), ("SUB_SHOKO", "本多の願いと昌子の事情")]


def position(row):
    return int(row["id"].rsplit(":", 1)[1], 16)


def is_message(row):
    return row["box"] == "dialogue"


def flat(row):
    """The Japanese on one line: a message as one paragraph, other text with \\n where a line breaks."""
    if is_message(row):
        return "".join(x.strip("　 ") for x in row["jp"].splitlines())
    return row["jp"].replace("\r", "").rstrip("\n").replace("\n", "\\n")


def load():
    """[(path, rows)] of the whole script, and {row id: id of the row whose English it shows} for all live rows."""
    files = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(SCRIPT.rglob("*.json"))]
    names, source = {}, {}
    for _, rows in files:
        for r in rows:
            box = r["box"]
            if r["status"] == "data" or (box, r["jp"]) in KEYS or not (layout.groups(r) or box == "disc_title"):
                continue
            if box == "interface" and (kind := layout.link(position(r))):
                source[r["id"]] = (kind, r["jp"])      # the program's own copy of a part or production name
            elif is_message(r) or box == "interface":
                source[r["id"]] = r.get("ref", r["id"])
            else:
                source[r["id"]] = names.setdefault((box, r["jp"]), r["id"])
    return files, {k: names[v] if isinstance(v, tuple) else v for k, v in source.items()}


def entries(files, source):
    """One dict per text to translate: id, jp (one line), en, speaker, box, groups, bytes; `row` is the script's own."""
    by_id = {r["id"]: r for _, rows in files for r in rows}
    speakers = {r["jp"]: r.get("en") or r["jp"] for r in by_id.values() if r["box"] == "speaker" and source.get(r["id"]) == r["id"]}
    out = {}
    for i, first in source.items():
        r = by_id[i]
        e = out.get(first)
        if e is None:
            head = by_id[first]
            who = head.get("speaker") or ""
            e = out[first] = {"id": first, "jp": flat(head), "en": head.get("en", ""), "speaker": speakers.get(who, who),
                              "box": head["box"], "groups": [], "bytes": None, "row": head}
        e["groups"] += [g for g in layout.groups(r) if g not in e["groups"]]
        if r["max"] and not i.startswith(EBOOT):   # the program's strings are repacked, records have a fixed size
            e["bytes"] = min(e["bytes"] or r["max"], r["max"])
    return out


def problems(e, en):
    """What the box can't show; the language checks are in batches.py."""
    out = []
    if e["box"] == "dialogue":
        if "\\n" in en:
            return ["no \\n in a message: rows are broken automatically"]
        try:
            fit.pages(en)
        except ValueError as err:
            return [f"too long: {err}"]
        return []
    lines, jp = en.split("\\n"), e["jp"].split("\\n")
    if len(lines) > max(len(jp), 2 if "confirm" in e["groups"] else 1):
        out.append(f"{len(lines)} lines, the Japanese has {len(jp)}")
    for g in e["groups"]:
        limit = max(fit.LIMIT[g], *(fit.px(x, g) for x in jp))
        for line in lines:
            if (n := fit.px(line, g)) > limit:
                out.append(f"{g}: {n:.0f}px, over {limit:.0f}px: {line!r}")
    if e["bytes"] and len(en.replace("\\n", "\r\n").encode("cp932", "replace")) > e["bytes"]:
        out.append(f"over {e['bytes']} bytes")
    if e["box"] in CSV and re.search('[,"]', en):
        out.append("no comma or double quote in a table name")
    if e["box"] in ("interface", "system") and layout.FMT.findall(en) != layout.FMT.findall(e["jp"]):
        out.append(f"format codes must stay as they are, in order: {layout.FMT.findall(e['jp'])}")
    return out


def room(e):
    """The limit a translator sees."""
    if e["box"] == "dialogue":
        return ""
    if not e["groups"]:
        return f"{e['bytes']} bytes"
    n = min(int(max(fit.LIMIT[g], *(fit.px(x, g) for x in e["jp"].split("\\n"))) / fit.SCALE.get(g, 0.68) / 11.3)
            for g in e["groups"])
    return f"{min(n, e['bytes'] or n)} chars"


def sections(files):
    """[(name, [ids])] of every row in reading order."""
    rows = {p.relative_to(SCRIPT).as_posix()[:-5]: rs for p, rs in files}
    from_label = _main_sections(rows["MAIN/MAIN"])
    out, used = [], set()

    def add(name, *groups):
        ids = [r["id"] for g in groups for r in g]
        used.update(ids)
        out.append((name, ids))

    add("TUTORIAL", *(rows[k] for k in sorted(rows) if k.startswith("TUTORIAL/")))
    for c in CHAPTERS:
        extra = [k for k in ("SLG/CHAPTER1_00_SLG",) if c == "1_00"]
        slg = [rows[k] for k in [f"SLG/{c}_SLG", *extra] if k in rows]
        inter = [rows[k] for k in sorted(rows) if k.startswith(f"INTER/{c}_")]
        add(f"CH_{c}", from_label.get((c, "Start"), []), *slg, from_label.get((c, "End"), []), *inter)
    sub = rows["INTER/SUBEV"]
    starts = []
    for name, title in ARCS:
        starts.append(next(i for i, r in enumerate(sub) if r["box"] == "chapter" and title in r["jp"]))
    if starts != sorted(starts):
        raise ValueError("sub-event arcs out of order")
    for n, (name, _) in enumerate(ARCS):
        add(name, sub[0 if n == 0 else starts[n]:(starts + [len(sub)])[n + 1]])
    add("BATTLE_TALK", *(rs for k, rs in sorted(rows.items())
                         if k.startswith(("SLG/", "CUTIN/", "INTER/")) and not used.issuperset(r["id"] for r in rs)))
    add("TABLES", *(rs for k, rs in sorted(rows.items()) if not used.issuperset(r["id"] for r in rs)))
    return out


def _main_sections(rows):
    """MAIN holds every chapter: cut at the N_XX_ADV_Start/End labels saved in docs/main_labels.json (tools/text.py)."""
    labels = json.loads((ROOT / "docs/main_labels.json").read_text(encoding="utf-8"))
    offsets = [o for o, _ in labels]
    out = {}
    for r in rows:
        name = labels[max(bisect_right(offsets, position(r)) - 1, 0)][1]
        chapter = "7_B4" if name == "ending" else name[:4]
        part = "End" if "End" in name or name == "ending" else "Start"
        out.setdefault((chapter, part), []).append(r)
    return out


def english():
    """{id: English} for every live row, following references. Missing English is an error: the build ships whole."""
    files, source = load()
    todo = entries(files, source)
    if missing := [i for i, e in todo.items() if not e["en"]]:
        raise ValueError(f"{len(missing)} rows without English: {missing[:5]}")
    return {i: todo[first]["en"] for i, first in source.items()}


if __name__ == "__main__":
    import sd
    import extract
    raw = next(d for path, d in extract.sources() if path == "DATA/SCRIPT/MAIN/MAIN.SD")
    keep = sorted((o, n) for n, o in sd.parse(raw)[0] if re.match(r"\d_\w\d_ADV_(Start|End)|ending$", n))
    (ROOT / "docs/main_labels.json").write_text(json.dumps(keep) + "\n", encoding="utf-8", newline="\n")
    files, source = load()
    todo = entries(files, source)
    for name, ids in sections(files):
        mine = [todo[i] for i in ids if i in todo]
        print(f"{name:15} {len(mine):6} texts {sum(len(e['jp']) for e in mine):7} characters")
    print(len(source), "live rows,", len(todo), "texts")

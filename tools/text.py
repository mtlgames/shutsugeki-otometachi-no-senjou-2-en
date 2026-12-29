"""The translation list: which rows of script/ take English, what limits them, and the story order they are read in.

A row's English is its own `en`, else that of the row it stands for: `ref` (same message elsewhere), or the first row
with the same Japanese for names and other table text, which the game compares or repeats across files.
"""
import json
import re
from bisect import bisect_right
from functools import cache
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
                source[r["id"]] = r["id"] if r.get("en") else r.get("ref", r["id"])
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


FIRMWARE = {"system"}                       # the PSP's own message dialog wraps
SPLIT = {"skill_help", "part_help"}         # eef68 starts a new line at every " ["
STATUS = 127                                # characters the line under every screen holds (squeeze.status_line)

# What each printf code of a program string can print at its widest, in order. "@:x" is the English of the program string
# at x, "@group" the widest English of that group. A string with codes that is not listed fails the check.
VALUES = {
    0x23e8f4: ("@chapter", "@place"), 0x23e92c: ("@map_title", "@place", "@army"), 0x23e974: ("@map_title", "@army"),
    0x27fd74: ("SCGAL.DAT",), 0x2814b0: ("100",), 0x2814d8: ("99", "99"), 0x2817a0: ("99", "99"),
    0x281a08: ("@:281a50", "99", "99"), 0x281f40: ("999", "999", "@:281f0c"), 0x281f58: ("999", "999"),
    0x281f6c: ("@:281f30",), 0x281f7c: ("999999",), 0x281f8c: ("999",), 0x281f9c: ("65535",), 0x281fa8: ("100",),
    0x281fbc: ("9",) * 5, 0x281fe8: ("20", "20"), 0x282004: ("30", "30"), 0x2829b8: ("@map_marker",),
    0x286b50: ("100",), 0x2876fc: ("99", "99"), 0x288c4c: ("99",), 0x28909c: ("999999",),
    0x289d74: ("", ""), 0x289d80: ("", ""),     # name and description: measured as skill, part and *_help
    0x28a47c: ("@:28a4ac", "@:28a4b8"),
    0x28be28: ("Antitank Rocket", "tALL2"),  # widest WARM.DAT name + sub-code (tests/test_english.py checks it)
    0x28ce08: ("@army",), 0x28cea0: ("@army",),
    0x28cf38: ("@army",), 0x28cfd8: ("@army",), 0x28d020: ("@army",), 0x28d078: ("@army",), 0x28d150: ("99",),
}
# Lines the program joins from several strings: (name, the strings, most pixels before the status line narrows it)
RIVER, BUILDING = "@river", "@building"   # the program's names for a map hex: rivers and rails, then buildings
NAMES = {RIVER: range(0x282818, 0x28286c, 4), BUILDING: range(0x28714c, 0x2871ec, 4)}
# only a building has income, capture and building counts
# The status line's text texture ends at 1024 font pixels: 696 at its scale
FOOTERS = (("turn footer", (0x281f40, 0x281f6c, 0x281f7c, 0x281f8c), 696),
           ("building footer", (BUILDING, 0x282818, 0x281f9c, 0x281fa8, 0x281fbc, 0x281fe8, 0x282004), 696),
           ("river footer", (RIVER, 0x282860, 0x281fa8, 0x281fbc), 696),
           ("unit sheet prompts", (0x2897ec, 0x289804, 0x289818, 0x289824), 470))


@cache
def _translated():
    files, source = load()
    return entries(files, source)


def _program(at):
    return _translated()[f"{EBOOT}:{at:x}"]


@cache
def widest(ref):
    if ref.startswith("@:"):
        return _program(int(ref[2:], 16))["en"]
    if ref in NAMES:
        found = [_program(a)["en"] for a in NAMES[ref]
                 if f"{EBOOT}:{a:x}" in _translated() and a not in (0x282818, 0x282860)]
    else:
        found = [e["en"] for e in _translated().values() if ref[1:] in e["groups"]]
    return max(found, key=fit.advance)


def expand(e, line):
    """The line with each printf code replaced by the widest thing it can print."""
    codes = [m for m in layout.FMT.finditer(line) if m[0] != "%%"]
    if codes and any(c != "%%" for c in layout.FMT.findall(e["jp"])):   # else "%" is only a character
        at = int(e["id"].rsplit(":", 1)[1], 16)
        whole = [m for m in layout.FMT.findall(e["en"]) if m != "%%"]
        before = e["en"].split(line)[0]
        first = len([m for m in layout.FMT.findall(before) if m != "%%"])
        values = VALUES[at]
        if len(values) != len(whole):
            raise ValueError(f"{e['id']}: {len(whole)} codes, {len(values)} values in text.VALUES")
        for m, value in reversed(list(zip(codes, values[first:]))):
            value = widest(value) if value.startswith("@") else value
            width = re.match(r"%[-+0 ]*(\d*)", m[0])[1]
            line = line[:m.start()] + value.rjust(int(width or 0)) + line[m.end():]
    return line.replace("%%", "%")


def joined():
    """The lines the program builds from several strings, too wide or too long."""
    out = []
    for name, parts, most in FOOTERS:
        line = "".join(widest(p) if p in NAMES else expand(_program(p), _program(p)["en"]) for p in parts)
        if (n := fit.px(line, "hud_field")) > most or len(line) > STATUS:
            out.append(f"{name}: {n:.0f}px (most {most}), {len(line)} characters (most {STATUS}): {line!r}")
    return out


def measures(e, g, line):
    """[(piece, group to measure it as)] of one stored line, as the renderer breaks it."""
    if g == "map_title" and not e.get("id", "").startswith("MAP/MAP9"):
        g = "campaign_title"            # the story briefing's banner; MAP9xx are the Single list's
    if g in FIRMWARE:
        return [(word, g) for word in line.split()]
    if g in SPLIT:
        return [(x, g) for x in line.replace(" [", "\n[").split("\n")]
    return [(line, g)]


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
    most = max(*(layout.ROWS.get(g, 1) for g in e["groups"] or [""]), 1)
    if e["groups"] != ["objectives"]:       # the original's five lines on map 905 run over the heading below
        most = max(len(jp), most)
    if len(lines) > most:
        out.append(f"{len(lines)} lines, the window holds {most}")
    for g in e["groups"]:
        for line in lines:
            for piece, group in measures(e, g, line):
                piece = expand(e, piece)
                if (n := fit.px(piece, group)) > fit.LIMIT[group]:
                    out.append(f"{group}: {n:.0f}px, over {fit.LIMIT[group]:.0f}px: {piece!r}")
                if group == "controls" and len(piece) > STATUS:
                    out.append(f"{len(piece)} characters, the status line holds {STATUS}")
    if e["bytes"] and len(en.replace("\\n", "\r\n").encode("cp932", "replace")) > e["bytes"]:
        out.append(f"over {e['bytes']} bytes")
    if e["box"] in CSV and re.search('[,"]', en):
        out.append("no comma or double quote in a table name")
    if e["box"] in ("interface", "system") and not layout.same_codes(e["jp"], en):
        out.append(f"format codes must stay as they are, in order: {layout.FMT.findall(e['jp'])}")
    return out


def room(e):
    """The limit a translator sees."""
    if e["box"] == "dialogue":
        return ""
    if not e["groups"]:
        return f"{e['bytes']} bytes"
    n = min(int(fit.LIMIT[g] / fit.SCALE.get(g, 2 / 3) / 11.3) for g in e["groups"])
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

"""A fresh English build, read back from the image: every translated string where the game reads it, every program
pointer following its string, and no Japanese left but what has a stated reason to stay.

What each string must be comes from script/ alone (`expected`), not from the list the build inserts (build.banks), so a
row the build drops fails here."""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import build  # noqa: E402
import extract  # noqa: E402
import fields  # noqa: E402
import fit  # noqa: E402
import inject  # noqa: E402
import iso9660  # noqa: E402
import layout  # noqa: E402
import sd  # noqa: E402
import skill  # noqa: E402
import text  # noqa: E402

JAPANESE = batches.JAPANESE
SCRIPT_BOXES = ("dialogue", "speaker", "choice", "chapter", "place")
WIDE = re.compile("[ぁ-ゖァ-ヺ一-鿿]")
# two or more full-width kana or kanji in a row, as cp932 bytes
WIDE_RUN = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x81\x5b|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}")
# the program's string pools, and the number tables inside them whose bytes happen to decode as Japanese
POOLS = ((0x23e7c4, 0x23f654, "utf-8"), (0x27fd00, 0x28ee00, "cp932"))
NOT_TEXT = {
    "integer tables": (range(0x282dc0, 0x282e40), range(0x2833d0, 0x283450), range(0x284190, 0x284210)),
    "single words of pointer or float data": tuple(range(a, a + 1) for a in (
        0x27fe90, 0x283868, 0x283bc8, 0x2855f8, 0x287458, 0x28745c, 0x28cd48, 0x28d750, 0x28e9f0)),
    "float before the C++ symbol basic_string": (range(0x287125, 0x287126),),
}


def disc_name(path):
    return "PSP_GAME/" + (path if path in (extract.EBOOT, "PARAM.SFO") else "USRDIR/" + path)


def reason(row):
    """Why a Japanese string may stay. None: it may not."""
    if row["status"] == "data":
        return "read by the program as data"
    if row["id"].rsplit(":", 1)[0] in layout.RESIDUAL:
        return "bank the game never opens (docs/re/marker.md)"
    if (row["box"], row["jp"]) in text.KEYS:
        return "name the battle setup compares"
    if row["box"] == "preset":
        return "preset name no screen reads (docs/re/marker.md)"
    if row["id"] in batches.keep_jp():
        return "script/keep_jp.txt"
    if row["box"] == "interface" and not layout.groups(row):
        return "font name, comparison key or diagnostic (layout.interface)"
    if row["box"] == "button_id":
        return "button identifier"
    return None


def expected(script):
    """{bank: [(row, English as the disc must hold it)]}: a row's own `en`, else its `ref`'s, else that of the same
    name in the same box (for the program's copy of a part or production name, in that box)."""
    named = {}
    for r in script.values():
        if r.get("en"):
            named.setdefault((r["box"], r["jp"]), r["en"])
    out, missing = {}, []
    for i, r in script.items():
        if reason(r):
            continue
        en = r.get("en") or script.get(r.get("ref"), {}).get("en")
        if not en and r["box"] != "dialogue":
            linked = layout.link(int(i.rsplit(":", 1)[1], 16)) if r["box"] == "interface" else None
            en = named.get((linked or r["box"], r["jp"]))
        if not en:
            if JAPANESE.search(r["jp"]):
                missing.append(i)
            continue
        if r["box"] == "dialogue":
            en = [[line + "\n" for line in box] for box in fit.pages(en)]
        else:
            en = en.replace("\\n", "\r\n" if "\r\n" in r["jp"] else "\n")
        out.setdefault(i.rsplit(":", 1)[0], []).append((r, en))
    assert not missing, f"{len(missing)} rows without English: {missing[:5]}"
    return out


@pytest.fixture(scope="module")
def script():
    return {r["id"]: r for path in sorted(text.SCRIPT.rglob("*.json"))
            for r in json.loads(path.read_text(encoding="utf-8"))}


@pytest.fixture(scope="module")
def wanted(script):
    return expected(script)


@pytest.fixture(scope="module")
def built(tmp_path_factory, wanted):
    """(the expected English rows by bank, {bank: (original bytes, bytes read back from a fresh image)})"""
    updates = build.text_files()
    image = tmp_path_factory.mktemp("english") / "english.iso"
    iso9660.patch(build.ISO, image, updates)
    build.check_disc(build.ISO, image, updates)
    files = {}
    with image.open("rb") as f:
        where = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        for path, raw in extract.sources():
            if (name := disc_name(path)) in updates:
                lba, size = where["/" + name]
                f.seek(lba * 2048)
                files[path[len(extract.SD_PREFIX):-3] if path.endswith(".SD") else path] = raw, f.read(size)
    image.unlink()   # 1.6 GB
    return wanted, files


def test_every_bank_built(built):
    banks, files = built
    assert set(banks) == set(files)


def check_script(bank, raw, new, rows):
    """Each message and label of one scene, in order, as the disc now holds it -> how many of each box."""
    english = {row["id"]: en for row, en in rows}
    _, code, strings, _ = sd.inspect(raw)
    want, used = [], set()
    speaker = None
    for r in extract.script_rows(bank, code, strings, "en"):
        en = english.get(r["id"])
        used.add(r["id"])
        if r["box"] == "speaker":
            speaker = ("speaker", en if en is not None else r["jp"])
            want.append(speaker)
        elif r["box"] == "dialogue" and en is not None:
            for i, lines in enumerate(en):   # a second box is a second message command, under the same name
                if i and r["speaker"]:
                    want.append(speaker)
                want.append(("dialogue", "".join(lines)))
        else:
            want.append((r["box"], en if en is not None else r["jp"]))
    assert not english.keys() - used, f"{bank}: rows the scene doesn't have {sorted(english.keys() - used)[:5]}"
    _, code, strings, _ = sd.inspect(new)   # also proves jumps and labels still resolve
    got = [(r["box"], r["jp"]) for r in extract.script_rows(bank, code, strings, "en")]
    assert got == want, bank
    # no string outside those rows either; labels are jump targets and may be Japanese
    left = [s for s in strings if JAPANESE.search(code[s.pos:s.end].decode("cp932", "replace"))]
    assert not left, f"{bank}: {len(left)} Japanese strings, first at {left[0].pos:x}"
    return Counter(box for box, _ in got)


def test_scripts(built):
    banks, files = built
    checked = Counter()
    for bank, (raw, new) in files.items():
        if banks[bank][0][0]["box"] in SCRIPT_BOXES:
            checked += check_script(bank, raw, new, banks[bank])
    assert checked["dialogue"] > 20000, checked


def test_a_dropped_line_fails(wanted):
    """The build inserting one line less than the script has must not pass."""
    bank, dropped = "INTER/0_00_YUUKO", "INTER/0_00_YUUKO:5ba54"
    rows = build.banks()[bank]
    assert dropped in {row["id"] for row, _ in rows}
    raw = next(raw for path, raw in extract.sources() if path == f"{extract.SD_PREFIX}{bank}.SD")
    new = inject.insert(bank, raw, [x for x in rows if x[0]["id"] != dropped])
    with pytest.raises(AssertionError):
        check_script(bank, raw, new, wanted[bank])


def test_tables(built, script):
    banks, files = built
    for bank, (raw, new) in files.items():
        if bank == extract.EBOOT or banks[bank][0][0]["box"] in SCRIPT_BOXES:
            continue
        english = {int(row["id"].rsplit(":", 1)[1], 16): en for row, en in banks[bank]}
        old = [f for f in fields.data_fields(bank, raw) if f.end > f.pos]
        now = [f for f in fields.data_fields(bank, new) if f.end > f.pos]
        assert [f.box for f in now] == [f.box for f in old], bank
        for a, b in zip(old, now):
            got = extract.decode(new[b.pos:b.end], b.codec)
            if a.pos in english:
                assert got == english.pop(a.pos), f"{bank}:{a.pos:x}"
            else:
                assert got == extract.decode(raw[a.pos:a.end], a.codec), f"{bank}:{a.pos:x} changed"
                if JAPANESE.search(got):
                    assert reason(script.get(f"{bank}:{a.pos:x}") or {"id": f"{bank}:{a.pos:x}", "box": a.box, "jp": got,
                                                                     "status": "data" if a.data else "new"}), \
                        f"{bank}:{a.pos:x} is still {got!r}"
        assert not english, f"{bank}: not found {list(english)[:5]}"


def test_no_japanese_outside_fields(built):
    """Script, table and map files: Japanese is in a string the tests above read, or after the terminator of a
    fixed-size slot, unread."""
    banks, files = built
    for bank, (_, new) in files.items():
        if bank == extract.EBOOT or bank == "PARAM.SFO":
            continue
        if banks[bank][0][0]["box"] in SCRIPT_BOXES:
            _, new, strings, _ = sd.inspect(new)
            spans = [(s.pos, s.end) for s in strings]
        else:
            spans = [(f.pos, f.end if f.limit is None else f.pos + f.limit + 1) for f in fields.data_fields(bank, new)]
        for m in WIDE_RUN.finditer(new):
            assert any(a <= m.start() < b for a, b in spans), \
                f"{bank}:{m.start():x} {m[0].decode('cp932', 'replace')!r} is in no field"


def string_at(elf, address):
    start = elf.off(address)
    return elf.d[start:elf.d.index(0, start)]


def test_program(built, script):
    """Follow each code and data reference of the original to what the built program has there."""
    banks, files = built
    raw, new = files[extract.EBOOT]
    old, data = fields.executable(raw)
    now = fields.executable(new)[0]
    english = {int(row["id"].rsplit(":", 1)[1], 16): en.encode(row.get("codec", "cp932"))
               for row, en in banks[extract.EBOOT]}
    redirected = {0x10e4f0}   # the database's type names now come from the detail view's array (inject.edited_elf)
    followed = 0
    for at, want in english.items():
        sites = [s for s in old.xrefs.get(at, []) if s not in redirected]
        for site in sites:
            assert string_at(now, now.ref_at[site]) == want, f"{at:x}: the reference at {site:x}"
            followed += 1
        if not sites:
            assert string_at(now, at) == want, f"{at:x}"
    assert followed > 700, followed
    # every string the built program still points at, with Japanese in it, is one that has a reason to stay
    original = list(fields.elf_fields(old, data))
    kept = {}
    for f in original:
        if f.pos not in english:
            kept[f.pos] = script.get(f"{extract.EBOOT}:{f.pos:x}") or {
                "id": f"{extract.EBOOT}:{f.pos:x}", "box": f.box, "status": "data" if f.data else "new",
                "jp": extract.decode(data[f.pos:f.end], f.codec)}
    for at, row in kept.items():
        value = row["jp"]
        if JAPANESE.search(value):
            assert reason(row), f"{at:x} stays {value!r}"
    stay = {at: row["jp"] for at, row in kept.items()}
    bad = unexplained(now, stay, [f for f in original if f.pos in english])
    assert not bad, f"{len(bad)} unexplained: {bad}"
    # and Japanese that may stay at one place may not be at another: the ON button of the settings
    key = "河川"
    assert key in stay.values() and string_at(now, 0x284e38) == b"ON"
    start = now.off(0x284e38)
    now.d = now.d[:start] + key.encode("cp932") + now.d[start + 4:]
    assert [at for at, _ in unexplained(now, stay, [f for f in original if f.pos in english])] == ["284e38"]


def unexplained(now, stay, moved):
    """Japanese in the two string pools, every byte of them, referenced or not, that is none of: a string of `stay`
    ({address: text}) at its own address; what is left of the original of a translated string (`moved`), which nothing
    points at; numbers that decode as Japanese."""
    referenced = set(now.xrefs) | set(now.ref_at.values())
    bad = []
    for lo, hi, codec in POOLS:
        at = lo
        while at < hi:
            value = string_at(now, at)
            start, at = at, at + len(value) + 1
            try:
                value = value.decode(codec)
            except UnicodeDecodeError:
                continue
            # full-width only: the pools' numbers decode to stray half-width kana
            if not WIDE.search(value) or not value.replace("\r", "").replace("\n", "").isprintable():
                continue
            if stay.get(start) == value:
                continue
            # the original of a string that moved, or the tail a shorter English left of it
            if start not in referenced and any(f.pos <= start < f.end for f in moved):
                continue
            if not any(start in r for ranges in NOT_TEXT.values() for r in ranges):
                bad.append((f"{start:x}", value[:30]))
    return bad


def test_boxes(built, tmp_path):
    """The final strings, as drawn, through the skill's box gate: every group has a measured box with its proof shot.
    All boxes are `px` rows, so the widths themselves are tools/batches.py lint's (text.problems)."""
    banks, _ = built
    lines = []
    for rows in banks.values():
        for row, en in rows:
            drawn = "".join(x for box in en for x in box) if row["box"] == "dialogue" else en
            drawn = drawn.replace("\r", "").rstrip("\n").replace("\n", "\\n")
            for i, group in enumerate(layout.groups(row)):
                jp = row["jp"].replace("\r", "").rstrip("\n").replace("\n", "\\n")
                lines.append("\t".join((f"{row['id']}#{i}", group, jp.replace("\t", " "), drawn.replace("\t", " "))))
    export = tmp_path / "final.tsv"
    export.write_text("\n".join(lines) + "\n", encoding="utf-8")
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.SKILL) / "scripts/boxes.py"), str(export),
                          str(ROOT / "docs/boxes.tsv"), "--root", str(ROOT)], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]

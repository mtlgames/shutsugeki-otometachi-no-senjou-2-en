"""A fresh English build, read back from the image: every translated string where the game reads it, every program
pointer following its string, and no Japanese left but what has a stated reason to stay."""
import json
import re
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
import iso9660  # noqa: E402
import layout  # noqa: E402
import sd  # noqa: E402
import text  # noqa: E402

JAPANESE = batches.JAPANESE


def disc_name(path):
    return "PSP_GAME/" + (path if path in (extract.EBOOT, "PARAM.SFO") else "USRDIR/" + path)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(the English rows by bank, {bank: (original bytes, bytes read back from a fresh image)})"""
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
    return build.banks(), files


@pytest.fixture(scope="module")
def script():
    return {r["id"]: r for path in text.SCRIPT.rglob("*.json") for r in json.loads(path.read_text(encoding="utf-8"))}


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


def test_every_bank_built(built):
    banks, files = built
    assert set(banks) == set(files)


def test_scripts(built):
    """Each message and label, in order, as the disc now holds it."""
    banks, files = built
    checked = Counter()
    for bank, (raw, new) in files.items():
        if banks[bank][0][0]["box"] not in ("dialogue", "speaker", "choice", "chapter", "place"):
            continue
        english = {row["id"]: en for row, en in banks[bank]}
        _, code, strings, _ = sd.inspect(raw)
        want = []
        speaker = None
        for r in extract.script_rows(bank, code, strings, "en"):
            en = english.get(r["id"])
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
        _, code, strings, _ = sd.inspect(new)   # also proves jumps and labels still resolve
        got = [(r["box"], r["jp"]) for r in extract.script_rows(bank, code, strings, "en")]
        assert got == want, bank
        checked.update(box for box, _ in got)
    assert checked["dialogue"] > 20000, checked


def test_tables(built, script):
    banks, files = built
    for bank, (raw, new) in files.items():
        if bank == extract.EBOOT or banks[bank][0][0]["box"] in ("dialogue", "speaker", "choice", "chapter", "place"):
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
    kept = {}
    for f in fields.elf_fields(old, data):
        if f.pos not in english:
            kept[f.pos] = script.get(f"{extract.EBOOT}:{f.pos:x}") or {
                "id": f"{extract.EBOOT}:{f.pos:x}", "box": f.box, "status": "data" if f.data else "new",
                "jp": extract.decode(data[f.pos:f.end], f.codec)}
    for at, row in kept.items():
        value = row["jp"]
        if JAPANESE.search(value):
            assert reason(row), f"{at:x} stays {value!r}"
    for target, sites in now.xrefs.items():
        if not (0x23e7c4 <= target <= 0x23f654 or 0x27fd00 <= target < 0x28ee00 or target == 0x29d7a0):
            continue
        if target in now.ref_at or target == 0x288694:   # a relocated word or an integer table, as in elf_fields
            continue
        value = string_at(now, target)
        try:
            value = value.decode("utf-8" if target < 0x27fd00 else "cp932")
        except UnicodeDecodeError:
            continue
        if re.search(r"[ぁ-ゖァ-ヺ一-鿿]", value) and value.isprintable():
            assert target in kept or any(row["jp"] == value for row in kept.values()), f"{target:x} shows {value!r}"

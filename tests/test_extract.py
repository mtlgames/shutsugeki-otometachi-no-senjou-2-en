"""Prove extraction and relocation against the original ISO, independent of translated builds."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
import sd  # noqa: E402


# Scan the original bytes, including binary prefixes, unused records and post-NUL tails.
RUN = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}|[\xa1-\xdf]{4,}")
UTF8 = re.compile(rb"(?:[\xe3-\xe9\xef][\x80-\xbf]{2}){2,}")


def coverage(name, d, live, tails, names):
    mask = bytearray(len(d))
    for p, end in tails:
        mask[p:end] = b"T" * (end - p)
    for p, end in live:
        assert 1 not in mask[p:end], (name, p)
        mask[p:end] = b"\1" * (end - p)

    if name == extract.EBOOT:
        # The large tables between the UTF-8 and cp932 pools convert character codes.
        runs = [UTF8.finditer(d, 0x23e700, 0x23f700), RUN.finditer(d, 0x27f600, 0x28ee00),
                RUN.finditer(d, 0x29d7a0, 0x29d7a8)]
    elif name == "PARAM.SFO":
        runs = [UTF8.finditer(d)]
    else:
        runs = [RUN.finditer(d)]
    if names:
        runs.append(names.finditer(d))
    for matches in runs:
        for m in matches:
            if name == "DATA/SYS/ICNOIRTPS.DAT" and m.start() in (2183347, 2318094):
                assert set(m[0]) == {0xcd}  # uninitialised debug fill
                continue
            assert 0 not in mask[m.start():m.end()], (name, hex(m.start()), m[0][:30])


def test_original_text():
    counts = Counter()
    ids = set()
    names = None

    def audit(path, d, parsed, rows):
        nonlocal names
        counts["files"] += 1
        if path.endswith(".SD"):
            labels, code, strings, jumps = parsed
            counts["scripts"] += 1
            counts["jumps"] += len(jumps)
            counts["lines"] += sum(s.kind == "line" for s in strings)
            _, (_, variables, third), base = sd.parse(d)
            assert third == 0
            for i in range(base - 8 - variables * 68, base - 8, 68):
                assert d[i:i + 64].split(b"\0", 1)[0].isascii()
            for label, target in labels:
                if label.startswith("*"):
                    counts["titles"] += 1
                    assert code[target:code.index(0, target)] == label[1:].encode("cp932")
                else:
                    assert label.isascii()
            # Reconstitute every literal, even empty names, voice paths and resource IDs.
            edits = {s.pos: extract.encode(extract.decode(code[s.pos:s.end])) for s in strings}
            for row in rows:
                pos = int(row["id"].rsplit(":", 1)[1], 16)
                if row["box"] == "dialogue":
                    rebuilt = b"".join(edits[p] for p in row["slots"])
                    assert pos == row["slots"][0]
                else:
                    rebuilt = edits[pos]
                assert rebuilt == extract.encode(row["jp"])
            assert sd.rewrite(d, parsed, edits) == d, path
            coverage(path, code, [(s.pos, s.end) for s in strings], [], names)
            if path.endswith("/MAIN.SD"):
                verify_growth(d, parsed)
            return

        if path == "CHARA/CHARADAT.BIN":
            pilots = {d[x.pos:x.end] for x in parsed if x.box in ("pilot", "short_name")}
            names = re.compile(b"(?:" + b"|".join(map(re.escape, sorted(pilots))) + rb")(?=\0)")
            assert {struct.unpack_from("<I", d, i)[0] for i in range(0, 520, 4)} == set(range(520, len(d)+1, 676))
        counts["fields"] += len(rows)
        counts["maps"] += path.endswith(".OTM")
        out = bytearray(d)
        tails = []
        for slot in parsed:
            raw = d[slot.pos:slot.end]
            if slot.limit is not None:
                assert len(raw) <= slot.limit
                if len(raw) < slot.limit:
                    assert d[slot.end] == 0
                    tails.append((slot.end + 1, slot.pos + slot.limit + 1))
            if path == extract.EBOOT:
                assert slot.refs or slot.data
                assert d[slot.end] == 0
                counts["refs"] += len(slot.refs)
            if path == "PARAM.SFO":
                assert struct.unpack_from("<I", d, slot.refs[0])[0] == len(raw) + 1
            out[slot.pos:slot.end] = extract.encode(extract.decode(raw, slot.codec), slot.codec)
        assert out == d, path
        coverage(path, d, [(s.pos, s.end) for s in parsed], tails, names)

    paths = set()
    for bank, expected in extract.banks(audit=audit):
        path = extract.SCRIPT / (bank + ".json")
        paths.add(path)
        saved = json.loads(path.read_text(encoding="utf-8"))
        for source, actual in zip(expected, saved, strict=True):
            # Translation, status and editorial notes may change. Source locations cannot.
            for key in ("id", "jp", "box", "max", "speaker", "voice", "slots", "ref", "codec", "ptr", "length_at"):
                assert source.get(key) == actual.get(key), (source["id"], key)
            assert isinstance(actual["en"], str)
            if source["status"] == "data":
                assert actual["status"] == "data", source["id"]
            if "ref" in source:
                assert source["ref"] in ids
            assert source["id"] not in ids
            ids.add(source["id"])
            counts[source["box"]] += 1
    assert paths == set(extract.SCRIPT.rglob("*.json"))
    assert counts["files"] == 804
    assert len(paths) == 345 and len(ids) == 91839
    assert counts["scripts"] == 255 and counts["maps"] == 38
    assert counts["jumps"] == 610679 and counts["titles"] == 345
    assert counts["lines"] == 68301 and counts["dialogue"] == 51659 and counts["choice"] == 1125
    assert counts["fields"] == 55906 and counts["refs"] == 1081
    assert counts["system"] == 28 and counts["disc_title"] == 1


def verify_growth(d, parsed):
    labels, code, strings, jumps = parsed
    first = next(s for s in strings if s.kind == "line")
    offset = first.pos
    new = sd.rewrite(d, parsed, {offset: b"TEST " + code[offset:first.end]})
    after, changed, _, sites = sd.inspect(new)

    def moved(p):
        return p + 5 if p > offset else p

    assert after == [(name, moved(pos)) for name, pos in labels]
    assert sites == list(map(moved, jumps))
    for old, relocated in zip(jumps, sites, strict=True):
        target, = struct.unpack_from("<I", code, old)
        assert struct.unpack_from("<I", changed, relocated)[0] == moved(target)
    # A target inside the message must fail even if the original string still decodes.
    broken = bytearray(d)
    struct.pack_into("<I", broken, len(d) - len(code) + jumps[0], offset + 1)
    with pytest.raises(ValueError, match="into operand"):
        sd.inspect(bytes(broken))


def test_codec_and_dump_guard(tmp_path):
    assert extract.decode(b"\x81\x40! \n") == "　! \n"
    assert extract.decode(b"\x01A\x81") == "[01]A[81]"
    assert extract.decode(b"\x87\x90") == "[87][90]"  # duplicate encoding of ≒
    work = tmp_path / "bank.json"
    work.write_bytes(b"edits")
    with pytest.raises(SystemExit, match="contains JSON"):
        extract.dump(tmp_path, "en", False)
    assert work.read_bytes() == b"edits"

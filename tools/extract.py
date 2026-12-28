"""Extract the verified disc into script/*.json. Existing work is protected unless --force is explicit."""
import argparse
from functools import cache
from itertools import groupby
import json
from pathlib import Path

import build
import check_rom
import fields
import iso9660
import sd
from tbl import Table

SCRIPT = build.ROOT / "script"
EBOOT = "SYSDIR/EBOOT.BIN"
SD_PREFIX = "DATA/SCRIPT/"


@cache
def japanese():
    """Build the canonical table from Python's Windows-31J mapping. Aliases escape bytewise."""
    codes = [bytes([i]) for i in range(32, 256)]
    codes.extend(bytes((hi, lo)) for hi in (*range(0x81, 0xa0), *range(0xe0, 0xfd))
                 for lo in range(0x40, 0xfd))
    lines = []
    for raw in codes:
        try:
            c = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if c.encode("cp932") == raw and (c.isprintable() or c == "　"):
            lines.append(raw.hex() + "=" + (r"\s" if c == " " else c))
    t = Table(lines)
    for c in "\r\n\t":
        t.dec[c.encode()] = c
        t.enc[c] = c.encode()
    return t


@cache
def decode(raw, codec="cp932"):
    if codec == "utf-8":
        text = raw.decode(codec)
    else:
        text, used = japanese().decode(raw, length=len(raw))
        if used != len(raw):
            raise ValueError(f"partial decode of {raw!r}")
    if encode(text, codec) != raw:
        raise ValueError(f"non-reversible {codec} string {raw!r}")
    return text


@cache
def encode(text, codec="cp932"):
    return text.encode("utf-8") if codec == "utf-8" else japanese().encode(text)


def sources():
    """Yield every text-bearing file and candidate data file directly from the disc."""
    check_rom.check()
    with build.ISO.open("rb") as f:
        for path, lba, n, _ in iso9660.listing(f):
            name = path.removeprefix("/PSP_GAME/").removeprefix("USRDIR/")
            if (name in (EBOOT, "PARAM.SFO", "CHARA/CHARADAT.BIN", "RF/RFWEAPON.DAT")
                    or name.startswith(("DATA/", "MAP/", "RULE/")) or name == "CHARA/SOLDIER.DAT"):
                f.seek(lba * 2048)
                yield name, f.read(n)


def record(bank, pos, box, jp, lang, limit=None, data=False):
    return {"id": f"{bank}:{pos:x}", "box": box, "jp": jp, lang: "", "max": limit,
            "status": "data" if data else "new", "notes": ""}


def script_rows(bank, code, strings, lang):
    for command, group in groupby(strings, key=lambda s: s.command):
        parts = list(group)
        values = [decode(code[s.pos:s.end]) for s in parts]
        if parts[0].kind == "voice":
            voice, speaker, second, *lines = values
            if second or not lines or any(not x.endswith("\n") or x.count("\n") != 1 for x in lines):
                raise ValueError(f"unexpected message in {bank} at {command:x}")
            if speaker:
                yield record(bank, parts[1].pos, "speaker", speaker, lang)
            row = record(bank, parts[3].pos, "dialogue", "".join(lines), lang)
            row.update(speaker=speaker, voice=voice, slots=[x.pos for x in parts[3:]])
            yield row
        else:
            for slot, v in zip(parts, values):
                box = {"choice": "choice", "op6b": "chapter", "op6c": "place"}.get(slot.kind)
                if box and v:
                    yield record(bank, slot.pos, box, v, lang)
                elif not v.isascii():
                    raise ValueError(f"unclassified script literal {bank}:{slot.pos:x} {v!r}")


def field_rows(bank, d, slots, lang):
    for s in slots:
        jp = decode(d[s.pos:s.end], s.codec)
        if not jp:
            continue  # empty field with stale bytes after the NUL
        row = record(bank, s.pos, s.box, jp, lang, s.limit, s.data)
        if s.codec != "cp932":
            row["codec"] = s.codec
        if s.refs:
            if bank == "PARAM.SFO":
                row["length_at"] = s.refs[0]
            else:
                row["ptr"] = list(s.refs)
        yield row


def compact(rows, memory):
    """Preserve an address for each occurrence and allow an override at that ID."""
    for row in rows:
        box = row["box"]
        if box == "dialogue" and not row["voice"] and len(row["jp"]) < 13:
            # Keep short reactions independent, except for complete inventory notices.
            if not row["jp"].endswith(("を入手。\n", "を入手した。\n", "を手に入れた。\n")):
                yield row
                continue
        key = (box, row.get("speaker"), row.get("voice"), row["jp"], row["max"], row["status"])
        first = memory.setdefault(key, row["id"])
        if first != row["id"]:
            row["ref"] = first
        yield row


def banks(lang="en", audit=None):
    memory = {}
    for path, raw in sources():
        if path.endswith(".SD"):
            bank = path[len(SD_PREFIX):-3]
            parsed = sd.inspect(raw)
            _, code, strings, _ = parsed
            rows = list(script_rows(bank, code, strings, lang))
            if audit:
                audit(path, raw, parsed, rows)
        else:
            bank = path
            if path == EBOOT:
                elf, raw = fields.executable(raw)
                slots = list(fields.elf_fields(elf, raw))
            else:
                slots = list(fields.data_fields(path, raw))
            rows = list(field_rows(bank, raw, slots, lang))
            if audit:
                audit(path, raw, slots, rows)
        if rows:
            tokens, text = {}, []
            for row in rows:
                if row["box"] in ("token", "key", "header"):
                    item = tokens.setdefault((row["box"], row["jp"]), row)
                    item.setdefault("slots", []).append(int(row["id"].rsplit(":", 1)[1], 16))
                else:
                    text.append(row)
            yield bank, list(compact(text, memory)) + list(tokens.values())


def dump(out, lang, force):
    if not force and any(out.rglob("*.json")):
        raise SystemExit(f"{out} contains JSON. Choose another --out or specify --force to reset translations.")
    reserved = {"slots", "ptr", "ref", "voice", "speaker", "codec", "length_at"}
    if not lang.isalpha() or lang in record("", 0, "", "", "jp") or lang in reserved:
        raise SystemExit("invalid target language field")
    total = unique = files = 0
    for bank, rows in banks(lang):
        p = out / (bank + ".json")
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w" if force else "x", encoding="utf-8", newline="\n") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")
        files += 1
        total += len(rows)
        unique += sum(row["status"] != "data" and "ref" not in row for row in rows)
    print(f"{files} banks, {total} rows, {unique} independent translation IDs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=SCRIPT)
    parser.add_argument("--lang", default="en")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    dump(args.out, args.lang, args.force)

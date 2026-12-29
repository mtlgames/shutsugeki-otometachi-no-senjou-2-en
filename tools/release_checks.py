"""Release-time verification commands on the actual built ISO (called by tools/release.py).

  python -X utf8 tools/release_checks.py jp_left [ISO]    leftover-Japanese audit (EBOOT via jp_left.py + all banks)
  python -X utf8 tools/release_checks.py boxes            export build/text.tsv and run the skill's boxes.py gate
  python -X utf8 tools/release_checks.py debug_off [ISO]  verify signed ~PSP EBOOT and no debug/marker code in ISO
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import batches  # noqa: E402
import build  # noqa: E402
import extract  # noqa: E402
import fields  # noqa: E402
import inject  # noqa: E402
import iso9660  # noqa: E402
import layout  # noqa: E402
import sd  # noqa: E402
import skill  # noqa: E402
import text  # noqa: E402
import test_english  # noqa: E402

BUILT = ROOT / "build" / "otometachi2_en.iso"


def read_iso_files(iso, names):
    wanted = {"/" + n for n in names}
    out = {}
    with iso.open("rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path in wanted:
                f.seek(lba * 2048)
                out[path.lstrip("/")] = f.read(size)
    if missing := wanted - {"/" + k for k in out}:
        raise SystemExit(f"{iso}: missing files {sorted(missing)}")
    return out


def load_script():
    return {r["id"]: r for path in sorted(text.SCRIPT.rglob("*.json"))
            for r in json.loads(path.read_text(encoding="utf-8"))}


def check_jp_left(iso=BUILT):
    script = load_script()
    wanted = test_english.expected(script)
    disc_map = {bank: test_english.disc_name(f"{extract.SD_PREFIX}{bank}.SD"
                                             if wanted[bank][0][0]["box"] in test_english.SCRIPT_BOXES else bank)
                for bank in wanted}
    files = read_iso_files(iso, disc_map.values())
    orig_map = {path[len(extract.SD_PREFIX):-3] if path.endswith(".SD") else path: raw
                for path, raw in extract.sources()}

    # 1. Scripts and tables read directly from BUILT
    for bank, disc_path in disc_map.items():
        if bank in (extract.EBOOT, "PARAM.SFO"):
            continue
        new = files[disc_path]
        if wanted[bank][0][0]["box"] in test_english.SCRIPT_BOXES:
            _, code, strings, _ = sd.inspect(new)
            left = [s for s in strings if batches.JAPANESE.search(code[s.pos:s.end].decode("cp932", "replace"))]
            if left:
                raise SystemExit(f"{bank}: {len(left)} Japanese strings left, first at {left[0].pos:x}")
            spans = [(s.pos, s.end) for s in strings]
            buf = code
        else:
            raw = orig_map[bank]
            for f_old, f_new in zip(
                    [x for x in fields.data_fields(bank, raw) if x.end > x.pos],
                    [x for x in fields.data_fields(bank, new) if x.end > x.pos]):
                got = extract.decode(new[f_new.pos:f_new.end], f_new.codec)
                if batches.JAPANESE.search(got):
                    row = script.get(f"{bank}:{f_old.pos:x}") or {
                        "id": f"{bank}:{f_old.pos:x}", "box": f_old.box,
                        "jp": got, "status": "data" if f_old.data else "new"}
                    if not test_english.reason(row):
                        raise SystemExit(f"{bank}:{f_old.pos:x}: unexpected Japanese {got!r}")
            spans = [(f.pos, f.end if f.limit is None else f.pos + f.limit + 1)
                     for f in fields.data_fields(bank, new)]
            buf = new
        for m in test_english.WIDE_RUN.finditer(buf):
            if not any(a <= m.start() < b for a, b in spans):
                raise SystemExit(f"{bank}:{m.start():x} {m[0].decode('cp932', 'replace')!r} outside any field")

    # 2. EBOOT.BIN from BUILT: test_english.unexplained + skill's jp_left.py on live cp932 slots
    raw_eboot = files[disc_map[extract.EBOOT]]
    old_elf, old_data = fields.executable(orig_map[extract.EBOOT])
    now_elf, _ = fields.executable(raw_eboot)
    english_at = {int(row["id"].rsplit(":", 1)[1], 16) for row, _ in wanted[extract.EBOOT]}
    original = list(fields.elf_fields(old_elf, old_data))
    stay, known_lines = {}, []
    for f in original:
        if f.pos not in english_at:
            row = script.get(f"{extract.EBOOT}:{f.pos:x}") or {
                "id": f"{extract.EBOOT}:{f.pos:x}", "box": f.box,
                "status": "data" if f.data else "new",
                "jp": extract.decode(old_data[f.pos:f.end], f.codec)}
            why = test_english.reason(row)
            if batches.JAPANESE.search(row["jp"]) and not why:
                raise SystemExit(f"EBOOT:{f.pos:x}: unexpected Japanese {row['jp']!r}")
            stay[f.pos] = row["jp"]
            if why:
                # Every justified Japanese string stays at its exact offset; record each sub-run offset in it
                off = now_elf.off(f.pos)
                end = now_elf.d.index(0, off)
                for p in range(off, end):
                    known_lines.append(f"{p:x}  # {f.pos:x} {why}")
    bad = test_english.unexplained(now_elf, stay, [f for f in original if f.pos in english_at])
    if bad:
        raise SystemExit(f"EBOOT: {len(bad)} unexplained Japanese strings: {bad[:10]}")

    # Run skill's jp_left.py over the loaded program image (excluding va=0 relocation sections past 0x2c4000)
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        elf_path = td / "eboot_loaded.bin"
        elf_path.write_bytes(now_elf.d[:0x2c4000])
        cp932_lo, cp932_hi = 0x27fd00, 0x28ee00
        refs = sorted({a for a in (set(now_elf.xrefs) | set(now_elf.ref_at.values())) if cp932_lo <= a < cp932_hi})
        slots_path = td / "slots.txt"
        slots_path.write_text("\n".join(f"{now_elf.off(a):x} {now_elf.off(a):x}" for a in refs) + "\n", encoding="utf-8")
        known_path = td / "known.txt"
        known_path.write_text("\n".join(known_lines) + "\n", encoding="utf-8")
        cmd = [sys.executable, "-X", "utf8", str(Path(skill.SCRIPTS) / "jp_left.py"),
               str(elf_path), "--sjis", "--kanji-runs", "--min", "2", "--dbcs",
               "--slots", str(slots_path), "--known", str(known_path)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise SystemExit(f"jp_left.py failed on built EBOOT:\n{r.stdout}{r.stderr}")
    print(f"jp_left ok: {len(disc_map)} banks + EBOOT ({len(refs)} live cp932 slots) clean")


def check_boxes():
    banks = build.banks()
    lines = []
    for rows in banks.values():
        for row, en in rows:
            drawn = "".join(x for box in en for x in box) if row["box"] == "dialogue" else en
            drawn = drawn.replace("\r", "").rstrip("\n").replace("\n", "\\n")
            for i, group in enumerate(layout.groups(row)):
                jp = row["jp"].replace("\r", "").rstrip("\n").replace("\n", "\\n")
                lines.append("\t".join((f"{row['id']}#{i}", group, jp.replace("\t", " "), drawn.replace("\t", " "))))
    export = ROOT / "build" / "text.tsv"
    export.parent.mkdir(parents=True, exist_ok=True)
    export.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(skill.SCRIPTS) / "boxes.py"),
                        str(export), str(ROOT / "docs" / "boxes.tsv"), "--root", str(ROOT)], cwd=ROOT)
    sys.exit(r.returncode)


def check_debug_off(iso=BUILT):
    files = read_iso_files(iso, ("PSP_GAME/SYSDIR/EBOOT.BIN", "PSP_GAME/USRDIR/DATA/SCRIPT/MAIN/MAIN.SD"))
    eboot = files["PSP_GAME/SYSDIR/EBOOT.BIN"]
    if not eboot.startswith(b"~PSP"):
        raise SystemExit("EBOOT.BIN is not ~PSP encrypted/signed (plain ELF or corrupt)")
    now_elf, _ = fields.executable(eboot)
    raw_orig = next(raw for path, raw in extract.sources() if path == extract.EBOOT)
    edits = {int(row["id"].rsplit(":", 1)[1], 16): en.encode(row.get("codec", "cp932"))
             for row, en in build.banks()[extract.EBOOT]}
    want_elf = bytes(inject.edited_elf(raw_orig, edits))
    if now_elf.d != want_elf:
        raise SystemExit("built EBOOT.BIN ELF does not match clean release inject.edited_elf() (debug patch present?)")
    main_sd = files["PSP_GAME/USRDIR/DATA/SCRIPT/MAIN/MAIN.SD"]
    if re.search(rb"\[MAIN/MAIN:[0-9a-f]+\]", main_sd):
        raise SystemExit("MAIN/MAIN.SD still contains phase-5 marker tags")
    print("debug_off ok: signed ~PSP EBOOT matches clean build, no marker/debug code")


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    cmd = argv[0]
    iso = Path(argv[1]) if len(argv) > 1 else BUILT
    if cmd == "jp_left":
        check_jp_left(iso)
    elif cmd == "boxes":
        check_boxes()
    elif cmd == "debug_off":
        check_debug_off(iso)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

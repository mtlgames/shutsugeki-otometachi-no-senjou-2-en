"""Build the English PSP image from the verified dump.

  python -X utf8 tools/build.py             -> build/otometachi2_en.iso; every live row needs English
  python -X utf8 tools/build.py --partial   rows without English stay Japanese (work in progress, never a release)
  python -X utf8 tools/build.py --no-gfx    without the redrawn textures and the opening movie
"""
import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import check_rom
import iso9660
import sd

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "rom" / "Shutsugeki Otometachi no Senjou 2.iso"
OUTPUT = ROOT / "build" / "otometachi2_en.iso"


def identity(path, data):
    """Round-trip the script containers. Retain the original signed EBOOT verbatim."""
    if path.endswith(".SD"):
        labels, _, base = sd.parse(data)
        return sd.rebuild(data, labels, data[base:])
    return data


def build(output=OUTPUT, transform=identity):
    check_rom.check()
    output.parent.mkdir(parents=True, exist_ok=True)
    iso9660.repack(ISO, output, transform)


def stray_writes(original, built, names):
    """First offset where `built` differs from `original` outside the files in `names` (data and record), or None."""
    with original.open("rb") as f:
        old = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}
    with built.open("rb") as f:
        new = list(iso9660.listing(f))
    if [p for p, *_ in new] != list(old):
        raise ValueError("the built image holds other files than the original")
    names = {"/" + n for n in names}
    if unknown := names - old.keys():
        raise ValueError(f"not on the disc: {sorted(unknown)}")
    allowed = [(16 * 2048 + 80, 16 * 2048 + 88)]  # volume size
    for path, lba, size, pos in new:
        if path in names:
            was_lba, was_size = old[path]
            # a file patched in place may have shrunk: its cleared old sectors are its own
            sectors = -(-max(size, was_size if lba == was_lba else 0) // 2048)
            allowed += [(lba * 2048, (lba + sectors) * 2048), (pos + 2, pos + 18)]
    end = built.stat().st_size
    at = 0
    with original.open("rb") as a, built.open("rb") as b:
        for start, stop in sorted(allowed) + [(end, end)]:
            while at < start:
                a.seek(at)
                b.seek(at)
                n = min(start - at, 1 << 20)
                want, got = a.read(n), b.read(n)
                want += bytes(len(got) - len(want))  # past the original's end only zeros
                if want != got:
                    return at + next((i for i, (x, y) in enumerate(zip(want, got)) if x != y), len(got))
                at += n
            at = max(at, stop)
    return None


def banks(partial=False):
    """{bank: [(row, English as the game stores it)]} of every live row."""
    import fit
    import text
    files, source = text.load()
    todo = text.entries(files, source)
    if not partial and (missing := [i for i, e in todo.items() if not e["en"]]):
        raise ValueError(f"{len(missing)} rows without English: {missing[:5]}")
    out = {}
    for path, rows in files:
        bank = path.relative_to(text.SCRIPT).as_posix()[:-5]
        for r in rows:
            en = todo[source[r["id"]]]["en"] if r["id"] in source else ""
            if not en:
                continue
            if r["box"] == "dialogue":
                en = [[line + "\n" for line in box] for box in fit.pages(en)]
            else:
                en = en.replace("\\n", "\r\n" if "\r\n" in r["jp"] else "\n")
            out.setdefault(bank, []).append((r, en))
    return out


def text_files(partial=False):
    """{disc path: bytes} of every file with English text."""
    import extract
    import inject
    todo, jobs = banks(partial), {}
    for path, raw in extract.sources():
        bank = path[len(extract.SD_PREFIX):-3] if path.endswith(".SD") else path
        if bank in todo:
            name = path if path in (extract.EBOOT, "PARAM.SFO") else "USRDIR/" + path
            jobs["PSP_GAME/" + name] = (bank, raw, todo.pop(bank))
    if todo:
        raise ValueError(f"banks not on the disc: {list(todo)}")
    with ProcessPoolExecutor(4) as pool:
        return dict(zip(jobs, pool.map(inject.insert, *zip(*jobs.values()), chunksize=8)))


def main():
    import gfx
    import movie
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--partial", action="store_true")
    ap.add_argument("--no-gfx", action="store_true")
    ap.add_argument("--output", type=Path, default=OUTPUT)
    args = ap.parse_args()
    updates = text_files(args.partial)
    art = {} if args.no_gfx else gfx.replacements() | {movie.DISC: movie.movie()}
    if both := updates.keys() & art.keys():
        raise ValueError(f"text and art in one file: {both}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(ISO, args.output, updates | art)
    if (at := stray_writes(ISO, args.output, updates | art)) is not None:
        raise SystemExit(f"the build wrote outside its files, at {at:#x}")
    with args.output.open("rb") as f:
        print(hashlib.file_digest(f, "sha1").hexdigest(), args.output, f"{len(updates)} text banks, {len(art)} art files")


if __name__ == "__main__":
    main()

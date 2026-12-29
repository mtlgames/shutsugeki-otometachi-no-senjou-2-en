"""Build the English PSP image from the verified dump.

  python -X utf8 tools/build.py             -> build/otometachi2_en.iso; every live row needs English
  python -X utf8 tools/build.py --partial   rows without English stay Japanese (work in progress, never a release)
  python -X utf8 tools/build.py --no-gfx    without the redrawn textures and the opening movie
"""
import argparse
import hashlib
import mmap
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import check_rom
import iso9660
import romdiff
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


def sectors(size):
    return -(-size // 2048)


def plan(original, updates):
    """Where the build must put every file, and every byte it must write, from the original and the new files alone.

    -> ({path: (lba, size, record offset)}, [(offset, new bytes, writer)], image size). Nothing is read from a build."""
    with original.open("rb") as f:
        files = {p: (lba, size, pos) for p, lba, size, pos in iso9660.listing(f)}
    updates = {"/" + name: data for name, data in updates.items()}
    if unknown := updates.keys() - files.keys():
        raise ValueError(f"not on the disc: {sorted(unknown)}")
    if original.stat().st_size % 2048:
        raise ValueError("the original is not whole sectors")
    end, writes = original.stat().st_size // 2048, []
    for path, data in updates.items():   # the order iso9660.patch appends in
        lba, size, pos = files[path]
        room = sectors(size)
        if sectors(len(data)) > room:    # moves to the end of the image
            lba, room, end = end, sectors(len(data)), end + sectors(len(data))
        files[path] = lba, len(data), pos
        writes += [(lba * 2048, data.ljust(room * 2048, b"\0"), path),
                   (pos + 2, iso9660.both(lba) + iso9660.both(len(data)), path + " record")]
    writes.append((16 * 2048 + 80, iso9660.both(end), "volume size"))
    last, owner = 0, None
    for lba, size, path in sorted((lba, size, p) for p, (lba, size, _) in files.items() if size):
        if lba < last and {path, owner} & updates.keys():
            raise ValueError(f"{path} overlaps {owner}")
        if lba + sectors(size) > end:
            raise ValueError(f"{path} ends past the image")
        if lba + sectors(size) > last:
            last, owner = lba + sectors(size), path
    return files, writes, end * 2048


def check_disc(original, built, updates):
    """Raise unless `built` is `original` with exactly the planned writes, and reads back as the new files."""
    files, writes, size = plan(original, updates)
    if built.stat().st_size != size:
        raise ValueError(f"the image is {built.stat().st_size} bytes, planned {size}")
    with original.open("rb") as a, built.open("rb") as b, \
            mmap.mmap(a.fileno(), 0, access=mmap.ACCESS_READ) as old, mmap.mmap(b.fileno(), 0, access=mmap.ACCESS_READ) as new:
        log = [(at, old[at:at + len(data)] + b"\xff" * max(0, at + len(data) - max(at, len(old))), data, who)
               for at, data, who in writes]
        if errors := romdiff.check(old, new, [], log)[0]:
            raise ValueError("\n".join(["the build wrote other than planned", *errors[:20]]))
        listed = {p: (lba, n, pos) for p, lba, n, pos in iso9660.listing(b)}
        if listed != files:
            raise ValueError(f"directory differs from the plan: {sorted(set(listed.items()) ^ set(files.items()))[:6]}")
        for name, data in updates.items():
            lba, n, _ = listed["/" + name]
            if new[lba * 2048:lba * 2048 + n] != data:
                raise ValueError(f"{name}: the image reads back other bytes")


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
    check_disc(ISO, args.output, updates | art)
    with args.output.open("rb") as f:
        print(hashlib.file_digest(f, "sha1").hexdigest(), args.output, f"{len(updates)} text banks, {len(art)} art files")


if __name__ == "__main__":
    main()

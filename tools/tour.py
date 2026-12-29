"""Screen tour (phase 8): the rows of tools/debug/menus.tsv on the build and on the original, and their contact sheets.

  python -X utf8 tools/tour.py shoot [jp] [NAME ...]     work/qa/shoot/{en,jp}/<name>/<shot>.png, <shot>.txt (texts drawn)
  python -X utf8 tools/tour.py sheets                    contact sheets of all shots: work/qa/tour/, work/qa/tour_jp/
  python -X utf8 tools/tour.py cover                    which texts were seen: work/qa/cover/ for the skill's textcover.py
  python -X utf8 tools/tour.py centred                  the boxes of docs/centred.tsv hold their text in the middle
  python -X utf8 tools/tour.py passed                   phase 8's check: messages, coverage, centred boxes, verdicts, boot
"""
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import warp  # noqa: E402

SHOOT = ROOT / "work" / "qa" / "shoot"
COVER = ROOT / "work" / "qa" / "cover"
BUILT = ROOT / "build" / "otometachi2_en.iso"
JOBS = 6
# On the sheets at double size: text boxes, and the slides, which the game draws small. Not rows of menus.tsv: shot by
# view.py shoot --ids tools/debug/messages.txt --out work/qa/shoot/en/messages (widest lines and plates, one of every file)
# view.py pictures --out work/qa/shoot/en/pictures
CROPS = {"messages": (0, 160, 480, 96), "pictures": (0, 0, 480, 256)}


def rows():
    out, shared = {}, {}
    for line in (ROOT / "tools/debug/menus.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        if line[:1] == "#":
            continue
        name, scene, steps = line.split("\t")
        steps = re.sub(r"\$\w+", lambda m: shared[m[0]], steps)
        if name[0] == "$":
            shared[name] = steps
        elif name[-1] == "]":
            name, _, words = name[:-1].partition("[")
            for word in words.split():
                out[name + word.replace(":", "-")] = scene.replace("*", word), steps.replace("*", word)
        else:
            out[name] = scene, steps
    return out


def one(language, name):
    from probe import probe
    out = SHOOT / language / name
    for old in [*out.glob("*.png"), *out.glob("*.txt")]:
        old.unlink()
    shutil.rmtree(out / "memstick" / "PSP" / "SAVEDATA", ignore_errors=True)    # the last run's saves
    scene, steps = rows()[name]
    probe(warp.ISO if language == "jp" else BUILT, name, scene, steps, out, trace=language == "en")


def shoot(language, names):
    todo = [n for n in rows() if not names or n in names]
    if lost := set(names) - set(todo):
        raise SystemExit(f"no row {lost}")

    def run(name):
        out = SHOOT / language / name
        out.mkdir(parents=True, exist_ok=True)
        with (out / "run.log").open("w") as log:
            code = subprocess.run([sys.executable, "-X", "utf8", __file__, "one", language, name], stdout=log, stderr=log).returncode
        print(name, "ok" if code == 0 else "FAIL: " + (out / "run.log").read_text(errors="replace").strip().splitlines()[-1], flush=True)
        return code
    with ThreadPoolExecutor(JOBS) as pool:
        return any(list(pool.map(run, todo)))


def sheets():
    """work/qa/tour/<name>_<n>.png, up to 960x820 of shots at full size, and the original's shots at the same places in
    work/qa/tour_jp."""
    from PIL import Image
    for language, folder in (("en", "tour"), ("jp", "tour_jp")):
        out = ROOT / "work" / "qa" / folder
        out.mkdir(parents=True, exist_ok=True)
        made = set()
        for source in sorted(p for p in (SHOOT / "en").iterdir() if p.is_dir()):
            shots = [SHOOT / language / source.name / p.name for p in sorted(source.glob("*.png"))]
            if not any(p.exists() for p in shots):
                continue
            steps = rows().get(source.name, ("", ""))[1]
            crop = re.match(r"crop (\d+),(\d+),(\d+),(\d+);", steps)
            x, y, w, h = map(int, crop.groups()) if crop else CROPS.get(source.name, (0, 0, 480, 272))
            cols, lines = (1, 816 // (2 * h)) if source.name in CROPS else (960 // w, 816 // h)
            for n in range(0, len(shots), cols * lines):
                part = shots[n:n + cols * lines]
                sheet = Image.new("RGB", (cols * w + 4 * (cols - 1), -(-len(part) // cols) * (h + 4) - 4), (255, 0, 255))
                for i, shot in enumerate(part):
                    if shot.exists():
                        with Image.open(shot) as im:
                            sheet.paste(im.convert("RGB").crop((x, y, x + w, y + h)), (i % cols * (w + 4), i // cols * (h + 4)))
                name = f"{source.name}_{n // (cols * lines):02d}.png"
                if source.name in CROPS:
                    sheet = sheet.resize((2 * sheet.width, 2 * sheet.height), Image.Resampling.NEAREST)
                sheet.save(out / name)
                made.add(name)
        for old in out.glob("*.png"):
            if old.name not in made:
                old.unlink()
        print(folder, len(made), "sheets")


def shown(en, texts):
    """Is `en` (as script/ has it, printf codes in place) in one of the drawn texts?"""
    import layout
    # a space may be a line break on the screen (eef68, in unit details)
    pattern = "[^\0]*?".join(re.escape(part).replace(r"\ ", r"(?: |\\n)") for part in layout.FMT.split(en))
    # whole words only; the `n` of a drawn line break (\n) is no letter before it
    start = r"(?:(?<![^\W_])|(?<=\\n))" if en[0].isalnum() else ""
    return re.search(start + pattern + (r"(?![^\W_])" if en[-1].isalnum() else ""), texts) is not None


def cover():
    """Text coverage: strings.tsv lists every English text with a number, log.txt the numbers seen on a screen: messages
    that view.py read and found right, other texts drawn in a tour scene. textcover.py compares the two."""
    import text
    import view
    import layout
    done = view.passed(view.drawing())
    messages, speakers = {}, set()
    for box, ids in view.boxes().items():
        right = view.row_text(box) in done
        if right:
            speakers.add(box[1])
        for i in ids:
            messages[i] = messages.get(i, True) and right
    drawn = "\0" + "\0".join(sorted({t for f in (SHOOT / "en").rglob("*.txt")
                                     for t in f.read_text(encoding="utf-8").splitlines()})) + "\0"
    table, log = [], []
    for _, rows in text.load()[0]:
        for r in rows:                            # a row without English repeats one that has it
            if not layout.groups(r) or not (r["en"] or r["id"] in messages):
                continue
            if r["id"] in messages:
                ok = messages[r["id"]]
            else:
                ok = r["en"] in speakers if r["box"] == "speaker" else shown(r["en"], drawn)
            table.append(f"{r['id']}\t{len(table):X}\n")
            if ok:
                log.append(f"TEXT {len(table) - 1:X}\n")
    COVER.mkdir(parents=True, exist_ok=True)
    (COVER / "strings.tsv").write_text("".join(table), encoding="utf-8", newline="\n")
    (COVER / "log.txt").write_text("".join(log), encoding="utf-8", newline="\n")
    print(f"{len(log)} of {len(table)}")


def centred():
    import inkbox
    bad = 0
    for line in (ROOT / "docs" / "centred.tsv").read_text(encoding="utf-8").splitlines():
        if line[0] != "#":
            shot, ink, rects = line.split("\t")
            print(shot)
            bad |= inkbox.check(str(SHOOT / "en" / (shot + ".png")), [tuple(map(int, r.split(","))) for r in rects.split()],
                                tol=4, diff=90, ink=tuple(map(int, ink.split(","))))
    return bad


def passed():
    """The phase 8 check. The coverage is counted again first, then its parts run side by side."""
    cover()
    parts = (["tools/debug/view.py", "check"], ["tools/tour.py", "centred"],
             ["tools/skill.py", "textcover.py", COVER, COVER / "strings.tsv", "--waive", "docs/text_unshown.tsv"],
             ["tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
             ["tools/skill.py", "emu.py", BUILT, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke",
              "--timeout", "3600"])
    running = [subprocess.Popen([sys.executable, "-X", "utf8", *map(str, p)], cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for p in parts]
    bad = 0
    for part, p in zip(parts, running):
        out = p.communicate()[0].decode("utf-8", "replace").strip()
        bad |= p.returncode != 0
        print(f"== {part[0]} {part[1]}: {'FAILED' if p.returncode else 'ok'}\n{out[-1500:]}")
    return bad


def main(argv):
    if argv == ["passed"]:
        return passed()
    if argv == ["centred"]:
        return centred()
    if argv == ["cover"]:
        return cover()
    if argv == ["sheets"]:
        return sheets()
    if argv[:1] == ["one"]:
        return one(*argv[1:])
    if argv[:1] == ["shoot"]:
        language = "jp" if argv[1:2] == ["jp"] else "en"
        return shoot(language, argv[2:] if language == "jp" else argv[1:])
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

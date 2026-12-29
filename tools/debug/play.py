"""Turn-by-turn PSP playtest driver wrapping the skill's play.py behavior with --timeout 3600.

Why this exists: the skill's play.py calls emu.py without --timeout (default 300s) and psp.py starts its clock before
acquiring a machine-wide emulator slot, so any slot wait over 5 minutes exits 124 immediately. This script passes
--timeout (default 3600), allows presses on step 0000 when starting from a savestate, and keeps the exact play.py
session format so `python -X utf8 tools/skill.py play.py SESSION --export REPORT.md` works unchanged.
"""
import argparse
import glob
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)
import sheet  # noqa: E402

_spec = importlib.util.spec_from_file_location("skill_play", os.path.join(SCRIPTS, "play.py"))
skill_play = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(skill_play)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("session")
    ap.add_argument("presses", nargs="*")
    ap.add_argument("--rom")
    ap.add_argument("--sav")
    ap.add_argument("--state")
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--wait", type=int)
    ap.add_argument("--every", type=int, default=0)
    ap.add_argument("--back", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--export", metavar="REPORT")
    ap.add_argument("--bugs", default=os.path.join("docs", "bugs.md"))
    ap.add_argument("--to")
    ap.add_argument("--route", nargs="?", const=-1, type=int, metavar="N")
    a = ap.parse_intermixed_args()
    sess = a.session

    if a.rom:
        if os.path.exists(os.path.join(sess, "rom.txt")) and skill_play.last_step(sess) >= 0:
            sys.exit(f"{sess} already has a session; use another dir or delete it")
        os.makedirs(sess, exist_ok=True)
        Path(sess, "rom.txt").write_text(os.path.abspath(a.rom), encoding="utf-8")
    rom = Path(sess, "rom.txt").read_text(encoding="utf-8").strip()
    ext = skill_play.state_ext(rom)
    n = skill_play.last_step(sess)

    if a.export:
        to = a.to or os.path.join("work", "playtest", os.path.basename(os.path.normpath(sess)))
        if os.path.abspath(to) == os.path.abspath(sess):
            to += "-bugs"
        skill_play.export(sess, rom, a.export, a.bugs, to)
        return

    if a.route is not None:
        rows = [ln.split("\t") for ln in Path(sess, "log.tsv").read_text(encoding="utf-8").splitlines()]
        print(";".join(r[2] for r in rows if a.route < 0 or int(r[0]) <= a.route))
        return

    if a.back:
        for k in range(max(n - a.back + 1, 1), n + 1):
            for f in glob.glob(os.path.join(sess, f"{k:04d}.*")):
                os.remove(f)
        n = skill_play.last_step(sess)
        log = Path(sess, "log.tsv")
        rows = log.read_text(encoding="utf-8").splitlines()
        log.write_text("".join(r + "\n" for r in rows if int(r.split("\t")[0]) <= n), encoding="utf-8", newline="\n")
        print(os.path.normpath(os.path.join(sess, f"{n:04d}.png")))
        return

    new = n + 1
    if new == 0 and not a.presses:
        r = skill_play.route([f"-*{a.wait or 600}"], 0, 0)
    elif a.presses:
        r = skill_play.route(a.presses, a.gap, 60 if a.wait is None else a.wait)
    else:
        r = f"{a.wait or 60} -"

    out = os.path.join(sess, "_run")
    shutil.rmtree(out, ignore_errors=True)
    cmd = [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"), rom, "--out", out, "--route-str", r,
           "--state-out", os.path.join(sess, f"{new:04d}.{ext}"), "--timeout", str(a.timeout)]
    if new == 0 and a.sav:
        cmd += ["--sav", a.sav]
    if new == 0:
        cmd += ["--state-in", a.state] if a.state else []
    else:
        cmd += ["--state-in", os.path.join(sess, f"{n:04d}.{ext}")]
    if ext == "ppst":
        ms = Path(sess, "memstick")
        font_dst = ms / "PSP" / "NAND" / "flash0" / "font"
        if not font_dst.exists():
            # Loading a .ppst at entry skips the game's startup unpack of its own flash0/font into memstick;
            # seed it from a cold-booted memstick (never PPSSPP's assets/flash0/font, whose jpn0.pgf differs).
            font_src = next(iter((ROOT / "work" / "qa" / "warp").glob("*/memstick/PSP/NAND/flash0/font")), None)
            if font_src and font_src.is_dir():
                shutil.copytree(font_src, font_dst)
        cmd += ["--memstick", str(ms)]
    if a.every:
        cmd += ["--shot-every", str(a.every)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        sys.exit(res.stdout + res.stderr + f"\nemu.py exit {res.returncode}; session unchanged")

    img = sheet.read_png(os.path.join(out, "final.png"))
    png = os.path.join(sess, f"{new:04d}.png")
    zoom = 2 if img[0] <= 480 else 1
    sheet.sheet([sheet.zoom(img, zoom)], 1, png)
    with open(os.path.join(sess, "log.tsv"), "a", encoding="utf-8", newline="\n") as f:
        f.write(f"{new:04d}\t{' '.join(a.presses) or 'wait'}\t{r}\n")
    if a.every:
        shots = sorted(glob.glob(os.path.join(out, "f[0-9]*.png")))
        for i in range(0, len(shots), 12):
            part = shots[i:i + 12]
            path = os.path.join(sess, f"{new:04d}.sheet{i // 12 + 1}.png")
            sheet.sheet([sheet.zoom(sheet.read_png(f), 2 if img[0] <= 320 else 1) for f in part], 3, path)
            print(os.path.normpath(path), " ".join(os.path.basename(f)[:-4] for f in part))
    print(os.path.normpath(png))


if __name__ == "__main__":
    main()

"""Show every message of the disc in the game's own box and compare each with the text it must show, letter by letter.

  python -X utf8 tools/debug/view.py font                      letters of the message box -> work/qa/read/font.npz, font.png
  python -X utf8 tools/debug/view.py widths                    letter advances from the running game -> tools/font_widths.json
  python -X utf8 tools/debug/view.py read [--jobs N]          every message of the build not yet passed; work/qa/read/b*
  python -X utf8 tools/debug/view.py block K OF                one block of `read` (what the jobs run)
  python -X utf8 tools/debug/view.py check                     exit 0 when every message of the build has passed
  python -X utf8 tools/debug/view.py shoot --ids FILE --out DIR [--iso ISO]    full frames of the messages in FILE
  python -X utf8 tools/debug/view.py pictures --out DIR [--iso ISO]            the staff cards and tutorial slides

The bytes shown are the messages of the image itself (command, speaker, lines), without the voice file and the face, put
into the running script VM. Equal messages (same speaker and lines) are shown once; `boxes` says which rows they stand
for. The message box draws its letters in black over a still background, so a frame is right when the empty box is
darkened as the letters in font.npz do, each at the place that the font's advances give. The red arrow at the end of the
third line is left out.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warp  # noqa: E402  (puts tools/ and the skill's scripts on the path)
import iso9660  # noqa: E402
import sd  # noqa: E402

ROOT = warp.ROOT
BUILT = ROOT / "build" / "otometachi2_en.iso"
OUT = ROOT / "work" / "qa" / "read"
X, ROWS = 68, (186, 206, 226)
AREA = slice(180, 250), slice(56, 470)        # y, x: where text is compared
PLATE = slice(162, 180), slice(0, 122)        # the speaker's name
ARROW = slice(233, 252), slice(437, 464)
CELL = 20, 22                                 # a letter with its overhang: 5 px left of the cell, 2 above
TOLERANCE = 40
CODE = (0x13770, 0x14d50), (0xeb000, 0xed000), (0x387c, 0x3944)  # glyph packing and drawing, the message window, stubs


def disc_messages(iso, bank):
    """[(row offset or None for a further page, command bytes, speaker, lines)] in file order."""
    _, code, strings, _ = sd.inspect(warp.script_file(bank, iso))
    found = {}
    for s in strings:
        if s.kind in ("speaker", "line"):
            found.setdefault(s.command, {"speaker": "", "line": []})
            if s.kind == "speaker":
                found[s.command]["speaker"] = code[s.pos:s.end].decode("cp932")
            else:
                found[s.command]["line"].append(code[s.pos:s.end].decode("cp932"))
    return [(code[at], f["speaker"], tuple(f["line"])) for at, f in found.items()]


def banks():
    """{bank: rows} of the script files that hold messages."""
    import text
    out = {}
    for path, rows in text.load()[0]:
        rows = [r for r in rows if r["box"] == "dialogue"]
        if rows:
            out[path.relative_to(text.SCRIPT).as_posix()[:-5]] = sorted(rows, key=text.position)
    return out


def boxes(iso=None):
    """{(opcode, speaker, lines): [row ids]} of every message on the disc. A long translation takes several boxes."""
    import text
    import fit
    iso = iso or BUILT
    english = text.english() if iso != warp.ISO else {}
    out = {}
    for bank, rows in banks().items():
        shown = disc_messages(iso, bank)
        ids = [r["id"] for r in rows for _ in (fit.pages(english[r["id"]]) if r["id"] in english else [0])]
        if len(ids) != len(shown):
            raise SystemExit(f"{bank}: {len(shown)} messages on the disc, {len(ids)} expected")
        for i, box in zip(ids, shown):
            out.setdefault(box, []).append(i)
    return out


class Viewer:
    """A new game stopped at its first message, over a still picture, that shows any list of messages."""

    def __init__(self, g):
        self.g = g
        g.new_game()
        g.go(900)
        self.end = g.u32(g.obj + 0x114) + g.u32(g.obj + 0x124)
        self.start = self.pc()
        self.empty = None

    def frame(self):
        import base64
        r = self.g.ws.call("gpu.buffer.screenshot")
        return np.asarray(Image.open(BytesIO(base64.b64decode(r["uri"].split(",")[1]))).convert("RGB"), np.int16)

    def pc(self):
        return self.g.u32(self.g.obj + 0x11c)

    def messages(self, items):
        """Yields (item, None) with the message on the screen, its letters typed as far as one more press gets them."""
        parts = [bytes([op]) + warp.message(who, lines)[1:] for op, who, lines in items]
        code = b"".join(parts) + b"%" + bytes(5)
        at = self.end - len(code) - 64
        if self.start + 0x1000 > at:
            raise RuntimeError("the block would overwrite the running script")
        for k in range(0, len(code), 0x8000):
            self.g.write(at + k, code[k:k + 0x8000])
        self.g.set_pc(at)
        for item, part in zip(items, parts):
            at += len(part)
            for _ in range(60):
                self.g.go(3, ["circle"])        # shorter presses than these get lost or count twice
                self.g.go(3)
                if self.pc() >= at:
                    break
            else:
                raise RuntimeError(f"message not read: {item}")
            if self.pc() != at:
                raise RuntimeError(f"went past {item}: {self.pc() - at:+d} bytes")
            self.g.go(8)
            self.g.go(3, ["circle"])            # finish typing
            self.g.go(3)
            yield item
            if self.pc() != at:
                raise RuntimeError(f"left early: {item}")

    def blank(self):
        """The empty box: a message of spaces."""
        for _ in self.messages([(warp.MSG, "", (" \n",))]):
            self.g.go(60)
            self.empty = self.frame()
        return self.empty


def alpha(frame, empty):
    """How much each pixel is darkened, 0-255."""
    a = 255 - 255 * (frame + 1).sum(2) / (empty + 1).sum(2)
    return np.clip(a, 0, 255)


def characters():
    return sorted({c for _, _, lines in boxes() for line in lines for c in line.rstrip("\n")} - {" "})


def make_widths():
    """The advance of every letter in font pixels, as the game gets it from the font library (sceFontGetCharInfo in 14568)
    -> tools/font_widths.json. The menus draw with the same font."""
    chars = [chr(i) for i in range(32, 127) if chr(i) != "\\"] + list("×←↑→↓─□△◇○★☆♪～")
    lines = tuple("".join(chars[i:i + 36]) + "\n" for i in range(0, len(chars), 36))
    got = {}
    with warp.Game(BUILT, OUT / "font") as g:
        v = Viewer(g)
        v.blank()
        g.write(v.end - 0x400, bytes([warp.MSG]) + warp.message("", lines)[1:] + b"%" + bytes(5))
        g.set_pc(v.end - 0x400)
        g.run.press({"circle"})
        for _ in chars:
            g.stop_at(warp.BASE + 0x14698, 600)
            got[chr(g.reg("s6"))] = g.u32(g.reg("sp") + 0x30) / 64
            g.run.press(set())
            g.stop_at(warp.BASE + 0x14850, 600)
    if set(got) != set(chars):
        raise SystemExit(f"not measured: {set(chars) - set(got)}")
    (ROOT / "tools/font_widths.json").write_text(json.dumps(got, indent=0, ensure_ascii=False) + "\n",
                                                 encoding="utf-8", newline="\n")


def places(line):
    """The x of each letter of a message line."""
    import fit
    return [X + x for x in fit.places(line)]


def make_font():
    """Each letter alone, five spaces apart. Fails unless a letter looks the same at every place it is drawn at."""
    chars = characters()
    print(len(chars), "characters:", "".join(chars))
    OUT.mkdir(parents=True, exist_ok=True)
    seen, shots = {}, []
    with warp.Game(BUILT, OUT / "font") as g:
        v = Viewer(g)
        v.blank()
        line = 6
        for shift in (0, 2):                    # every letter in two columns
            text = chars[shift * 7:] + chars[:shift * 7]
            for k in range(0, len(text), 3 * line):
                part = text[k:k + 3 * line]
                lines = tuple(" " * shift + "     ".join(part[j:j + line]) + "\n" for j in range(0, len(part), line))
                for _ in v.messages([(warp.MSG, "", lines)]):
                    g.go(120)
                    f = v.frame()
                a = alpha(f, v.empty)
                shots.append(f[176:256].astype(np.uint8))
                for n, c in enumerate(part):
                    x, y = places(lines[n // line])[shift + 6 * (n % line)] - 5, ROWS[n // line] - 2
                    if y + CELL[0] > ARROW[0].start and x + CELL[1] > ARROW[1].start:
                        continue
                    seen.setdefault(c, []).append(a[y:y + CELL[0], x:x + CELL[1]])
    worst = {c: max(np.abs(p - q[0]).max() for p in q) for c, q in seen.items()}
    print("least alike:", sorted(((round(float(d)), c) for c, d in worst.items()), reverse=True)[:8])
    if lost := set(chars) - set(seen):
        raise SystemExit(f"not measured: {lost}")
    np.savez(OUT / "font.npz", chars=np.array(chars), cells=np.array([np.mean(seen[c], 0) for c in chars]))
    sheet = np.concatenate(shots)
    Image.fromarray(sheet).resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.LANCZOS).save(OUT / "font.png")
    if max(worst.values()) > TOLERANCE:
        raise SystemExit("a letter changes with its place")


def expected(lines, font):
    light = np.ones((272, 480))
    for y, line in zip(ROWS, lines):
        for x, c in zip(places(line), line.rstrip("\n")):
            if c != " ":
                x -= 5
                light[y - 2:y - 2 + CELL[0], x:x + CELL[1]] *= 1 - font[c] / 255
    return 255 * (1 - light)


def compare(frame, empty, lines, font):
    """The largest difference between the frame and what the lines should look like, outside the arrow."""
    d = np.abs(alpha(frame, empty) - expected(lines, font))
    d[ARROW] = 0
    return int(d[AREA].max())


def load_font():
    f = np.load(OUT / "font.npz")
    return dict(zip(map(str, f["chars"]), f["cells"]))


def drawing():
    """Hash of the code that draws messages: a result stays good while it and the messages stay the same."""
    import elfx
    import inject
    from extract import EBOOT, sources
    elf, e = inject.edited_elf(next(d for p, d in sources() if p == EBOOT), {}), elfx.Elf()
    return hashlib.sha1(b"".join(bytes(elf[e.off(a):e.off(b)]) for a, b in CODE) + (OUT / "font.npz").read_bytes()).hexdigest()


def read_block(k, of):
    font, out, code = load_font(), OUT / f"b{k:02d}", drawing()
    out.mkdir(parents=True, exist_ok=True)
    done = passed(code)
    items = [b for b in list(boxes())[k::of] if row_text(b) not in done]
    if not items:
        return 0
    for old in out.glob("*.png"):
        old.unlink()
    plates, bad, t = {}, 0, time.time()
    with warp.Game(BUILT, out) as g, (out / f"log_{time.time():.0f}.tsv").open("w", encoding="utf-8", newline="\n") as log:
        log.write(f"#{code}\n")
        v = Viewer(g)
        v.blank()
        for start in range(0, len(items), 100):
            for n, (op, who, lines) in enumerate(v.messages(items[start:start + 100]), start):
                for wait in (0, 4, 10, 30, 120, 400):    # still typing (a lost press) or fading in
                    g.go(wait) if wait else None
                    f = v.frame()
                    diff = compare(f, v.empty, lines, font)
                    if diff <= TOLERANCE:
                        break
                plate = f[PLATE]
                if who not in plates:
                    g.go(30)                         # the plate slides in when the speaker changes
                    plate = plates[who] = v.frame()[PLATE]
                    Image.fromarray(plate.astype(np.uint8)).save(out / f"plate_{len(plates):03d}.png")
                off = int(np.abs(plate - plates[who]).max())
                if off > TOLERANCE:
                    g.go(30)
                    off = int(np.abs(v.frame()[PLATE] - plates[who]).max())
                ok = diff <= TOLERANCE and off <= TOLERANCE
                if not ok:
                    bad += 1
                    Image.fromarray(v.frame().astype(np.uint8)).save(out / f"bad_{n:05d}.png")
                log.write(f"{'ok' if ok else 'BAD'}\t{n}\t{diff}\t{off}\t{row_text((op, who, lines))}\n")
            log.flush()
            print(f"{min(start + 100, len(items))}/{len(items)} {bad} bad {time.time() - t:.0f}s", flush=True)
    return bad


def row_text(box):
    op, who, lines = box
    return f"{op:02x}\t{who}\t{''.join(lines)!r}"


def passed(code):
    """The messages (row_text) that were right on the screen with this drawing code."""
    out = set()
    for path in OUT.glob("b*/log_*.tsv"):
        head, *rows = path.read_text(encoding="utf-8").splitlines() or [""]
        if head == "#" + code:
            out |= {r.split("\t", 4)[4] for r in rows if r.startswith("ok\t") and r.count("\t") == 6}
    return out


def check():
    """Every message on the build's disc was shown and right."""
    done, every = passed(drawing()), boxes()
    lost = [(b, rows) for b, rows in every.items() if row_text(b) not in done]
    for (_, who, lines), rows in lost[:10]:
        print(f"not shown right: {rows[0]} {who}: {' '.join(lines)!r}")
    print(f"{len(every) - len(lost)} distinct messages shown and right, {len(lost)} not")
    return bool(lost)


def read(jobs):
    cmd = [sys.executable, "-X", "utf8", __file__, "--iso", str(BUILT), "block"]
    def run(k):
        (OUT / f"b{k:02d}").mkdir(parents=True, exist_ok=True)
        with (OUT / f"b{k:02d}" / "run.log").open("w") as log:
            return subprocess.run([*cmd, str(k), str(jobs)], stdout=log, stderr=log).returncode
    with ThreadPoolExecutor(jobs) as pool:
        codes = list(pool.map(run, range(jobs)))
    print("exit codes", codes)
    return check()


def shoot(iso, ids, out):
    """Full frames, named after the row: ID.png, further boxes ID.1.png"""
    todo = [(box, i) for box, rows in boxes(iso).items() for i in rows if i in ids]
    count = {}
    with warp.Game(iso, out) as g:
        v = Viewer(g)
        v.blank()
        for (box, i), _ in zip(todo, v.messages([b for b, _ in todo])):
            g.go(90)
            n = count[i] = count.get(i, -1) + 1
            Image.fromarray(v.frame().astype(np.uint8)).save(
                Path(out) / (i.replace("/", "_").replace(":", "_") + (f".{n}" if n else "") + ".png"))
    return bool(ids - set(count))


def pictures(iso, out):
    """Every redrawn full-screen picture (staff cards, tutorial slides) through the script's picture command."""
    import extract
    import gfx
    drawn = {Path(p).stem.upper() for p, _, _ in gfx.sources().values() if "/IMAGE/ED/" in p or "/IMAGE/EVENT/" in p}
    names = {}
    for path, raw in extract.sources():
        if path.endswith(".SD"):
            _, code, strings, _ = sd.inspect(raw)
            for s in strings:
                name = code[s.pos:s.end].decode("cp932")
                if s.kind == "op1d" and (stem := name.replace("\\", "/").split("/")[-1].split(".")[0].upper()) in drawn:
                    names.setdefault(stem, code[s.command:s.end + 1 + 30])
    with warp.Game(iso, out) as g:
        v = Viewer(g)
        # as the tutorials do: 33, picture, 03 (change over 24 frames), 33, 1c; then 0c waits
        parts = [b"\x33" + command + bytes.fromhex("030018000000331c0c00c8000000") for _, command in sorted(names.items())]
        code = b"\x14" + b"".join(parts) + b"%" + bytes(5)
        at = v.end - len(code) - 64
        g.keys("6 cross;30 -")                  # hide the message window: it covers a third of the picture
        g.write(at, code)
        g.set_pc(at)
        for _ in range(30):                     # the first press can get lost
            g.go(3, ["circle"])
            g.go(3)
            if v.pc() != at:
                break
        at += 1
        for stem, part in zip(sorted(names), parts):
            at += len(part)
            for _ in range(200):
                if v.pc() >= at:
                    break
                g.go(4)
            else:
                raise RuntimeError(f"{stem} never came up")
            g.go(60)
            g.run.shot(f"{stem}.png")
    if lost := drawn - set(names):
        print("no script shows", sorted(lost))
    print(len(names), "pictures")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["font", "widths", "read", "block", "check", "shoot", "pictures"])
    ap.add_argument("n", nargs="*", type=int)
    ap.add_argument("--jobs", type=int, default=7)
    ap.add_argument("--iso", type=Path, default=ROOT / "build" / "otometachi2_en.iso")
    ap.add_argument("--ids", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.cmd in ("pictures", "shoot"):
        a.out = a.out.resolve()
        for old in a.out.glob("*.png"):         # an old shot must not pass for one of this run
            old.unlink()
    if a.cmd == "pictures":
        return pictures(a.iso.resolve(), a.out)
    if a.cmd != "shoot":
        global BUILT                # e.g. a copy of the build, so that a rebuild can go on beside a long read
        BUILT = a.iso.resolve()
    if a.cmd == "font":
        return make_font()
    if a.cmd == "widths":
        return make_widths()
    if a.cmd == "check":
        return check()
    if a.cmd == "read":
        return read(a.jobs)
    if a.cmd == "block":
        return bool(read_block(*a.n))
    return shoot(a.iso.resolve(), set(a.ids.read_text(encoding="utf-8").split()), a.out)


if __name__ == "__main__":
    sys.exit(main())

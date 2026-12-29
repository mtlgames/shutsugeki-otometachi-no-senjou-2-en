"""The opening movie (MOVIE/OTOSEN.PMF) with its theme song credits in English.

  python -X utf8 tools/movie.py     -> work/pmf/en/OTOSEN.PMF and a check sheet, work/pmf/en/sheet.png

The six navy lines stand still from frame HOLD[0] to HOLD[1] over a moving picture; before that their letters fly in, after
it they fade. The Japanese is painted over and the English fades in at the pace of each line. Only the GOPs with changed
frames are re-encoded, each frame no bigger than the original (tools/pmf.py), so container, sound and timing stay.
The logo and the name cards (they carry the romaji names) stay. The result is kept until this file, pmf.py or the font
changes.
"""
import hashlib
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build
import iso9660
import pmf

DISC = "PSP_GAME/USRDIR/MOVIE/OTOSEN.PMF"
OUT = build.ROOT / "work/pmf/en"
FONT = build.ROOT / "fonts/LiberationSans-Bold.ttf"
W, H, SS = 480, 272, 4
SPAN = (2500, 2834)     # frames with any of the text on them
HOLD = (2580, 2800)     # all six lines at rest
BOX = (16, 104, 216, 152)   # x, y, w, h that holds every line
SIZE, LEFT = 12.5, 22
# first frame, middle row, English
LINES = [(2504, 118, "'Our Journey ~Endless World~'"), (2517, 155, "Performed by yozuca*"), (2529, 191, "Lyrics: yozuca*"),
         (2539, 209, "Music: Ken Masutani"), (2549, 227, "Arrangement: Takago Azuma"), (2559, 246, "Supervision: Yutaka Koyanagi")]
FADE = 14               # frames an English line takes to come in
FLIGHT = 26             # frames until the last Japanese letter of a line has landed
INK = np.array((64, 60, 98), np.float32)


def source():
    with open(build.ISO, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path.lstrip("/") == DISC:
                f.seek(lba * 2048)
                return f.read(size)
    raise ValueError(f"{DISC} is not on the disc")


def decode(stream):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "h264", "-i", "-", "-fps_mode", "passthrough", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], input=stream, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def lettering(text, y):
    """Opacity of one line on the whole screen."""
    page = Image.new("L", (W * SS, H * SS), 0)
    font = ImageFont.truetype(str(FONT), round(SIZE * SS))
    cap = font.getbbox("H", anchor="ls")[1]
    ImageDraw.Draw(page).text((LEFT * SS, y * SS - cap / 2), text, font=font, fill=255, anchor="ls")
    assert LEFT + font.getlength(text) / SS < BOX[0] + BOX[2], text
    return np.asarray(page).reshape(H, SS, W, SS).mean((1, 3)).astype(np.float32)[..., None] / 255


def redraw(old):
    """The frames of SPAN with English lines, from the frames of SPAN."""
    x, y, w, h = BOX
    parts = old[:, y:y + h, x:x + w]
    rest = slice(HOLD[0] - SPAN[0], HOLD[1] - SPAN[0])
    # the picture behind moves and every spot of it turns white at some time: what never does is a letter
    darkest = parts[rest].max(0).min(2)
    core = darkest < 150
    still = cv2.dilate((darkest < 228).astype(np.uint8), np.ones((3, 3), np.uint8))
    ring = (cv2.dilate(still, np.ones((3, 3), np.uint8)) > 0) & (still == 0)
    contrast = np.array([p[ring].mean() - p[core].mean() for p in parts])
    full = np.median(contrast[rest])
    letters = [(first, lettering(en, row)) for first, row, en in LINES]
    new = old.copy()
    for t, part in enumerate(parts):
        frame = SPAN[0] + t
        hole = np.zeros_like(still)
        thin = cv2.morphologyEx(part.min(2), cv2.MORPH_BLACKHAT, np.ones((9, 9), np.uint8)) > 12
        for first, row, _ in LINES:
            rows = slice(row - y - 9, row - y + 9)
            if frame >= first + FLIGHT:
                hole[rows] |= still[rows]
            elif frame >= first - 4:    # letters on their way: every thin dark stroke in the row
                hole[rows] |= cv2.dilate(thin[rows].astype(np.uint8), np.ones((5, 5), np.uint8))
        new[t, y:y + h, x:x + w] = cv2.inpaint(np.ascontiguousarray(part), hole, 3, cv2.INPAINT_TELEA)
        leave = np.clip(contrast[t] / full, 0, 1) if frame > HOLD[1] else 1
        for first, alpha in letters:
            a = alpha * leave * np.clip((frame - first) / FADE, 0, 1)
            new[t] = (new[t] * (1 - a) + INK * a).round()
    return new


def x264(rgb, qps):
    """One GOP with a set quantiser per frame, as access units without SEI."""
    zones = "/".join(f"{i},{i},q={q}" for i, q in enumerate(qps))   # x264 ignores frame 0's: -qp sets that one
    params = ("ipratio=1:keyint=infinite:scenecut=0:bframes=0:ref=1:aud=1:repeat-headers=1:slices=1:threads=1:"
              f"rc-lookahead=0:mbtree=0:aq-mode=0:weightp=0:zones={zones}")
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30000/1001",
                        "-i", "-", "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuvj420p", "-profile:v", "main",
                        "-level", "2.1", "-qp", str(qps[0]), "-x264-params", params, "-f", "h264", "-"],
                       input=rgb.tobytes(), stdout=subprocess.PIPE, check=True)
    out = []
    for au in pmf.access_units(r.stdout):
        marks = pmf.nals(au)
        ends = [s for s, _ in marks[1:]] + [len(au)]
        out.append(b"".join(au[s:e] for (s, kind), e in zip(marks, ends) if kind != 6))
    return out


def encode(rgb, limits):
    """(access units no bigger than limits, their quantisers)."""
    qps = [21] * len(rgb)
    for _ in range(40):
        aus = x264(rgb, qps)
        assert len(aus) == len(rgb)
        over = [i for i, (a, most) in enumerate(zip(aus, limits)) if len(a) > most]
        if not over:
            return aus, qps
        for i in over:
            assert qps[i] < 51, f"frame {i} of a GOP does not fit: {len(aus[i])} bytes over {limits[i]}"
            qps[i] = min(51, qps[i] + max(1, int(5 * np.log2(len(aus[i]) / limits[i]))))
    raise ValueError("no quantisers found that fit")


def movie():
    """The finished movie's bytes, built when anything it depends on has changed."""
    parts = (Path(__file__), Path(pmf.__file__), FONT)
    key = hashlib.sha1(b"".join(p.read_bytes() for p in parts)).hexdigest()
    out, stamp = OUT / "OTOSEN.PMF", OUT / "key"
    if out.exists() and stamp.exists() and stamp.read_text() == key:
        return out.read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)
    stamp.unlink(missing_ok=True)
    data = source()
    units = pmf.access_units(pmf.es(data))
    keys = [i for i, u in enumerate(units) if pmf.is_key(u)] + [len(units)]
    gops = [(a, b) for a, b in zip(keys, keys[1:]) if a < SPAN[1] and b > SPAN[0]]
    first, last = gops[0][0], gops[-1][1]
    old = decode(b"".join(units[first:last]))
    assert len(old) == last - first
    new = old.copy()
    a, b = SPAN[0] - first, SPAN[1] - first
    new[a:b] = redraw(old[a:b])
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        done = list(pool.map(lambda g: encode(new[g[0] - first:g[1] - first], [len(u) for u in units[g[0]:g[1]]]), gops))
    for (a, b), (aus, qps) in zip(gops, done):
        units[a:b] = aus
        print(f"frames {a}-{b - 1}: quantiser {min(qps)}..{max(qps)}, median {int(np.median(qps))}")
    data = pmf.swap(data, units)
    shown = decode(b"".join(units[first:last]))
    picks = [2506, 2512, 2520, 2532, 2544, 2556, 2570, 2620, 2660, 2700, 2760, 2806, 2818, 2822, 2826, 2832]
    tiles = np.stack([shown[p - first, 90:, :250] for p in picks]).reshape(4, 4, H - 90, 250, 3)
    Image.fromarray(tiles.transpose(0, 2, 1, 3, 4).reshape(4 * (H - 90), 1000, 3)).save(OUT / "sheet.png")
    out.write_bytes(data)
    stamp.write_text(key)
    return data


if __name__ == "__main__":
    print(len(movie()), "bytes ->", OUT / "OTOSEN.PMF")

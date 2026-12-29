"""English versions of the textures that carry Japanese lettering, drawn from label tables onto the disc's own images.

  python -X utf8 tools/gfx.py GROUP ...     draw gfx/<GROUP>.tsv: gfx/out/<key>.png and, beside it, <key>.jp.png
  python -X utf8 tools/gfx.py all           every group; exit 1 on a label that doesn't fit or leaks out of its rect
  python -X utf8 tools/gfx.py show KEY ...  gfx/out/<key>.jp.png only
  python -X utf8 tools/gfx.py keys          survey keys (gfx/sources.tsv) without a label yet

gfx/<GROUP>.tsv, tab-separated, # starts a comment line:
  key    texture, as in gfx/sources.tsv (disc file and offset)
  rect   x,y,w,h: the area cleared, which must hold all of the Japanese lettering
  bg     how to clear it: `clear` (transparent), `row` (blend each pixel row from the pixels just left and right of
         the rect; bars, vertical gradients), `col` (the same, from above and below), `#rrggbb[aa]` (flat),
         `from:x,y` (copy the clean area of the same size at x,y of the original), `art` (diffuse the surroundings
         into the lettering only: text over pictures), `keep` (clear nothing)
  style  a row of gfx/styles.tsv
  align  l, c or r, with t, m or b: `lm`; `cm90` reads downwards, `cm-30` climbs at 30 degrees; optionally @x,y,w,h to place the text in another box than rect
  text   English, \\n for a line break
Labels are squeezed horizontally down to the style's minimum width; past that the run fails: shorten or use a
narrower style. Styles: name, font (file in fonts/, or `pixel`: PIXEL below, fill only), size, fill, stroke width, stroke colour,
minimum xscale, tracking.
"""
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops

import build
import gim
import iso9660
import typeset

ROOT = build.ROOT
GFX = ROOT / "gfx"
OUT = GFX / "out"
typeset.FONT_DIR = str(ROOT / "fonts")


def table(path, columns):
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            cells = line.split("\t")
            if len(cells) != columns:
                raise SystemExit(f"{path.name}:{n}: {len(cells)} columns, not {columns}")
            yield cells


def colour(text):
    v = bytes.fromhex(text.lstrip("#"))
    return tuple(v) if len(v) == 4 else (*v, 255)


@cache
def styles():
    return {name: dict(font_name=font, size=int(size), fill=colour(fill), stroke=(int(sw), colour(sc)) if int(sw) else None,
                       least=float(least), tracking=float(track))
            for path in sorted(GFX.glob("*styles.tsv")) for name, font, size, fill, sw, sc, least, track in table(path, 8)}


@cache
def sources():
    return {key: (path, int(offset, 16), int(size)) for key, path, offset, size in table(GFX / "sources.tsv", 4)}


@cache
def _files():
    want = {path for path, _, _ in sources().values()}
    out = {}
    with build.ISO.open("rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path.lstrip("/") in want:
                f.seek(2048 * lba)
                out[path.lstrip("/")] = f.read(size)
    return out


def original(key):
    path, offset, size = sources()[key]
    return _files()[path][offset:offset + size]


def picture(raw):
    w, h, rows = gim.to_rgba(raw, gim.parse(raw)[0])
    return Image.frombytes("RGBA", (w, h), b"".join(bytes(r) for r in rows))


def encode(key, image):
    """The texture's bytes with the picture replaced, the same length as before."""
    raw = original(key)
    data = image.tobytes()
    pitch = image.width * 4
    # the original palette, always: untouched pixels stay exact, and the game may share or swap palettes
    out = gim.encode(raw, gim.parse(raw)[0], [data[i:i + pitch] for i in range(0, len(data), pitch)], repalette=False)
    if len(out) != len(raw):
        raise ValueError(f"{key}: size changed")
    return out


def clear(im, jp, rect, how):
    x, y, w, h = rect
    if how == "keep":
        return im
    if how == "clear":
        im.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    elif how.startswith("#"):
        im.paste(colour(how), (x, y, x + w, y + h))
    elif how.startswith("from:"):
        sx, sy = map(int, how[5:].split(","))
        im.paste(jp.crop((sx, sy, sx + w, sy + h)), (x, y))
    elif how == "art":
        im = typeset.inpaint(im, (x, y, x + w, y + h))
    elif how in ("row", "col"):
        across = how == "row"
        n = w if across else h
        for i in range(h if across else w):
            a = im.getpixel((max(x - 1, 0), y + i) if across else (x + i, max(y - 1, 0)))
            b = im.getpixel((min(x + w, im.width - 1), y + i) if across else (x + i, min(y + h, im.height - 1)))
            for j in range(n):
                t = (j + 1) / (n + 1)
                p = tuple(round(u * (1 - t) + v * t) for u, v in zip(a, b))
                im.putpixel((x + j, y + i) if across else (x + i, y + j), p)
    else:
        raise ValueError(f"unknown background {how!r}")
    return im


# capitals for the font name `pixel`: five rows each, for lettering too small for a smoothed font
PIXEL = {c: rows.split("/") for c, rows in (glyph.split(" ") for glyph in (
    "A .#./#.#/###/#.#/#.#", "C .##/#../#../#../.##", "D ##./#.#/#.#/#.#/##.", "E ###/#../##./#../###", "G .##/#../#.#/#.#/.##",
    "H #.#/#.#/###/#.#/#.#", "I #/#/#/#/#", "K #.#/#.#/##./#.#/#.#", "L #../#../#../#../###", "M #...#/##.##/#.#.#/#...#/#...#",
    "N #..#/##.#/#.##/#..#/#..#", "O ###/#.#/#.#/#.#/###", "P ##./#.#/##./#../#..", "R ##./#.#/##./#.#/#.#", "S .##/#../.#./..#/##.",
    "T ###/.#./.#./.#./.#.", "U #.#/#.#/#.#/#.#/###", "W #...#/#...#/#.#.#/##.##/#...#", "Y #.#/#.#/.#./.#./.#."))}


def pixel_label(im, box, fill, align, text):
    x, y, w, h = box
    wide = sum(len(PIXEL[c][0]) + 1 for c in text) - 1
    if wide > w or h < 5:
        raise ValueError(f"{text!r} is {wide} x 5 pixels, the box {w} x {h}")
    x += {"l": 0, "c": (w - wide) // 2, "r": w - wide}[align[0]]
    y += {"t": 0, "m": (h - 5) // 2, "b": h - 5}[align[1]]
    for c in text:
        for j, row in enumerate(PIXEL[c]):
            for i, dot in enumerate(row):
                if dot == "#":
                    im.putpixel((x + i, y + j), fill)
        x += len(PIXEL[c][0]) + 1
    return im, 1.0


def label(im, box, style, align, text):
    """Draw one label; returns the image and the squeeze it needed."""
    st = dict(styles()[style])
    least = st.pop("least")
    if st["font_name"] == "pixel":
        return pixel_label(im, box, st["fill"], align, text)
    lines = text.replace("\\n", "\n")
    font = typeset.font(st["font_name"], st["size"])
    edge = 2 * (st["stroke"][0] if st["stroke"] else 0)
    wide = max(font.getlength(s) + st["tracking"] * len(s) for s in lines.split("\n")) + edge
    squeeze = min(1.0, (box[2] - 1) / wide)
    if squeeze < least:
        raise ValueError(f"{text!r} needs a width of {wide * least:.0f}, the box has {box[2]}")
    top, bottom = font.getbbox("Hg", stroke_width=edge // 2)[1::2]
    spacing = min(0, bottom - top - 1 - sum(font.getmetrics())) if "\n" in lines else 0
    typeset.text_image(im.width, im.height, lines, xscale=squeeze, align=align[0], valign=align[1], pad=0,
                       spacing=spacing, canvas=im, box=box, **st)
    return im, squeeze


def draw(group):
    """{key: (Japanese image, English image)} of one group, and what is wrong with it."""
    images, rects, bad = {}, {}, []
    for key, rect, bg, style, align, text in table(GFX / f"{group}.tsv", 6):
        if key not in images:
            jp = picture(original(key))
            images[key] = [jp, jp.copy()]
            rects[key] = []
        jp, en = images[key]
        rect = tuple(map(int, rect.split(",")))
        align, _, box = align.partition("@")
        box = tuple(map(int, box.split(","))) if box else rect
        try:
            images[key][1] = en = clear(en, jp, rect, bg)
            if text != "-":
                x, y, w, h = box
                angle = int(align[2:] or 0)
                if angle == 90:
                    en = en.transpose(Image.Transpose.ROTATE_90)
                    en = label(en, (y, en.height - x - w, h, w), style, align, text)[0].transpose(Image.Transpose.ROTATE_270)
                elif angle:
                    tile = Image.new("RGBA", (round(w / math.cos(math.radians(angle))), h))
                    tile = label(tile, (0, 0, *tile.size), style, align, text)[0].rotate(-angle, Image.Resampling.BICUBIC, True)
                    en.alpha_composite(tile, (x + (w - tile.width) // 2, y + (h - tile.height) // 2))
                else:
                    en = label(en, box, style, align, text)[0]
                images[key][1] = en
        except ValueError as err:
            bad.append(f"{group} {key} {rect}: {err}")
        rects[key] += [rect, box]
    for key, (jp, en) in images.items():
        images[key][1] = only = jp.copy()   # what a label's soft edge leaves outside its rects is not kept
        for x, y, w, h in rects[key]:
            only.paste(en.crop((x, y, x + w, y + h)), (x, y))
        rest =ImageChops.difference(jp.convert("RGBa"), en.convert("RGBa")).point(lambda v: v if v > 8 else 0)   # rounding
        for x, y, w, h in rects[key]:
            rest.paste((0, 0, 0, 0), (x, y, x + w, y + h))
        if box := rest.getbbox(alpha_only=False):
            bad.append(f"{group} {key}: drawn outside the rects, in {box}")
        images[key].append(rects[key])
    return images, bad


def groups():
    return sorted(p.stem for p in GFX.glob("*.tsv") if not p.stem.endswith("styles") and p.stem != "sources")


def finished(group):
    """[(key, Japanese image, new texture bytes)] of one group, and what is wrong with it."""
    images, bad = draw(group)
    out = []
    for key, (jp, en, rects) in images.items():
        new = encode(key, en)
        rest = ImageChops.difference(jp.convert("RGBa"), picture(new).convert("RGBa"))   # RGBa: a clear pixel has no colour
        for x, y, w, h in rects:
            rest.paste((0, 0, 0, 0), (x, y, x + w, y + h))
        if box := rest.getbbox(alpha_only=False):
            bad.append(f"{group} {key}: the encoded texture differs outside the rects, in {box}")
        out.append((key, jp, new))
    return out, bad


def every(names):
    """finished() of each group, side by side."""
    with ProcessPoolExecutor(min(4, len(names))) as pool:
        yield from zip(names, pool.map(finished, names))


def replacements():
    """{disc path: bytes} of every file with a redrawn texture, for the build."""
    files = {}
    for _, (images, bad) in every(groups()):
        if bad:
            raise ValueError("\n".join(bad))
        for key, _, new in images:
            path, offset, size = sources()[key]
            data = files.setdefault(path, bytearray(_files()[path]))
            data[offset:offset + size] = new
    return {k: bytes(v) for k, v in files.items()}


def main(args):
    if not args:
        raise SystemExit(__doc__)
    if args == ["keys"]:
        done = {row[0] for g in groups() for row in table(GFX / f"{g}.tsv", 6)}
        print("\n".join(k for k in sources() if k not in done))
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    if args[0] == "show":
        for key in args[1:]:
            picture(original(key)).save(OUT / f"{key}.jp.png")
        return 0
    failed = []
    for group, (images, bad) in every(groups() if args == ["all"] else args):
        failed += bad
        for key, jp, new in images:
            jp.save(OUT / f"{key}.jp.png")
            picture(new).save(OUT / f"{key}.png")   # as the texture's palette stores it
        print(f"{group}: {len(images)} images" + "".join(f"\n  {b}" for b in bad))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

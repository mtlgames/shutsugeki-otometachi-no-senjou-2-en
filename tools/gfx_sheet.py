"""Contact sheet of transparent textures on a flat backdrop, with a pixel ruler, for reading and placing text.

  python -X utf8 tools/gfx_sheet.py OUT.png PNG ... [--zoom N] [--cols N] [--crop x,y,w,h] [--bg RRGGBB]
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("png", nargs="+")
    ap.add_argument("--zoom", type=int, default=1)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--crop")
    ap.add_argument("--bg", default="6080a0")
    a = ap.parse_args()
    tiles = []
    for name in a.png:
        im = Image.open(name).convert("RGBA")
        x0 = y0 = 0
        if a.crop:
            x0, y0, w, h = map(int, a.crop.split(","))
            im = im.crop((x0, y0, x0 + w, y0 + h))
        flat = Image.new("RGBA", im.size, "#" + a.bg)
        flat.alpha_composite(im)
        flat = flat.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST)
        tile = Image.new("RGB", (flat.width + 24, flat.height + 22), "black")
        tile.paste(flat, (24, 22))
        d = ImageDraw.Draw(tile)
        d.text((24, 0), Path(name).stem, fill="yellow")
        step = 50 if a.zoom == 1 else 20
        for x in range(0, im.width, step):
            d.text((24 + x * a.zoom, 11), str(x + x0), fill="white")
        for y in range(0, im.height, step):
            d.text((0, 22 + y * a.zoom), str(y + y0), fill="white")
        tiles.append(tile)
    rows = [tiles[i:i + a.cols] for i in range(0, len(tiles), a.cols)]
    sheet = Image.new("RGB", (max(sum(t.width for t in r) for r in rows), sum(max(t.height for t in r) for r in rows)))
    y = 0
    for r in rows:
        x = 0
        for t in r:
            sheet.paste(t, (x, y))
            x += t.width
        y += max(t.height for t in r)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()

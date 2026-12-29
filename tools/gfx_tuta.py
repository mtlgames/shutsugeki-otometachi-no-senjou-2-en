"""Writes gfx/tuta.tsv. gfx.py's `art` only lifts white lettering, so the outlined captions over pictures are cleared
here: mask the lettering by its rim colour, diffuse the surroundings in, and store the pixels as flat-colour runs."""
import sys
from pathlib import Path

import numpy as np

import gfx

ROOT = Path(__file__).resolve().parents[1]

rows = []


def row(key, rect, bg, style="tuta_hud", align="cm", text="-"):
    if text != "-":   # 3 px of headroom for descenders and rims, the centre unmoved
        align, _, box = align.partition("@")
        x, y, w, h = map(int, box.split(",")) if box else rect
        align += "@%d,%d,%d,%d" % (x, y - 3, w, h + 6)
    rows.append("\t".join([key, ",".join(map(str, rect)), bg, style, align, text]))


def grow(m, n):
    for i in range(n):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        if i % 2:   # every other step takes the diagonals too, for a rounder mask
            g[1:, 1:] |= m[:-1, :-1]; g[:-1, :-1] |= m[1:, 1:]; g[1:, :-1] |= m[:-1, 1:]; g[:-1, 1:] |= m[1:, :-1]
        m = g
    return m


def scrub(key, rect, kind="teal"):
    x, y, w, h = rect
    a = np.array(gfx.picture(gfx.original(key)).convert("RGB"), float)[y - 4:y + h + 4, x - 4:x + w + 4]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    white = a.min(axis=2) > 165
    if kind == "teal":
        teal = (r < 100) & (g > 120) & (b > 120) & (abs(g - b) < 50)
        mask = grow(teal, 2) | (white & grow(teal, 6))
        dim = a.max(axis=2) < 110
        mask |= dim & (b > r + 40) & grow(teal, 3)   # navy rim
    elif kind == "orange":
        mask = grow((r > 170) & (b < 130) & (r > g + 40), 3)
    elif kind == "dim":   # darkened screenshot: whatever is bright is lettering, except the red arrow
        red = (r > 150) & (g < 90) & (b < 90)
        mask = grow((a.max(axis=2) > 100) & ~red, 3) & ~grow(red, 3)
    else:   # white lettering with a blue rim
        mask = grow(white, 2)
    inside = np.zeros(mask.shape, bool)
    inside[4:-4, 4:-4] = True
    mask &= inside
    known, cur = ~mask, a.copy()
    cur[mask] = 0
    while not known.all():
        acc, n = np.zeros(a.shape), np.zeros(mask.shape)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            k, v = np.roll(known, step, axis), np.roll(cur, step, axis)
            n += k
            acc += v * k[..., None]
        new = ~known & (n > 0)
        cur[new] = acc[new] / n[new][:, None]
        known |= new
    for _ in range(12):   # relax the onion-skin edges
        avg = (np.roll(cur, 1, 0) + np.roll(cur, -1, 0) + np.roll(cur, 1, 1) + np.roll(cur, -1, 1)) / 4
        cur[mask] = avg[mask]
    for j in range(mask.shape[0]):
        i = 0
        while i < mask.shape[1]:
            if not mask[j, i]:
                i += 1
                continue
            n = 1
            while i + n < mask.shape[1] and mask[j, i + n] and abs(cur[j, i + n] - cur[j, i]).max() <= 12:
                n += 1
            colour = cur[j, i:i + n].mean(axis=0).round().astype(int)
            row(key, (x - 4 + i, y - 4 + j, n, 1), "#%02x%02x%02x" % tuple(colour))
            i += n


def caption(key, box, text, size="", align="cm"):
    row(key, box, "keep", "tuta_ring" + size, align, text)
    row(key, box, "keep", "tuta_cap" + size, align, text)


# 1257 operation area, 1261 HQ map, 1262 quick list, 1263 operation info
scrub("1257_0", (150, 120, 132, 32))
caption("1257_0", (146, 122, 136, 28), "Operation Area")
scrub("1261_0", (79, 83, 109, 36), "dim")
caption("1261_0", (80, 88, 108, 26), "HQ Map")
scrub("1262_0", (90, 113, 136, 39), "dim")
caption("1262_0", (90, 119, 134, 26), "Quick List")

rows.append("# 1258: how the game flows (the two thumbnails hold only illegible lettering, left as is)")
scrub("1258_0", (37, 16, 78, 14), "white")
row("1258_0", (30, 16, 92, 14), "keep", "tuta_title", "cm", "How the Game Flows")
for x in (44, 81, 118):
    row("1258_0", (x, 44, 15, 61), "row")
for x, text in ((33, "Action\\nPhase"), (70, "Production\\nPhase"), (107, "Enemy\\nTurn")):
    row("1258_0", (x, 48, 37, 26), "keep", "tuta_col", "cm", text)
scrub("1258_0", (51, 131, 39, 14), "orange")
row("1258_0", (49, 131, 43, 15), "keep", "tuta_turn", "cm", "1 Turn")

rows.append("# 1259: faction chart")
for rect, style, text in (
        ((173, 26, 55, 16), "blue", "Seized land"),
        ((307, 19, 46, 16), "blue", "Pro-Japan"),
        ((3, 100, 79, 17), "blue", "Stole homeland"),
        ((118, 131, 47, 16), "blue", "Cold war"),
        ((339, 112, 78, 17), "blue", "Non-aggression"),
        ((239, 192, 47, 15), "blue", "Cold war"),
        ((138, 93, 41, 15), "red", "Old foes"),
        ((299, 149, 42, 15), "red", "Old foes"),
        ((167, 158, 60, 15), "red", "One-sided foe"),
        ((99, 231, 23, 16), "red", "Ally")):
    x, y, w, h = rect
    if text == "Non-aggression":   # arrows run beside these two and the home label: copy clean map instead
        row("1259_0", (x, y, 39, h), "from:420,%d" % y)
        row("1259_0", (x + 39, y, w - 39, h), "from:420,%d" % y)
        bg = "keep"
    elif text == "One-sided foe":
        bg = "from:10,%d" % y
    elif text == "Stole homeland":
        bg = "from:%d,%d" % (x, y + 32)
    else:
        bg = "row"
    row("1259_0", rect, bg, "tuta_" + style, "cm", text)
for rect, style, text in (
        ((75, 22, 86, 18), "red_t", "USSR (defunct)"),
        ((87, 43, 61, 12), "band", "Homeland Front"),
        ((226, 57, 76, 22), "blu_t", "Imperial Japanese\\nFederation"),
        ((243, 82, 40, 12), "sage", "SAGE"),   # the Japanese slide misspells it SEGE
        ((372, 31, 89, 18), "grn_t", "UK (in exile)"),
        ((393, 52, 44, 13), "band", "Union"),
        ((358, 195, 68, 11), "band", "Whitewater"),
        ((189, 229, 61, 13), "yel", "Armtech"),
        ((321, 228, 49, 14), "pur", "J Agency")):
    im = np.array(gfx.picture(gfx.original("1259_0")).convert("RGB"))
    x, y, w, h = rect
    inside = im[y:y + h, x:x + w].reshape(-1, 3)   # the box's own fill is the commonest colour under the label
    colours, counts = np.unique(inside, axis=0, return_counts=True)
    row("1259_0", rect, "#%02x%02x%02x" % tuple(colours[counts.argmax()]), "tuta_" + style, "cm", text)

rows.append("# 1263: operation info bar")
scrub("1263_0", (40, 81, 110, 35), "dim")
caption("1263_0", (32, 86, 122, 26), "Operation Info", "2")
row("1263_0", (29, 146, 253, 8), "#ffffff", "tuta_hud", "cm@29,145,253,10",
    "Turn: 001/099    Phase: Production    War Funds: 99163    Market: 100%")

rows.append("# 1264: system menu (the rest is English already)")
row("1264_0", (200, 41, 79, 9), "from:100,41", "tuta_name", "rm@180,40,98,11", "Save the game")


def buttons(key, style):
    for y, text in ((36, "End Turn"), (54, "Automate Turn"), (73, "Deployed Units"), (91, "Check Status")):
        # hatched pills: patch from the clean ends, a whole number of stripes away
        rows_of = np.array(gfx.picture(gfx.original(key)).convert("RGB"), float)[y:y + 10]
        for x, w, lo, hi in ((128, 28, 98, 128), (156, 29, 186, 222)):
            best = min(range(lo, hi - w + 1), key=lambda s: abs(rows_of[[0, -1], s:s + w] - rows_of[[0, -1], x:x + w]).mean())
            row(key, (x, y, w, 9), f"from:{best},{y}")
        lit = key == "1266_0" and text == "Automate Turn"   # the one button not dimmed there
        row(key, (128, y, 57, 9), "keep", "tuta_btn" if lit else style,"cm@100,%d,113,11" % (y - 1), text)


def keybar(key, bg, style):
    # the button icons stay; each word is replaced after its icon
    style = style.replace("hud", "key")
    for x, w, text in ((50, 26, ": Select"), (82, 43, ": Cancel"), (132, 38, ": Info"), (177, 36, ": Menu"),
                       (229, 47, ": Quick List")):
        row(key, (x, 146, w, 8), bg, style, "lm@%d,145,%d,10" % (x, w - 2), text)


def flat(key, x, y):
    return "#%02x%02x%02x" % gfx.picture(gfx.original(key)).getpixel((x, y))[:3]


rows.append("# 1265, 1266: turn menu; 1268: unit panel")
buttons("1265_0", "tuta_btn")
keybar("1265_0", flat("1265_0", 30, 150), "tuta_hud")
buttons("1266_0", "tuta_btnd")
keybar("1266_0", flat("1266_0", 30, 150), "tuta_hudd")
keybar("1268_0", flat("1268_0", 30, 150), "tuta_hud")
row("1268_0", (76, 30, 35, 12), "row", "tuta_name", "rm@68,30,46,12", "Ri-Ria")
row("1268_0", (37, 113, 64, 10), "row", "tuta_name", "lm@37,112,100,12", "F-4 Phantom II")

rows.append("# 1267: terrain bar")
row("1267_0", (76, 146, 42, 8), flat("1267_0", 60, 150), "tuta_hud", "cm@64,145,54,10", "Plains (Road)")
row("1267_0", (119, 146, 118, 8), flat("1267_0", 260, 150), "tuta_hudd", "lm@122,145,150,10",
    "Evasion: 0%    Sight: 0/0/0/0/0")

rows.append("# 1269, 1270: command and move steps")
scrub("1269_0", (29, 16, 88, 30))
caption("1269_0", (30, 17, 90, 29), "Select the unit\\nto command", "3")
scrub("1269_0", (138, 16, 103, 27))
caption("1269_0", (131, 18, 117, 24), "Confirm Action", "2")
scrub("1269_0", (36, 132, 90, 20))
caption("1269_0", (32, 134, 100, 17), "Select its target", "3")
scrub("1270_0", (29, 41, 96, 36))
caption("1270_0", (30, 47, 96, 30), "Select the unit\\nto move", "3")
scrub("1270_0", (166, 21, 105, 27))
caption("1270_0", (163, 24, 112, 24), "Begin Moving", "2")
scrub("1270_0", (88, 88, 128, 41))
caption("1270_0", (88, 94, 134, 33), "Pick a destination to\\nconfirm the provisional move", "3")

(ROOT / "gfx" / "tuta.tsv").write_text(
    "# key	rect	bg	style	align	text\n# generated by tools/gfx_tuta.py (pixel runs lift captions off the pictures)\n"
    + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
print(len(rows), "rows")

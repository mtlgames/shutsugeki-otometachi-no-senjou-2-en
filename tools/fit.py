"""Line breaking and pixel widths for the English, shared by the batch check and the build.

Dialogue is stored as a plain paragraph. `pages` breaks it into message boxes of 3 rows x 38 columns (tools/advfont.py);
text that needs a second box becomes a second message command (sd.rewrite). A translator may force the split with
[page]. Everything else keeps its own line breaks and is measured with the PSP font's advances (view.py widths) at the
scale of its window, taken from the phase 5 shots.
"""
import json
import re
from pathlib import Path

import layout

ROOT = Path(__file__).resolve().parents[1]
WIDTH = json.loads((ROOT / "tools/font_widths.json").read_text(encoding="utf-8"))
COLUMNS, ROWS, PAGES = 38, 3, 2
PAGE = "[page]"

# group -> (marker text, its width in the shot named in docs/boxes.tsv). Groups without one use the 2/3 of the footers.
PROBE = {
    "choice": ("[GK4] The quick brown fox jumZ", 329), "gallery_title": ("[4N6] The quick broZ", 195),
    "map_title": ("[1FKY] The quick brZ", 222), "objectives": ("[1FKW] The quick brown fox jumps overZ", 327),
    "scenario": ("[1FKW] The quick brown fox jumps overZ", 327), "confirm": ("[1OQ9] The quick broZ", 235),
    "pilot": ("[1] The quick browZ", 125), "part": ("[WR] The quick brZ", 99), "unit": ("[TW] TheZ", 49),
    "weapon": ("[LY] TheZ", 58), "compatible": ("[WS] The quick brown fox jumpZ", 202),
    "part_help": ("[WT] The quick brown fox jumps overZ", 263), "detail_format": ("[WT] The quick brown fox jumps overZ", 263),
    "skill": ("[1NS] The quZ", 115), "map_marker": ("[1FDO] ThZ", 79), "reaction": ("[1P14] The quZ", 164),
    "tutorial": ("[1OTF] The quiZ", 112), "config_header": ("[1OXC] The quZ", 166),
    "config_label": ("[1OXJ] The Z", 109), "config_value": ("[1OYZ] ThZ", 90), "matrix_label": ("[1OWN] TZ", 73),
    "menu_help": ("[1P27] The quick Z", 166), "unit_type": ("[1P5F]", 45), "ability": ("[1P4Z] Z", 58),
    "army": ("[1FLO] The quZ", 99), "army_setting": ("[1P1Z]", 43), "short_name": ("[O16] TZ", 70),
    "speaker": ("Christopher", 81), "title_menu": ("[M6] TheZ", 82),
    "skill_help": ("[1NT] The quick brown fox jumps over the lazy dog. Z", 354), "stat": ("[LY] TheZ", 58),
}
BATTLE_QUOTE = 1.35  # b77fc squeezes a caption over 252px: allow a third more than the box, still readable


def advance(text):
    """Font pixels before the window's scale; a full-width glyph is 18 or less."""
    return sum(WIDTH.get(c, 18.0) for c in text)


SCALE = {g: px / advance(s) for g, (s, px) in PROBE.items()}


def limits():
    rows = (line.split("\t") for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()
            if line and line[0] != "#")
    return {r[0]: int(r[2]) * (BATTLE_QUOTE if r[0] == "battle_quote" else 1) for r in rows}


# speaker: centred on x=60, so 118px still ends before the bevel at x=124
# campaign_title: the story briefing's banner draws "Ruse Afoot!! Cover the Suez Run!" 302px wide, and ends near x=340
LIMIT = limits() | {"speaker": 118, "campaign_title": 325}
SCALE["campaign_title"] = 302 / advance("Ruse Afoot!! Cover the Suez Run!")


def px(text, group):
    """Width of a line with its printf codes already filled in (text.expand)."""
    return advance(text) * SCALE.get(group, 2 / 3)


# A message box draws a font pixel as 14/19 of a screen pixel. The game's code (tools/advfont.py) turns a letter's advance,
# in 1/64 font pixels, into 1/16 screen pixels with SIXTEENTHS / 256, and rounds the sum down.
SIXTEENTHS = 47


def places(line, widths=WIDTH):
    """Where each letter of a message line starts, in pixels from the first, and where the line ends."""
    out, x = [], 0
    for c in line:
        out.append(x >> 4)
        x += int(widths.get(c, 18.0) * 64) * SIXTEENTHS >> 8
    return [*out, x >> 4]


def wrap(text, columns=COLUMNS):
    """Greedy word wrap, but no word alone on the last row when the row above can spare one. A word longer than the row
    is an error: there is no hyphenation."""
    out = [""]
    for word in text.split():
        if len(word) > columns:
            raise ValueError(f"word over {columns} columns: {word!r}")
        joined = f"{out[-1]} {word}".strip()
        if len(joined) <= columns:
            out[-1] = joined
        else:
            out.append(word)
    if len(out) > 1 and " " not in out[-1] and out[-2].count(" ") > 1:
        above, word = out[-2].rsplit(" ", 1)
        if len(word) + 1 + len(out[-1]) <= columns:
            out[-2:] = above, f"{word} {out[-1]}"
    return out


def pages(text):
    """-> [[row, ..], ..], at most PAGES boxes of ROWS rows. Without [page], breaks after a sentence, else a clause.
    A ~ becomes the Japanese wave dash: the font has the ASCII one as high as an accent."""
    text = text.replace("~", "～")
    if PAGE in text:
        boxes = [wrap(part) for part in text.split(PAGE)]
    else:
        boxes = [wrap(text)]
        if len(boxes[0]) > ROWS:
            words = text.split()
            best = None
            for i in range(1, len(words)):
                a, b = wrap(" ".join(words[:i])), wrap(" ".join(words[i:]))
                if len(a) > ROWS or len(b) > ROWS:
                    continue
                end = words[i - 1].rstrip("\"')")
                rank = 0 if end[-1:] in ".!?～" else 1 if end[-1:] in ",;:-" else 2
                score = (rank, abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
                if best is None or score < best[0]:
                    best = score, [a, b]
            if best:
                boxes = best[1]
    if len(boxes) > PAGES or any(len(b) > ROWS for b in boxes) or any(b == [""] for b in boxes):
        raise ValueError(f"needs {[len(b) for b in boxes]} rows, the limit is {PAGES} boxes of {ROWS} x {COLUMNS}")
    if wide := [row for b in boxes for row in b if places(row)[-1] > LIMIT["dialogue"]]:
        raise ValueError(f"over {LIMIT['dialogue']:.0f} px: {wide}")
    return boxes


if __name__ == "__main__":
    assert pages("Hello.") == [["Hello."]]
    long = "This is the first sentence, which goes on for quite a while before it stops. " \
           "And this is another one that has to go into the next message box, I am afraid."
    a, b = pages(long)
    assert a[-1].endswith("stops.") and b[0].startswith("And") and " ".join(a + b) == long
    assert pages("One.[page]Two.") == [["One."], ["Two."]]
    assert pages("Ngh!? That shot... Were they aiming at me!?") == [["Ngh!? That shot... Were they aiming", "at me!?"]]
    for bad in ("x" * 39, "W" * 38,"word " * 60, "[page]Two."):
        try:
            pages(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    for g in sorted(LIMIT):
        print(f"{g:14} {LIMIT[g]:5.0f}px  scale {SCALE.get(g, 2 / 3):.2f}  ~{LIMIT[g] / SCALE.get(g, 2 / 3) / 11.3:.0f} characters")

"""Every row of the graphics survey (docs/re/graphics.md) is redrawn or marked kept, and every key in it has rows in gfx/."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_survey():
    rows = [line.split("|") for line in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("| ") and not line.startswith("| Keys")]
    assert len(rows) > 20
    drawn = {line.split("\t")[0] for f in (ROOT / "gfx").glob("*.tsv") if not f.name.endswith("styles.tsv") and f.name != "sources.tsv"
             for line in f.read_text(encoding="utf-8").splitlines()}
    sources = {line.split("\t")[0] for line in (ROOT / "gfx/sources.tsv").read_text(encoding="utf-8").splitlines()
               if line and line[0] != "#"}
    assert sources - drawn == {"1260_0", "1290_0"}   # pictures without lettering
    for cells in rows:
        status = cells[-2].strip()
        assert status.startswith(("done", "keep")), cells[1]
        if status == "done":
            assert set(re.findall(r"\d{3,4}_[0-9A-F]+", cells[1])) <= drawn, cells[1]

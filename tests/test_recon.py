"""Phase 1 facts against the dump: every script's tables parse and every label points inside its bytecode."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import iso9660  # noqa: E402
import sd  # noqa: E402


def test_script_tables():
    iso = ROOT / "rom" / "Shutsugeki Otometachi no Senjou 2.iso"
    seen = 0
    with iso.open("rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path.upper().endswith(".SD"):
                f.seek(lba * 2048)
                d = f.read(size)
                labels, _, code = sd.parse(d)
                assert all(code + off <= len(d) for _, off in labels), path
                seen += 1
    assert seen == 255

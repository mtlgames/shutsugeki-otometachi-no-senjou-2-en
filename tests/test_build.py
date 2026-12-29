"""Phase 7 gates: the build writes only inside the files it replaces, and every polish item is ruled."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import iso9660  # noqa: E402


def test_stray_writes(tmp_path, monkeypatch):
    src, dst = tmp_path / "src.iso", tmp_path / "dst.iso"
    sector, directory = 2048, 17 * 2048
    files = [("/a", 18, 3, directory), ("/b", 19, 3, directory + 64)]
    monkeypatch.setattr(iso9660, "listing", lambda f: files)
    src.write_bytes(bytes(18 * sector) + b"abc".ljust(sector, b"\0") + b"xyz".ljust(sector, b"\0"))
    image = bytearray(src.read_bytes())
    image[18 * sector:18 * sector + 3] = b"new"
    dst.write_bytes(image)
    assert build.stray_writes(src, dst, ["a"]) is None
    assert build.stray_writes(src, dst, ["b"]) == 18 * sector
    dst.write_bytes(image + b"\1")
    assert build.stray_writes(src, dst, ["a"]) == len(image)


def test_polish_ticked():
    assert "\n- [ ]" not in (ROOT / "docs" / "polish.md").read_text(encoding="utf-8")

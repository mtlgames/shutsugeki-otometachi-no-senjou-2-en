"""Phase 7 gates: the build writes exactly what was planned from the original, and every polish item is ruled."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import iso9660  # noqa: E402

SECTOR, DIRECTORY = 2048, 17 * 2048


@pytest.fixture
def disc(tmp_path, monkeypatch):
    """Files a (sector 18) and b (sector 19), and `a` replaced by the real patcher."""
    records = {"/a": DIRECTORY, "/b": DIRECTORY + 64}

    def listing(f):
        out = []
        for path, pos in records.items():
            f.seek(pos + 2)
            lba = int.from_bytes(f.read(4), "little")
            f.seek(pos + 10)
            out.append((path, lba, int.from_bytes(f.read(4), "little"), pos))
        return out

    monkeypatch.setattr(iso9660, "listing", listing)
    image = bytearray(18 * SECTOR) + b"abc".ljust(SECTOR, b"\0") + b"xyz".ljust(SECTOR, b"\0")
    for pos, lba in zip(records.values(), (18, 19)):
        image[pos + 2:pos + 18] = iso9660.both(lba) + iso9660.both(3)
    src, dst = tmp_path / "src.iso", tmp_path / "dst.iso"
    src.write_bytes(image)

    def patched(data=b"new"):
        iso9660.patch(src, dst, {"a": data})
        return src, dst

    return patched


def test_planned_build_passes(disc):
    build.check_disc(*disc(), {"a": b"new"})
    build.check_disc(*disc(b"g" * 3000), {"a": b"g" * 3000})   # grows: appended


def test_redirected_record(disc):
    """a's record points into b's sector and b is overwritten."""
    src, dst = disc()
    image = bytearray(dst.read_bytes())
    image[DIRECTORY + 2:DIRECTORY + 10] = iso9660.both(19)
    image[19 * SECTOR:19 * SECTOR + 3] = b"new"
    dst.write_bytes(image)
    with pytest.raises(ValueError, match="other than planned"):
        build.check_disc(src, dst, {"a": b"new"})


def test_truncated(disc):
    src, dst = disc()
    dst.write_bytes(dst.read_bytes()[:-SECTOR])
    with pytest.raises(ValueError, match="bytes, planned"):
        build.check_disc(src, dst, {"a": b"new"})


def test_stale_data(disc):
    with pytest.raises(ValueError, match="other than planned"):
        build.check_disc(*disc(b"new"), {"a": b"NEW"})


def test_polish_ticked():
    assert "\n- [ ]" not in (ROOT / "docs" / "polish.md").read_text(encoding="utf-8")

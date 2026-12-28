"""Rebuild from the verified dump with no edits, independent of any translation work."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import iso9660  # noqa: E402


def test_disc_identity():
    seen = set()

    def roundtrip(path, data):
        assert path not in seen, path
        seen.add(path)
        return build.identity(path, data)

    # Remove the 1.6 GB test image immediately, including on assertion failure.
    scratch = ROOT / "work"
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=scratch) as tmp:
        output = Path(tmp) / "identity.iso"
        build.build(output, roundtrip)
        assert len(seen) == 20138
        assert sum(path.endswith(".SD") for path in seen) == 255
        assert output.stat().st_size == build.ISO.stat().st_size
        with build.ISO.open("rb") as src, output.open("rb") as dst:
            while chunk := src.read(1024 * 1024):
                actual = dst.read(len(chunk))
                if actual != chunk:
                    i = next(i for i, pair in enumerate(zip(chunk, actual)) if pair[0] != pair[1])
                    raise AssertionError(f"first differing ISO byte at {src.tell() - len(chunk) + i:#x}")


def test_repack_applies_edits(tmp_path, monkeypatch):
    """A copy alone would pass the comparison. Exercise both write paths on a tiny image."""
    src, dst = tmp_path / "src.iso", tmp_path / "dst.iso"
    sector = 2048
    directory = 17 * sector
    files = [("/a", 18, 3, directory), ("/b", 19, 3, directory + 64)]
    monkeypatch.setattr(iso9660, "listing", lambda f: files)
    src.write_bytes(bytes(18 * sector) + b"abc".ljust(sector, b"\0") + b"xyz".ljust(sector, b"\0"))
    iso9660.repack(src, dst, lambda path, data: data[:1] if path == "/a" else data * 700)
    image = dst.read_bytes()
    assert image[18 * sector:19 * sector] == b"a".ljust(sector, b"\0")
    assert image[20 * sector:] == (b"xyz" * 700).ljust(2 * sector, b"\0")
    for (_, _, _, pos), lba, size in zip(files, (18, 20), (1, 2100)):
        assert image[pos + 2:pos + 18] == iso9660.both(lba) + iso9660.both(size)
    assert image[16 * sector + 80:16 * sector + 88] == iso9660.both(22)

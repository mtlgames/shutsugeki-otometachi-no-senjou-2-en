"""Build the PSP image from the verified dump. Phase 3 has no translation edits."""
import hashlib
from pathlib import Path

import check_rom
import iso9660
import sd

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "rom" / "Shutsugeki Otometachi no Senjou 2.iso"
OUTPUT = ROOT / "build" / "otometachi2_en.iso"


def identity(path, data):
    """Round-trip the script containers. Retain the original signed EBOOT verbatim."""
    if path.endswith(".SD"):
        labels, _, base = sd.parse(data)
        return sd.rebuild(data, labels, data[base:])
    return data


def build(output=OUTPUT, transform=identity):
    check_rom.check()
    output.parent.mkdir(parents=True, exist_ok=True)
    iso9660.repack(ISO, output, transform)


if __name__ == "__main__":
    build()
    with OUTPUT.open("rb") as f:
        print(hashlib.file_digest(f, "sha1").hexdigest(), OUTPUT)

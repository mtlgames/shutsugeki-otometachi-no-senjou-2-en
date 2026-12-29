"""The code stubs of tools/squeeze.py and tools/advfont.py keep to what a PSP allows, which PPSSPP does not check."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import advfont  # noqa: E402
import elfx  # noqa: E402
import squeeze  # noqa: E402


def test_stubs():
    elf = elfx.Elf()
    data = bytearray(elf.d)
    advfont.patch(elf, data)
    squeeze.patch(elf, data)


def test_branch_in_a_delay_slot_is_refused(monkeypatch):
    # as built until phase 8: two words that began in the delay slot of status_line's last branch
    elf = elfx.Elf()
    monkeypatch.setattr(squeeze, "QUADS", ((0x39ec, 112, ()),))
    with pytest.raises(ValueError, match="too close"):
        squeeze.patch(elf, bytearray(elf.d))

"""The honorific rule of the text check (docs/decisions.md D1)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


@pytest.mark.parametrize("jp, en, ok", [
    ("「乃木庄一様でしょうか？」", "Would you be Mr. Shoichi Nogi?", False),  # "you" doesn't excuse a name that is there
    ("「乃木庄一様でしょうか？」", "Would you be Shoichi Nogi-sama?", True),
    ("「牟田口氏に関する情報だ」", "I have some information about Mutaguchi.", False),
    ("「牟田口氏に関する情報だ」", "I have some information about Mutaguchi-shi.", True),
    ("「茜さんはどうする？」", "What will you do?", True),
    ("「茜さんはどうする？」", "What about it?", False),
    ("「庄一さん、ひどいですよ」", "Shoichi-saaan, you're so meeean!", True),
])
def test_honorific(jp, en, ok):
    entry = {"jp": jp, "box": "dialogue", "speaker": "x", "groups": ["dialogue"], "bytes": None}
    assert ok != any("honorific" in p for p in batches.problems(entry, en))

"""Pure parts of tools/debug/warp.py (the emulator part is proven by `warp.py regen`)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
warp = pytest.importorskip("warp")


def test_message_matches_the_games_own_bytes():
    d = (warp.SCRIPTS / "MAIN" / "MAIN.SD")
    if not d.is_file():
        pytest.skip("disc not extracted")
    d = d.read_bytes()
    line = warp.read_string("MAIN/MAIN:5cda5")
    assert line.startswith("「くっ")
    assert warp.message("庄　一", [line], 0xb1) in d


def test_scene_rows_point_at_real_labels():
    if not (warp.SCRIPTS / "MAIN" / "MAIN.SD").is_file():
        pytest.skip("disc not extracted")
    rows = list(warp.rows())
    assert rows
    for name, kind, target, *_ in rows:
        if kind == "title":
            continue
        if kind == "view":
            assert warp.read_string(target)
            continue
        script, _, label = target.partition("#") if kind == "script" else ("MAIN/MAIN", "", target)
        assert (label or "start") in dict(warp.sd.parse(warp.script_file(script))[0]), name

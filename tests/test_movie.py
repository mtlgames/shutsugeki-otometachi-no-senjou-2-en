"""tools/pmf.py puts frames back into the opening movie without touching anything else."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import movie
import pmf


def test_swap():
    data = movie.source()
    units = pmf.access_units(pmf.es(data))
    assert pmf.swap(data, units) == data
    at = next(i for i in range(movie.SPAN[0], movie.SPAN[1]) if not pmf.is_key(units[i]))
    short = units[:at] + [units[at][:-20]] + units[at + 1:]
    new = pmf.swap(data, short)
    assert len(new) == len(data) and 0 < sum(a != b for a, b in zip(new, data)) <= 20
    assert [len(u) for u in pmf.access_units(pmf.es(new))] == [len(u) for u in units]
    with pytest.raises(ValueError):
        pmf.swap(data, units[:at] + [units[at] + b"1"] + units[at + 1:])

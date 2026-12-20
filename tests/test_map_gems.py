from pathlib import Path

import pandas as pd
import pytest

import map_gems

FIXTURES = Path(__file__).parent / "fixtures" / "mapping"
SAMPLE = FIXTURES / "map_gems_sample.csv"

GLIMMERY = (0.5, 0.0, 0.0, 0.3, 0.0, 0.0, 0.2, 0.0)


@pytest.fixture
def to_gems():
    return map_gems.make_gems_mapper(map_gems.load_gems_table(SAMPLE))


def test_exact(to_gems):
    assert to_gems("glimmery") == GLIMMERY


def test_missing_returns_none(to_gems):
    assert to_gems("elegiac") is None


def test_all_zero_row_returns_none(to_gems):
    assert to_gems("humdrum") is None


def test_reason_not_read():
    table = map_gems.load_gems_table(SAMPLE)
    assert table["glimmery"] == table["glowish"]
    assert all(len(gems) == 8 for gems in table.values())


def test_series_map_and_apply(to_gems):
    ed = pd.DataFrame({"emotion": ["glimmery", "humdrum", "elegiac"]})
    muse = pd.DataFrame({"seeds": [["glowish", "humdrum"], ["glimmery"]]})

    assert ed["emotion"].map(to_gems).tolist() == [GLIMMERY, None, None]
    assert muse["seeds"].apply(lambda seeds: [to_gems(s) for s in seeds]).tolist() == [[GLIMMERY, None], [GLIMMERY]]

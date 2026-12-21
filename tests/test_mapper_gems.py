from pathlib import Path

import pandas as pd
import pytest

import mapper_gems
from common import Mapper

FIXTURES = Path(__file__).parent / "fixtures" / "mapping"
SAMPLE = FIXTURES / "lookup_gems_sample.csv"

GLIMMERY = (0.5, 0.0, 0.0, 0.3, 0.0, 0.0, 0.2, 0.0)

ED_EMOTIONS = {
    "afraid": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "angry": (0.0, 0.0, 0.0, 0.0, 0.3, 0.0, 0.7, 0.0),
    "annoyed": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "anticipating": (0.0, 0.0, 0.0, 0.0, 0.0, 0.6, 0.4, 0.0),
    "anxious": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "apprehensive": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "ashamed": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.4, 0.6),
    "caring": (0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "confident": (0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    "content": (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0),
    "devastated": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    "disappointed": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    "disgusted": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "embarrassed": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.6, 0.4),
    "excited": (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    "faithful": (0.0, 0.6, 0.0, 0.4, 0.0, 0.0, 0.0, 0.0),
    "furious": (0.0, 0.0, 0.0, 0.0, 0.4, 0.0, 0.6, 0.0),
    "grateful": (0.0, 0.7, 0.0, 0.3, 0.0, 0.0, 0.0, 0.0),
    "guilty": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.4, 0.6),
    "hopeful": (0.0, 0.0, 0.0, 0.4, 0.0, 0.6, 0.0, 0.0),
    "impressed": (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "jealous": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.5),
    "joyful": (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    "lonely": (0.0, 0.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.7),
    "nostalgic": (0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "prepared": (0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    "proud": (0.0, 0.0, 0.0, 0.0, 0.7, 0.3, 0.0, 0.0),
    "sad": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    "sentimental": (0.0, 0.4, 0.6, 0.0, 0.0, 0.0, 0.0, 0.0),
    "surprised": (0.6, 0.0, 0.0, 0.0, 0.0, 0.0, 0.4, 0.0),
    "terrified": (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "trusting": (0.0, 0.6, 0.0, 0.4, 0.0, 0.0, 0.0, 0.0),
}


@pytest.fixture
def mapper():
    return mapper_gems.GemsMapper(mapper_gems.load_gems_table(SAMPLE))


def test_exact(mapper):
    assert mapper.to_vector("glimmery") == GLIMMERY


def test_missing_returns_none(mapper):
    assert mapper.to_vector("elegiac") is None


def test_all_zero_row_returns_none(mapper):
    assert mapper.to_vector("humdrum") is None


def test_name_and_cols():
    assert mapper_gems.GemsMapper.name == "gems"
    assert mapper_gems.GemsMapper.cols == mapper_gems.GEMS_COLS


def test_mapper_is_abstract():
    with pytest.raises(TypeError):
        Mapper()


def test_reason_not_read():
    table = mapper_gems.load_gems_table(SAMPLE)
    assert table["glimmery"] == table["glowish"]
    assert all(len(gems) == 8 for gems in table.values())


def test_series_map_and_apply(mapper):
    ed = pd.DataFrame({"emotion": ["glimmery", "humdrum", "elegiac"]})
    muse = pd.DataFrame({"seeds": [["glowish", "humdrum"], ["glimmery"]]})

    assert ed["emotion"].map(mapper.to_vector).tolist() == [GLIMMERY, None, None]
    assert muse["seeds"].apply(lambda seeds: [mapper.to_vector(s) for s in seeds]).tolist() == [[GLIMMERY, None], [GLIMMERY]]


def test_real_table_valid():
    table = pd.read_csv(mapper_gems.LOOKUP_GEMS, keep_default_na=False)
    assert set(mapper_gems.GEMS_COLS) <= set(table.columns)
    assert table["term"].is_unique
    weights = table[mapper_gems.GEMS_COLS]
    assert ((weights >= 0) & (weights <= 1)).all().all()
    sums = weights.sum(axis=1)
    assert ((sums.abs() < 1e-6) | ((sums - 1).abs() < 1e-6)).all()


def test_real_table_has_ed_emotions():
    table = mapper_gems.load_gems_table(mapper_gems.LOOKUP_GEMS)
    for term, gems in ED_EMOTIONS.items():
        assert table[term] == gems, term
    assert mapper_gems.GemsMapper(table).to_vector("disgusted") is None


def test_real_table_size():
    assert len(mapper_gems.load_gems_table(mapper_gems.LOOKUP_GEMS)) == 301

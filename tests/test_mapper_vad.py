from pathlib import Path

import pandas as pd
import pytest

import mapper_vad

FIXTURES = Path(__file__).parent / "fixtures" / "mapping"
LEXICON = FIXTURES / "lookup_vad_lexicon_sample.txt"
OVERRIDES = FIXTURES / "lookup_vad_overrides_sample.csv"

SAD = (-0.8, -0.3, -0.4)
HAPPY = (0.9, 0.5, 0.4)
LAID_BACK = (0.4, -0.6, 0.1)
DRIVING = (0.2, 0.6, 0.5)
SPACE = (0.1, -0.1, 0.0)


@pytest.fixture
def mapper():
    return mapper_vad.VadMapper(mapper_vad.load_lexicon(LEXICON), mapper_vad.load_overrides(OVERRIDES))


def test_exact(mapper):
    assert mapper.to_vector("sad") == SAD


def test_hyphen_space(mapper):
    assert mapper.to_vector("laid-back") == LAID_BACK


def test_override(mapper):
    assert mapper.to_vector("spacey") == SPACE


def test_exact_beats_override(mapper):
    assert mapper.to_vector("driving") == DRIVING


def test_missing_returns_none(mapper):
    assert mapper.to_vector("elegiac") is None


def test_name_and_cols():
    assert mapper_vad.VadMapper.name == "vad"
    assert mapper_vad.VadMapper.cols == mapper_vad.VAD_COLS


def test_override_target_not_in_lexicon_raises():
    with pytest.raises(ValueError):
        mapper_vad.VadMapper(mapper_vad.load_lexicon(LEXICON), {"motoric": "motor"})


def test_load_lexicon_keeps_null_like_terms():
    lexicon = mapper_vad.load_lexicon(LEXICON)
    assert lexicon["null"] == (-0.1, -0.2, -0.3)
    assert all(isinstance(term, str) for term in lexicon)


def test_load_lexicon_reads_multi_word_terms():
    assert mapper_vad.load_lexicon(LEXICON)["laid back"] == LAID_BACK


def test_series_map_and_apply(mapper):
    ed = pd.DataFrame({"emotion": ["sad", "happy", "elegiac"]})
    muse = pd.DataFrame({"seeds": [["laid-back", "spacey"], ["driving"]]})

    assert ed["emotion"].map(mapper.to_vector).tolist() == [SAD, HAPPY, None]
    assert muse["seeds"].apply(lambda seeds: [mapper.to_vector(s) for s in seeds]).tolist() == [[LAID_BACK, SPACE], [DRIVING]]


def test_real_overrides_file():
    assert mapper_vad.load_overrides(mapper_vad.LOOKUP_VAD_OVERRIDES) == {
        "angst-ridden": "angst",
        "child-like": "childlike",
        "hymn-like": "hymn",
        "scary music": "scary",
        "consoling": "console",
        "driving": "drive",
        "flowing": "flow",
        "marching": "march",
        "swaggering": "swagger",
        "freewheeling": "freewheel",
        "funereal": "funeral",
        "spacey": "space",
        "trippy": "trip",
        "summery": "summer",
        "springlike": "spring",
        "sprawling": "sprawl",
        "understated": "understate",
        "unsettling": "unsettle",
        "anticipating": "anticipation",
    }

from pathlib import Path

import pandas as pd
import pytest

import label_lyrics
from common import Mapper

SAMPLE = Path(__file__).parent / "fixtures" / "interim" / "lyrics" / "lyrics_with_muse_seeds_sample.csv"
BASE_COLS = ["lastfm_url", "lyrics", "seeds", "n_seeds", "n_seeds_mapped"]


class FakeMapper(Mapper):
    def __init__(self, name, cols, table):
        self.name, self.cols, self.table = name, cols, table

    def to_vector(self, term):
        return self.table.get(term)


VAD = FakeMapper("vad", ["valence", "arousal", "dominance"], {"a": (1.0, 0.0, -1.0), "b": (0.0, 1.0, 0.0)})
GEMS = FakeMapper("gems", ["x", "y"], {"a": (1.0, 0.0), "b": (0.0, 1.0)})


def lyrics(*rows):
    return pd.DataFrame(rows, columns=["lastfm_url", "muse_artist", "lyrics", "seeds"])


def test_mean_vector():
    assert label_lyrics.mean_vector([(0, 1), None, (1, 0)]) == (0.5, 0.5)
    assert label_lyrics.mean_vector([None]) is None
    assert label_lyrics.mean_vector([]) is None


def test_song_gets_mean_of_mapped_seeds():
    out = label_lyrics.label_lyrics(lyrics(("u1", "m", "la", ["a", "b", "unmapped"])), GEMS)
    row = out.iloc[0]
    assert (row["x"], row["y"]) == (0.5, 0.5)
    assert (row["n_seeds"], row["n_seeds_mapped"]) == (3, 2)


def test_song_with_no_mapped_seeds_is_dropped():
    out = label_lyrics.label_lyrics(lyrics(("u1", "m", "la", ["a"]), ("u2", "m", "lb", ["unmapped"])), GEMS)
    assert out["lastfm_url"].tolist() == ["u1"]


@pytest.mark.parametrize("mapper", [VAD, GEMS], ids=["vad", "gems"])
def test_output_columns(mapper):
    out = label_lyrics.label_lyrics(lyrics(("u1", "m", "la", ["a"])), mapper)
    assert out.columns.tolist() == BASE_COLS + mapper.cols


def test_main_default_output_named_after_input(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(label_lyrics, "MAPPING", tmp_path)
    monkeypatch.setattr("sys.argv", ["label_lyrics.py", "--mapper", "gems", "--input", str(SAMPLE)])
    label_lyrics.main()

    out = pd.read_csv(tmp_path / "map_gems_lyrics_with_muse_seeds_sample.csv")
    assert out["lastfm_url"].tolist() == ["https://www.last.fm/music/x/_/a", "https://www.last.fm/music/x/_/b"]
    assert out[["peacefulness", "sadness", "joyful_activation"]].values.tolist() == [[0.5, 0.5, 0.0], [0.0, 0.0, 1.0]]
    assert out["n_seeds"].tolist() == [3, 1]
    assert out["n_seeds_mapped"].tolist() == [2, 1]
    assert "1 dropped" in capsys.readouterr().out


def test_main_output_option(tmp_path, monkeypatch):
    monkeypatch.setattr(label_lyrics, "MAPPING", tmp_path / "unused")
    monkeypatch.setattr("sys.argv", ["label_lyrics.py", "--mapper", "gems", "--input", str(SAMPLE),
                                     "--output", str(tmp_path / "x.csv")])
    label_lyrics.main()

    assert (tmp_path / "x.csv").exists()
    assert not (tmp_path / "unused").exists()

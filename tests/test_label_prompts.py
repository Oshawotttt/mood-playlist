from pathlib import Path

import pandas as pd
import pytest

import label_prompts
from common import Mapper

SAMPLE = Path(__file__).parent / "fixtures" / "interim" / "prompt" / "ed_situations_sample.csv"
BASE_COLS = ["split", "conv_id", "emotion", "situation"]


class FakeMapper(Mapper):
    def __init__(self, name, cols, table):
        self.name, self.cols, self.table = name, cols, table

    def to_vector(self, term):
        return self.table.get(term)


VAD = FakeMapper("vad", ["valence", "arousal", "dominance"], {"sad": (-0.8, -0.3, -0.4), "happy": (0.9, 0.5, 0.4)})
GEMS = FakeMapper("gems", ["x", "y"], {"sad": (0.0, 1.0), "happy": (1.0, 0.0)})


def ed(*emotions):
    return pd.DataFrame({
        "split": ["train"] * len(emotions),
        "conv_id": [f"c{i}" for i in range(len(emotions))],
        "emotion": list(emotions),
        "situation": [f"s{i}" for i in range(len(emotions))],
        "first_utterance": [f"u{i}" for i in range(len(emotions))],
    })


def test_situation_gets_its_emotion_vector():
    out = label_prompts.label_prompts(ed("sad", "happy"), VAD)
    assert out[VAD.cols].values.tolist() == [[-0.8, -0.3, -0.4], [0.9, 0.5, 0.4]]
    assert out["conv_id"].tolist() == ["c0", "c1"]


def test_situation_with_none_label_is_dropped():
    out = label_prompts.label_prompts(ed("sad", "disgusted", "happy"), GEMS)
    assert out["emotion"].tolist() == ["sad", "happy"]


@pytest.mark.parametrize("mapper", [VAD, GEMS], ids=["vad", "gems"])
def test_output_columns(mapper):
    out = label_prompts.label_prompts(ed("sad"), mapper)
    assert out.columns.tolist() == BASE_COLS + mapper.cols


def test_main_default_output_named_after_input(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(label_prompts, "MAPPING", tmp_path)
    monkeypatch.setattr("sys.argv", ["label_prompts.py", "--mapper", "gems", "--input", str(SAMPLE)])
    label_prompts.main()

    out = pd.read_csv(tmp_path / "map_gems_ed_situations_sample.csv")
    assert out["emotion"].tolist() == ["sad", "afraid", "joyful"]
    assert out[["sadness", "tension", "joyful_activation"]].values.tolist() == [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0],
                                                                               [0.0, 0.0, 1.0]]
    assert "1 dropped" in capsys.readouterr().out


def test_main_output_option(tmp_path, monkeypatch):
    monkeypatch.setattr(label_prompts, "MAPPING", tmp_path / "unused")
    monkeypatch.setattr("sys.argv", ["label_prompts.py", "--mapper", "gems", "--input", str(SAMPLE),
                                     "--output", str(tmp_path / "x.csv")])
    label_prompts.main()

    assert (tmp_path / "x.csv").exists()
    assert not (tmp_path / "unused").exists()

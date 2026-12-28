import pandas as pd
import pytest

import clean_ed
from common import RAW

ED_DIR = RAW / "empatheticdialogues"
COLUMNS = ["split", "conv_id", "emotion", "situation", "first_utterance"]


def ed(*rows):
    """Rows: (split, emotion, situation); conv_id numbers the rows in file order."""
    return pd.DataFrame([(split, f"c{i}", emotion, situation, f"utt {i}") for i, (split, emotion, situation)
                         in enumerate(rows)], columns=COLUMNS)


def situations(out):
    return list(zip(out["conv_id"], out["emotion"], out["situation"]))


def test_situations_without_a_letter_are_dropped():
    out = clean_ed.clean_situations(ed(("train", "sad", "  1 "), ("train", "sad", "2"), ("train", "sad", "Lies")))
    assert out.columns.tolist() == COLUMNS
    assert situations(out) == [("c2", "sad", "Lies")]


def test_repeats_with_one_label_keep_the_first_row():
    out = clean_ed.clean_situations(ed(
        ("train", "sad", "My dog died."), ("train", "joyful", "I won."), ("train", "sad", " My dog died. ")))
    assert situations(out) == [("c0", "sad", "My dog died."), ("c1", "joyful", "I won.")]


def test_repeats_keep_the_winning_label_and_drop_ties():
    out = clean_ed.clean_situations(ed(
        ("train", "lonely", "I was alone."),
        ("train", "terrified", "I saw a bear."),
        ("train", "sad", "I was alone."),
        ("train", "confident", "I saw a bear."),
        ("train", "sad", "I was alone."),
    ))
    assert situations(out) == [("c2", "sad", "I was alone.")]


def test_most_used_label_wins_over_two_tied_runners_up():
    rows = [("train", e, "Dark night.") for e in ["angry", "afraid", "sad", "afraid", "angry", "sad", "afraid"]]
    assert situations(clean_ed.clean_situations(ed(*rows))) == [("c1", "afraid", "Dark night.")]


def test_text_in_two_splits_drops_every_row():
    out = clean_ed.clean_situations(ed(
        ("train", "sad", "My cat died."), ("valid", "sad", "My cat died."), ("test", "joyful", "I won.")))
    assert situations(out) == [("c2", "joyful", "I won.")]


def test_lazy_situations_are_dropped_and_fragments_kept():
    out = clean_ed.clean_situations(ed(
        ("train", "sad", "C"), ("train", "sad", " I've got "), ("train", "sad", "her"), ("train", "proud", "boy")))
    assert situations(out) == [("c3", "proud", "boy")]


def test_clean_situations_prints_rows_dropped_by_each_step(capsys):
    clean_ed.clean_situations(ed(
        ("train", "sad", "1"), ("train", "sad", "C"), ("train", "sad", "A."), ("valid", "sad", "A."),
        ("train", "sad", "B."), ("train", "sad", "B."), ("train", "joyful", "Kept.")))
    printed = capsys.readouterr().out
    assert "1 rows dropped: no letter" in printed
    assert "1 rows dropped: lazy" in printed
    assert "2 rows dropped: in more than one split" in printed
    assert "1 rows dropped: repeats" in printed


@pytest.mark.skipif(not ED_DIR.exists(), reason="raw EmpatheticDialogues not downloaded")
def test_real_ed_clean_has_no_empty_repeated_or_cross_split_situation(tmp_path, monkeypatch):
    monkeypatch.setattr(clean_ed, "PROMPT_DIR", tmp_path)
    clean_ed.main()
    out = pd.read_csv(tmp_path / "ed_clean.csv", dtype=str, keep_default_na=False)
    assert out.columns.tolist() == COLUMNS
    assert out["situation"].str.contains("[A-Za-z]").all()
    assert not out["situation"].duplicated().any()
    assert (out.groupby("situation")["split"].nunique() == 1).all()
    afraid = out[out["situation"].str.startswith("I used to be afraid of the dark but now")]
    assert afraid["emotion"].tolist() == ["afraid"]
    assert not (out["situation"] == "Going roller coaster riding").any()

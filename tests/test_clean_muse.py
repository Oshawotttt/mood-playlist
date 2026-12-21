import pandas as pd
import pytest

import clean_muse
from common import MUSE_CSV, load_muse

COLUMNS = ["lastfm_url", "track", "artist", "seeds", "number_of_emotion_tags", "valence_tags", "arousal_tags",
           "dominance_tags", "mbid", "spotify_id", "genre"]


def muse(*rows):
    """Rows: (lastfm_url, track, seeds, number_of_emotion_tags, spotify_id)."""
    return pd.DataFrame(
        [(url, track, "artist", seeds, n, 5.0, 5.0, 5.0, None, sid, "rock") for url, track, seeds, n, sid in rows],
        columns=COLUMNS,
    )


def test_group_becomes_one_row_with_seed_union_and_most_tagged_row():
    raw = muse(
        ("u1", "Always Your Way", ["driving"], 1, "S1"),
        ("u2", "Always: Your Way", ["optimistic", "driving"], 6, "S1"),
        ("u3", "Always Your Way!", ["calm", "optimistic"], 2, "S1"),
    )
    out = clean_muse.dedupe_muse(raw)
    assert out.columns.tolist() == COLUMNS
    assert len(out) == 1
    row = out.iloc[0]
    assert (row["lastfm_url"], row["track"], row["number_of_emotion_tags"]) == ("u2", "Always: Your Way", 6)
    assert row["seeds"] == ["calm", "driving", "optimistic"]


def test_tie_keeps_first_row_in_file_order():
    raw = muse(
        ("u1", "First", ["a"], 3, "S1"),
        ("u2", "Second", ["b"], 3, "S1"),
    )
    out = clean_muse.dedupe_muse(raw)
    assert out["lastfm_url"].tolist() == ["u1"]
    assert out.iloc[0]["seeds"] == ["a", "b"]


def test_null_spotify_id_rows_survive_unchanged_in_raw_order():
    raw = muse(
        ("u1", "N1", ["a"], 1, None),
        ("u2", "D1", ["b"], 1, "S1"),
        ("u3", "N2", ["c"], 9, None),
        ("u4", "D2", ["d"], 5, "S1"),
        ("u5", "N3", ["e"], 2, None),
        ("u6", "Solo", ["f"], 1, "S2"),
    )
    out = clean_muse.dedupe_muse(raw)
    assert out["lastfm_url"].tolist() == ["u1", "u3", "u4", "u5", "u6"]
    nulls = out[out["spotify_id"].isna()].reset_index(drop=True)
    pd.testing.assert_frame_equal(nulls, raw[raw["spotify_id"].isna()].reset_index(drop=True))


def test_main_writes_output_readable_by_load_muse(tmp_path, monkeypatch):
    raw_csv, output = tmp_path / "muse.csv", tmp_path / "out" / "muse_clean.csv"
    muse(
        ("u1", "A", ["driving"], 1, "S1"),
        ("u2", "A:", ["optimistic"], 6, "S1"),
        ("u3", "B", ["calm"], 2, None),
    ).to_csv(raw_csv, index=False)
    monkeypatch.setattr("sys.argv", ["clean_muse.py", "--input", str(raw_csv), "--output", str(output)])
    clean_muse.main()
    out = load_muse(output)
    assert out.columns.tolist() == COLUMNS
    assert out["lastfm_url"].tolist() == ["u2", "u3"]
    assert out["seeds"].tolist() == [["driving", "optimistic"], ["calm"]]


@pytest.mark.skipif(not MUSE_CSV.exists(), reason="raw MuSe not downloaded")
def test_real_muse_has_one_row_per_spotify_id():
    out = clean_muse.dedupe_muse(load_muse(MUSE_CSV))
    assert len(out) == 90_001 - 974
    assert not out["spotify_id"].dropna().duplicated().any()
    assert not out["lastfm_url"].duplicated().any()

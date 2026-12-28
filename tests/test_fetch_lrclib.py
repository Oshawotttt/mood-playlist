import argparse

import pandas as pd

import fetch_lrclib


def test_select_songs_slices_cleaned_muse(tmp_path, monkeypatch):
    clean_csv = tmp_path / "muse_clean.csv"
    pd.DataFrame({
        "lastfm_url": ["u1", "u2", "u3"],
        "track": ["A", "B", "C"],
        "artist": ["x", "y", "z"],
        "seeds": ["['calm']", "['sad']", "['happy']"],
    }).to_csv(clean_csv, index=False)
    monkeypatch.setattr(fetch_lrclib, "MUSE_CLEAN_CSV", clean_csv)
    songs, name = fetch_lrclib.select_songs(argparse.Namespace(sample=None, all=False, start=0, end=2))
    assert songs["lastfm_url"].tolist() == ["u1", "u2"]
    assert name == "muse_all_0-2"

import ast

import pandas as pd
import pytest

import build_lyrics_with_muse_seeds as bll

URL_A, URL_B, URL_C = (f"https://www.last.fm/music/x/_/{t}" for t in "abc")


def matched(*rows):
    cols = ["lastfm_url", "artist_name", "track_name", "album_name", "has_lyrics", "n_matches", "n_agree",
            "lrclib_id", "lyrics"]
    df = pd.DataFrame(rows, columns=cols)
    df["lrclib_id"] = df["lrclib_id"].astype("Int64")
    return df


def muse(*rows):
    return pd.DataFrame(rows, columns=["lastfm_url", "track", "artist", "seeds", "genre"])


MATCHED = matched(
    (URL_A, "Eminem", "'Till I Collapse", "Rap Hay", True, 20, 19, 31738, "cause sometimes"),
    (URL_B, None, None, None, False, 0, 0, None, None),
)
MUSE = muse(
    (URL_A, "'Till I Collapse", "eminem", ["aggressive"], "rap"),
    (URL_B, "St. Anger", "Metallica", ["aggressive", "angry"], "metal"),
    (URL_C, "Unfetched", "Nobody", ["calm"], "pop"),
)


def test_combine_keeps_lyrics_rows_and_adds_both_name_sets():
    out = bll.combine(MATCHED, MUSE)
    assert out.columns.tolist() == bll.COLUMNS
    assert out["lastfm_url"].tolist() == [URL_A]
    row = out.iloc[0]
    assert (row["muse_artist"], row["muse_track"]) == ("eminem", "'Till I Collapse")
    assert (row["lrclib_artist"], row["lrclib_track"], row["lrclib_album"]) == ("Eminem", "'Till I Collapse", "Rap Hay")
    assert row["seeds"] == ["aggressive"]
    assert (row["lrclib_id"], row["n_matches"], row["n_agree"], row["lyrics"]) == (31738, 20, 19, "cause sometimes")


def test_combine_raises_when_song_missing_from_muse():
    with pytest.raises(ValueError, match="not in MuSe"):
        bll.combine(MATCHED, MUSE[MUSE["lastfm_url"] != URL_A])


def test_combine_raises_on_duplicate_muse_url():
    with pytest.raises(pd.errors.MergeError):
        bll.combine(MATCHED, pd.concat([MUSE, MUSE.iloc[[0]]]))


def test_main_reads_and_writes_given_paths(tmp_path, monkeypatch):
    lrclib, muse_csv, output = tmp_path / "lrclib.csv", tmp_path / "muse.csv", tmp_path / "out" / "lyrics_with_muse_seeds.csv"
    MATCHED.to_csv(lrclib, index=False)
    MUSE.to_csv(muse_csv, index=False)
    monkeypatch.setattr("sys.argv", ["build_lyrics_with_muse_seeds.py", "--lrclib", str(lrclib), "--muse", str(muse_csv),
                                     "--output", str(output)])
    bll.main()
    out = pd.read_csv(output, converters={"seeds": ast.literal_eval})
    assert out.columns.tolist() == bll.COLUMNS
    assert out["lastfm_url"].tolist() == [URL_A]
    assert out.loc[0, "seeds"] == ["aggressive"]

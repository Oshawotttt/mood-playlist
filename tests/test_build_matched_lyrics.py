import copy
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

import build_matched_lyrics as bml

FIXTURE = Path(__file__).parent / "fixtures" / "raw" / "lrclib" / "muse_all_sample.jsonl"
REAL_BRONZE = bml.LRCLIB_DIR / "muse_all_0-1000.jsonl"

# Real records from data/raw/lrclib/muse_all_0-1000.jsonl with lyrics dummied (see fixtures/README.md).
VOTE, SINGLE, NO_HIT, NO_MATCH = [json.loads(line) for line in FIXTURE.open(encoding="utf-8")]
ERROR = {"lastfm_url": "https://www.last.fm/music/x/_/y", "error": 500}  # as LrclibClient.to_record writes it


def with_texts(rec, *texts):
    """A real record with its matches' plainLyrics replaced, keeping every other field."""
    rec = copy.deepcopy(rec)
    rec["matches"] = [{**m, "plainLyrics": t} for m, t in zip(rec["matches"], texts)]
    return rec


def write_jsonl(path, records):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    raw, interim = tmp_path / "lrclib", tmp_path / "interim"
    raw.mkdir()
    monkeypatch.setattr(bml, "LRCLIB_DIR", raw)
    monkeypatch.setattr(bml, "LYRICS_DIR", interim)
    return raw, interim


def test_fixture_has_the_bronze_shape():
    for rec in (VOTE, SINGLE, NO_HIT, NO_MATCH):
        assert set(rec) == {"lastfm_url", "candidates", "matches"}
        assert all(set(m) == {"id", "plainLyrics"} for m in rec["matches"])
        assert all("plainLyrics" not in c for c in rec["candidates"])


@pytest.mark.parametrize("rec, expected", [
    (VOTE, True),
    (SINGLE, True),
    (NO_HIT, False),
    (NO_MATCH, False),
    (with_texts(VOTE, "", "  \n ", None), False),
])
def test_to_row_has_lyrics(rec, expected):
    assert bml.to_row(rec)["has_lyrics"] is expected


def test_detect_lang_names_english_and_french_the_same_way_each_call():
    english = "I walked down the empty street tonight and thought about everything we used to say to each other."
    french = "Je marchais dans la rue vide ce soir et je pensais à tout ce que nous nous disions autrefois."
    assert [bml.detect_lang(english) for _ in range(5)] == ["en"] * 5
    assert [bml.detect_lang(french) for _ in range(5)] == ["fr"] * 5


def test_detect_lang_is_unknown_when_langdetect_raises():
    assert bml.detect_lang("123") == "unknown"


def test_word_key_ignores_case_punctuation_and_layout():
    assert bml.word_key("Hello,\n  WORLD!") == bml.word_key("hello world")


def test_best_match_picks_majority_text_over_first_result():
    # In the real record the first upload is a minority version; 31738 is the most shared one.
    assert VOTE["matches"][0]["id"] != 31738
    assert bml.best_match(VOTE)["id"] == 31738


def test_best_match_tie_goes_to_search_order():
    rec = with_texts(VOTE, "first version", "second version")
    assert bml.best_match(rec)["id"] == VOTE["matches"][0]["id"]
    assert bml.to_row(rec)["n_agree"] == 1


def test_best_match_skips_blank_and_returns_none_without_lyrics():
    rec = with_texts(VOTE, "  ", "real")
    assert bml.best_match(rec)["id"] == VOTE["matches"][1]["id"]
    assert bml.best_match(NO_HIT) is None
    assert bml.best_match(NO_MATCH) is None


def test_to_row():
    row = bml.to_row(SINGLE)
    assert row["lastfm_url"] == SINGLE["lastfm_url"]
    assert (row["has_lyrics"], row["n_matches"], row["n_agree"], row["lrclib_id"]) == (True, 1, 1, SINGLE["matches"][0]["id"])
    assert row["lyrics"] == SINGLE["matches"][0]["plainLyrics"].strip()
    picked = next(c for c in SINGLE["candidates"] if c["id"] == row["lrclib_id"])
    assert (row["artist_name"], row["track_name"], row["album_name"]) == (
        picked["artistName"], picked["trackName"], picked["albumName"])
    assert bml.to_row(NO_MATCH) == {"lastfm_url": NO_MATCH["lastfm_url"], "artist_name": None, "track_name": None,
                                    "album_name": None, "has_lyrics": False, "n_matches": 0, "n_agree": 0,
                                    "lrclib_id": None, "lyrics": None}


def test_names_come_from_the_picked_upload_not_the_first():
    row = bml.to_row(VOTE)
    assert (row["lrclib_id"], row["artist_name"], row["track_name"], row["album_name"]) == (
        31738, "Eminem", "'Till I Collapse", "Rap Hay")


def test_load_records_reads_glob_and_later_file_wins(dirs):
    raw, _ = dirs
    write_jsonl(raw / "muse_all_0-2.jsonl", [{**ERROR, "lastfm_url": SINGLE["lastfm_url"]}, VOTE])
    write_jsonl(raw / "muse_all_2-3.jsonl", [SINGLE])
    write_jsonl(raw / "other.jsonl", [NO_HIT])
    records = bml.load_records(raw / "muse_all_*.jsonl")
    assert set(records) == {VOTE["lastfm_url"], SINGLE["lastfm_url"]}
    assert records[SINGLE["lastfm_url"]] == SINGLE


def test_load_records_raises_when_nothing_matches(dirs):
    with pytest.raises(FileNotFoundError):
        bml.load_records(dirs[0] / "nope.jsonl")


def test_main_writes_csv_and_skips_errors(dirs, monkeypatch):
    raw, interim = dirs
    shutil.copy(FIXTURE, raw / "muse_all_0-4.jsonl")
    with (raw / "muse_all_0-4.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(ERROR) + "\n")
    monkeypatch.setattr("sys.argv", ["build_matched_lyrics.py", "--input", str(raw / "muse_all_0-4.jsonl")])
    bml.main()

    out = pd.read_csv(interim / "matched_lyrics_all_0-4.csv", dtype={"lrclib_id": "Int64"})
    assert out.columns.tolist() == ["lastfm_url", "artist_name", "track_name", "album_name", "has_lyrics", "n_matches",
                                   "n_agree", "lrclib_id", "lyrics", "lang"]
    assert out["lastfm_url"].tolist() == [r["lastfm_url"] for r in (VOTE, SINGLE, NO_HIT, NO_MATCH)]
    assert out["has_lyrics"].tolist() == [True, True, False, False]
    assert out["n_matches"].tolist() == [20, 1, 0, 0]
    assert out["n_agree"].tolist() == [19, 1, 0, 0]
    assert out.loc[0, "lrclib_id"] == 31738
    assert out.loc[1, "lyrics"] == SINGLE["matches"][0]["plainLyrics"].strip()
    assert out.loc[2:, ["artist_name", "track_name", "album_name", "lrclib_id", "lyrics", "lang"]].isna().all().all()
    assert out.loc[:1, "lang"].notna().all()


@pytest.mark.skipif(not REAL_BRONZE.exists(), reason="real bronze file not fetched")
def test_real_bronze_file_builds_consistent_rows():
    records = bml.load_records(REAL_BRONZE)
    rows = pd.DataFrame([bml.to_row(r) for r in records.values() if "error" not in r])
    assert len(rows) == len(records) - sum("error" in r for r in records.values())
    assert rows["lastfm_url"].is_unique
    assert (rows["has_lyrics"] == rows["lyrics"].notna()).all()
    assert (rows["has_lyrics"] == (rows["n_matches"] > 0)).all()
    assert (rows["has_lyrics"] == (rows["n_agree"] > 0)).all()
    assert (rows["n_agree"] <= rows["n_matches"]).all()
    assert rows.loc[rows["has_lyrics"], "lyrics"].str.strip().ne("").all()
    assert (rows["has_lyrics"] == rows["track_name"].notna()).all()


def test_main_writes_to_given_output(dirs, monkeypatch, tmp_path):
    raw, _ = dirs
    shutil.copy(FIXTURE, raw / "muse_all_0-4.jsonl")
    output = tmp_path / "elsewhere" / "picked.csv"
    monkeypatch.setattr("sys.argv", ["build_matched_lyrics.py", "--input", str(raw / "muse_all_0-4.jsonl"),
                                     "--output", str(output)])
    bml.main()
    assert pd.read_csv(output)["lastfm_url"].tolist() == [r["lastfm_url"] for r in (VOTE, SINGLE, NO_HIT, NO_MATCH)]


@pytest.mark.parametrize("input_glob, name", [
    ("muse_all_*.jsonl", "matched_lyrics_all.csv"),
    ("data/raw/lrclib/muse_all_*.jsonl", "matched_lyrics_all.csv"),
    ("muse_all_0-1000.jsonl", "matched_lyrics_all_0-1000.csv"),
    ("muse_sample1000.jsonl", "matched_lyrics_sample1000.csv"),
])
def test_default_output_follows_input_name(dirs, input_glob, name):
    _, interim = dirs
    assert bml.default_output(input_glob) == interim / name

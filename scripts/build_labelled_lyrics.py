import pandas as pd

from common import INTERIM, load_muse

COLUMNS = ["lastfm_url", "muse_artist", "muse_track", "lrclib_artist", "lrclib_track", "lrclib_album",
           "lrclib_id", "n_matches", "n_agree", "lyrics", "seeds"]


def combine(matched, muse):
    """LRCLIB songs with lyrics, with their MuSe names and seeds added."""
    lyrics = matched[matched["has_lyrics"]]
    lyrics = lyrics.rename(columns={
        "artist_name": "lrclib_artist", "track_name": "lrclib_track", "album_name": "lrclib_album"})
    labels = muse[["lastfm_url", "artist", "track", "seeds"]].rename(
        columns={"artist": "muse_artist", "track": "muse_track"})
    out = lyrics.merge(labels, on="lastfm_url", how="left", validate="one_to_one", indicator=True)
    
    missing = out.loc[out["_merge"] == "left_only", "lastfm_url"]
    if len(missing):
        raise ValueError(f"{len(missing):,} LRCLIB songs not in MuSe, e.g. {missing.iloc[0]}")
    
    return out[COLUMNS]


def main():
    matched = pd.read_csv(INTERIM / "matched_lyrics.csv", dtype={"lrclib_id": "Int64"})
    out = combine(matched, load_muse())
    path = INTERIM / "labelled_lyrics.csv"
    out.to_csv(path, index=False)
    print(f"{len(out):,}/{len(matched):,} songs with lyrics, "
          f"{len(matched) - len(out):,} dropped without lyrics -> {path}")


if __name__ == "__main__":
    main()

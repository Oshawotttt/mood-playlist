import argparse
from pathlib import Path

import pandas as pd

from common import LYRICS_DIR, MUSE_CSV, load_muse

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


def parse_args():
    parser = argparse.ArgumentParser(description="Join LRCLIB lyrics with MuSe names and seeds.")
    parser.add_argument("--lrclib", type=Path, default=LYRICS_DIR / "matched_lyrics_all.csv",
                        help="output of build_matched_lyrics.py")
    parser.add_argument("--muse", type=Path, default=MUSE_CSV, help="MuSe CSV")
    parser.add_argument("--output", type=Path, default=LYRICS_DIR / "lyrics_with_muse_seeds.csv")
    return parser.parse_args()


def main():
    args = parse_args()
    matched = pd.read_csv(args.lrclib, dtype={"lrclib_id": "Int64"})
    out = combine(matched, load_muse(args.muse))
    path = args.output
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    print(f"{len(out):,}/{len(matched):,} songs with lyrics, "
          f"{len(matched) - len(out):,} dropped without lyrics -> {path}")


if __name__ == "__main__":
    main()

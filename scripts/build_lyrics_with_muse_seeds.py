import argparse
from pathlib import Path

import pandas as pd

from common import LYRICS_DIR, MUSE_CLEAN_CSV, load_muse

COLUMNS = ["lastfm_url", "muse_artist", "muse_track", "lrclib_artist", "lrclib_track", "lrclib_album",
           "lrclib_id", "n_matches", "n_agree", "lyrics", "seeds"]


def combine(matched, muse):
    """English LRCLIB songs with lyrics, with their MuSe names and seeds added."""
    lyrics = matched[matched["has_lyrics"]]
    lyrics = lyrics.rename(columns={
        "artist_name": "lrclib_artist", "track_name": "lrclib_track", "album_name": "lrclib_album"})
    labels = muse[["lastfm_url", "artist", "track", "seeds"]].rename(
        columns={"artist": "muse_artist", "track": "muse_track"})
    out = lyrics.merge(labels, on="lastfm_url", how="left", validate="one_to_one", indicator=True)

    missing = out.loc[out["_merge"] == "left_only", "lastfm_url"]
    if len(missing):
        raise ValueError(f"{len(missing):,} LRCLIB songs not in MuSe, e.g. {missing.iloc[0]}")

    return out.loc[out["lang"] == "en", COLUMNS].reset_index(drop=True)


def default_output(lrclib: Path) -> Path:
    run = lrclib.stem.removeprefix("matched_lyrics_")
    return LYRICS_DIR / f"lyrics_with_muse_seeds_{run}.csv"


def parse_args():
    parser = argparse.ArgumentParser(description="Join LRCLIB lyrics with MuSe names and seeds.")
    parser.add_argument("--lrclib", type=Path, default=LYRICS_DIR / "matched_lyrics_all.csv",
                        help="output of build_matched_lyrics.py")
    parser.add_argument("--muse", type=Path, default=MUSE_CLEAN_CSV, help="cleaned MuSe CSV (output of clean_muse.py)")
    parser.add_argument("--output", type=Path,
                        help="default: named after --lrclib, e.g. lyrics_with_muse_seeds_all.csv")
    return parser.parse_args()


def main():
    args = parse_args()
    matched = pd.read_csv(args.lrclib, dtype={"lrclib_id": "Int64"})
    out = combine(matched, load_muse(args.muse))
    path = args.output or default_output(args.lrclib)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    no_lyrics = (~matched["has_lyrics"]).sum()
    print(f"{len(out):,}/{len(matched):,} songs kept, {no_lyrics:,} dropped without lyrics, "
          f"{len(matched) - no_lyrics - len(out):,} dropped as not English -> {path}")


if __name__ == "__main__":
    main()

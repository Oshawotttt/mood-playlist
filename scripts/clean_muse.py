import argparse
from pathlib import Path

from common import MUSE_CLEAN_CSV, MUSE_CSV, load_muse


def union_seeds(kept_seeds, group_seeds):
    seeds = list(kept_seeds)
    for row_seeds in group_seeds:
        seeds += [s for s in row_seeds if s not in seeds]
    return seeds


def dedupe_muse(muse):
    """One row per spotify_id: seeds are the group's union, other columns come from the row with the most
    number_of_emotion_tags (ties: first in file order). Rows without a spotify_id are never merged."""
    muse = muse.reset_index(drop=True)
    has_id = muse[muse["spotify_id"].notna()]
    # idxmax returns the first maximum, which gives the file-order tie rule.
    kept_index = has_id.groupby("spotify_id", sort=False)["number_of_emotion_tags"].idxmax()
    group_seeds = has_id.groupby("spotify_id", sort=False)["seeds"].agg(list)
    out = muse.copy()
    for spotify_id, kept in kept_index.items():
        out.at[kept, "seeds"] = union_seeds(muse.at[kept, "seeds"], group_seeds[spotify_id])
    keep = muse["spotify_id"].isna() | muse.index.isin(kept_index.values)
    return out[keep].reset_index(drop=True)


def parse_args():
    parser = argparse.ArgumentParser(description="De-duplicate MuSe by spotify_id.")
    parser.add_argument("--muse", type=Path, default=MUSE_CSV, metavar="PATH")
    parser.add_argument("--output", type=Path, default=MUSE_CLEAN_CSV, metavar="PATH")
    return parser.parse_args()


def main():
    args = parse_args()
    muse = load_muse(args.muse)
    clean = dedupe_muse(muse)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(args.output, index=False)
    print(f"{len(muse):,} rows -> {len(clean):,} rows ({len(muse) - len(clean):,} duplicates merged) -> {args.output}")


if __name__ == "__main__":
    main()

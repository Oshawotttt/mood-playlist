import argparse
import ast
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from common import LYRICS_DIR, MAPPING, Mapper
from map_gems import GemsMapper, load_gems_table
from map_vad import VadMapper, load_lexicon, load_overrides

BASE_COLS = ["lastfm_url", "lyrics", "seeds", "n_seeds", "n_seeds_mapped"]


def mean_vector(vectors: Iterable[tuple[float, ...] | None]) -> tuple[float, ...] | None:
    mapped = [v for v in vectors if v is not None]
    if not mapped:
        return None
    return tuple(sum(xs) / len(mapped) for xs in zip(*mapped))


def label_lyrics(lyrics: pd.DataFrame, mapper: Mapper) -> pd.DataFrame:
    seed_vectors = lyrics["seeds"].apply(lambda seeds: [mapper.to_vector(s) for s in seeds])
    out = lyrics.assign(
        n_seeds=lyrics["seeds"].str.len(),
        n_seeds_mapped=seed_vectors.apply(lambda vs: sum(v is not None for v in vs)),
        label=seed_vectors.apply(mean_vector),
    )
    out = out[out["label"].notna()].reset_index(drop=True)
    labels = pd.DataFrame(out["label"].tolist(), columns=mapper.cols, dtype=float)
    return pd.concat([out[BASE_COLS], labels], axis=1)


def parse_args():
    parser = argparse.ArgumentParser(description="Label each song with the mean vector of its MuSe seeds.")
    parser.add_argument("--mapper", choices=["vad", "gems"], required=True)
    parser.add_argument("--input", type=Path, default=LYRICS_DIR / "lyrics_with_muse_seeds.csv",
                        help="output of build_lyrics_with_muse_seeds.py")
    parser.add_argument("--output", type=Path, help="default: data/mapping/map_<mapper>_<input stem>.csv")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.mapper == "vad":
        mapper = VadMapper(load_lexicon(), load_overrides())
    else:
        mapper = GemsMapper(load_gems_table())

    lyrics = pd.read_csv(args.input)
    lyrics["seeds"] = lyrics["seeds"].apply(ast.literal_eval)
    out = label_lyrics(lyrics, mapper)

    path = args.output or MAPPING / f"map_{mapper.name}_{args.input.stem}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    print(f"{len(out):,}/{len(lyrics):,} songs labelled, "
          f"{len(lyrics) - len(out):,} dropped with no mapped seed -> {path}")


if __name__ == "__main__":
    main()

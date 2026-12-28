import argparse
from pathlib import Path

import pandas as pd

from common import MAPPING, PROMPT_DIR, Mapper
from mappers import MAPPERS, load_mapper

BASE_COLS = ["split", "conv_id", "emotion", "situation"]


def label_prompts(ed: pd.DataFrame, mapper: Mapper) -> pd.DataFrame:
    out = ed.assign(label=ed["emotion"].map(mapper.to_vector))
    out = out[out["label"].notna()].reset_index(drop=True)
    labels = pd.DataFrame(out["label"].tolist(), columns=mapper.cols, dtype=float)
    return pd.concat([out[BASE_COLS], labels], axis=1)


def parse_args():
    parser = argparse.ArgumentParser(description="Label each ED situation with its emotion's vector.")
    parser.add_argument("--mapper", choices=MAPPERS, required=True)
    parser.add_argument("--input", type=Path, default=PROMPT_DIR / "ed_clean.csv",
                        help="output of clean_ed.py")
    parser.add_argument("--output", type=Path, help="default: data/mapping/map_<mapper>_<input stem>.csv")
    return parser.parse_args()


def main():
    args = parse_args()
    mapper = load_mapper(args.mapper)

    ed = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    out = label_prompts(ed, mapper)

    path = args.output or MAPPING / f"map_{mapper.name}_{args.input.stem}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    print(f"{len(out):,}/{len(ed):,} situations labelled, "
          f"{len(ed) - len(out):,} dropped with no mapped emotion -> {path}")


if __name__ == "__main__":
    main()

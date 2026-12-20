import csv

import pandas as pd

from common import PROMPT_DIR, RAW

ED_COLS = ["conv_id", "utterance_idx", "context", "prompt", "speaker_idx", "utterance", "selfeval", "tags"]
ED_SPLITS = ["train", "valid", "test"]


def load_ed_utterances():
    def read_split(split):
        return pd.read_csv(RAW / "empatheticdialogues" / f"{split}.csv", names=ED_COLS, header=0,
                           usecols=range(8), quoting=csv.QUOTE_NONE, dtype=str, keep_default_na=False
                           ).assign(split=split)

    utt = pd.concat([read_split(s) for s in ED_SPLITS], ignore_index=True)
    utt["utterance_idx"] = utt["utterance_idx"].astype(int)
    for col in ["prompt", "utterance"]:
        utt[col] = utt[col].str.replace("_comma_", ",", regex=False)
    return utt


def load_ed_situations(utt=None):
    utt = load_ed_utterances() if utt is None else utt
    return (utt.loc[utt.groupby("conv_id")["utterance_idx"].idxmin()]
               .sort_index()
               .rename(columns={"context": "emotion", "prompt": "situation", "utterance": "first_utterance"})
               [["split", "conv_id", "emotion", "situation", "first_utterance"]]
               .reset_index(drop=True))


def main():
    ed = load_ed_situations()
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    out = PROMPT_DIR / "ed_situations.csv"
    ed.to_csv(out, index=False)
    print(f"wrote {len(ed):,} situations to {out}")


if __name__ == "__main__":
    main()

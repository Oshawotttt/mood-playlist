import csv

import pandas as pd

from common import PROMPT_DIR, RAW

ED_COLS = ["conv_id", "utterance_idx", "context", "prompt", "speaker_idx", "utterance", "selfeval", "tags"]
ED_SPLITS = ["train", "valid", "test"]
LAZY_SITUATIONS = {"C", "I've got", "her"}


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


def drop_no_letter(ed):
    return ed[ed["situation"].str.contains("[A-Za-z]")]


def drop_lazy(ed):
    return ed[~ed["situation"].isin(LAZY_SITUATIONS)]


def drop_cross_split(ed):
    n_splits = ed.groupby("situation")["split"].transform("nunique")
    return ed[n_splits == 1]


def keep_winning_label(group):
    """First row with the label used most often for this text; no row if the top count is tied."""
    counts = group["emotion"].value_counts()
    if len(counts) > 1 and counts.iloc[0] == counts.iloc[1]:
        return group.iloc[0:0]
    return group[group["emotion"] == counts.index[0]].iloc[[0]]


def drop_repeats(ed):
    kept = [keep_winning_label(group) for _, group in ed.groupby("situation", sort=False)]
    return pd.concat(kept).sort_index()


# Cross-split must run before repeats, or a text repeated across splits with one label collapses to one row and survives.
STEPS = [("no letter", drop_no_letter), ("lazy", drop_lazy), ("in more than one split", drop_cross_split),
         ("repeats", drop_repeats)]


def clean_situations(ed):
    ed = ed.assign(situation=ed["situation"].str.strip())
    for name, step in STEPS:
        before = len(ed)
        ed = step(ed)
        print(f"{before - len(ed):,} rows dropped: {name}")
    return ed.reset_index(drop=True)


def main():
    ed = load_ed_situations()
    clean = clean_situations(ed)
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    out = PROMPT_DIR / "ed_clean.csv"
    clean.to_csv(out, index=False)
    print(f"{len(ed):,} situations -> {len(clean):,} -> {out}")


if __name__ == "__main__":
    main()

import csv

import pandas as pd

from common import LOOKUP_VAD_LEXICON, LOOKUP_VAD_OVERRIDES, Mapper

VAD_COLS = ["valence", "arousal", "dominance"]

Vad = tuple[float, float, float]


def load_lexicon(path=LOOKUP_VAD_LEXICON) -> dict[str, Vad]:
    # keep_default_na=False: the lexicon has real terms such as "null" and "nan".
    table = pd.read_csv(path, sep="\t", keep_default_na=False, quoting=csv.QUOTE_NONE)
    vad = table[VAD_COLS].astype(float).to_numpy().tolist()
    return {term: tuple(row) for term, row in zip(table["term"], vad)}


def load_overrides(path=LOOKUP_VAD_OVERRIDES) -> dict[str, str]:
    table = pd.read_csv(path, keep_default_na=False)
    return dict(zip(table["term"], table["lexicon_term"]))


class VadMapper(Mapper):
    name = "vad"
    cols = VAD_COLS

    def __init__(self, lexicon: dict[str, Vad], overrides: dict[str, str] | None = None):
        self.lexicon = lexicon
        self.overrides = overrides or {}
        missing = sorted(t for t in self.overrides.values() if t not in lexicon)
        if missing:
            raise ValueError(f"override targets not in lexicon: {missing}")

    def to_vector(self, term: str) -> Vad | None:
        for key in (term, term.replace("-", " ")):
            if key in self.lexicon:
                return self.lexicon[key]
        if term in self.overrides:
            return self.lexicon[self.overrides[term]]
        return None

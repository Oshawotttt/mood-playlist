import csv
from collections.abc import Callable

import pandas as pd

from common import MAP_VAD_LEXICON, MAP_VAD_OVERRIDES

VAD_COLS = ["valence", "arousal", "dominance"]

Vad = tuple[float, float, float]


def load_lexicon(path=MAP_VAD_LEXICON) -> dict[str, Vad]:
    # keep_default_na=False: the lexicon has real terms such as "null" and "nan".
    lex = pd.read_csv(path, sep="\t", keep_default_na=False, quoting=csv.QUOTE_NONE)
    return {term: tuple(float(x) for x in row) for term, row in zip(lex["term"], lex[VAD_COLS].itertuples(index=False))}


def load_overrides(path=MAP_VAD_OVERRIDES) -> dict[str, str]:
    over = pd.read_csv(path, keep_default_na=False)
    return dict(zip(over["term"], over["lexicon_term"]))


def make_vad_mapper(lexicon, overrides=None) -> Callable[[str], Vad | None]:
    overrides = overrides or {}
    missing = sorted(t for t in overrides.values() if t not in lexicon)
    if missing:
        raise ValueError(f"override targets not in lexicon: {missing}")

    def to_vad(term: str) -> Vad | None:
        for key in (term, term.replace("-", " ")):
            if key in lexicon:
                return lexicon[key]
        if term in overrides:
            return lexicon[overrides[term]]
        return None

    return to_vad

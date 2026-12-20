from collections.abc import Callable

import pandas as pd

from common import LOOKUP_GEMS

GEMS_COLS = ["wonder", "tenderness", "nostalgia", "peacefulness",
             "power", "joyful_activation", "tension", "sadness"]

Gems = tuple[float, float, float, float, float, float, float, float]


def load_gems_table(path=LOOKUP_GEMS) -> dict[str, Gems]:
    table = pd.read_csv(path, keep_default_na=False)
    return {term: tuple(float(x) for x in row) for term, row in zip(table["term"], table[GEMS_COLS].itertuples(index=False))}


def make_gems_mapper(table) -> Callable[[str], Gems | None]:
    def to_gems(term: str) -> Gems | None:
        gems = table.get(term)
        return gems if gems and any(gems) else None

    return to_gems

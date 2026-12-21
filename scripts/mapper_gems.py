import pandas as pd

from common import LOOKUP_GEMS, Mapper

GEMS_COLS = ["wonder", "tenderness", "nostalgia", "peacefulness",
             "power", "joyful_activation", "tension", "sadness"]

Gems = tuple[float, ...]


def load_gems_table(path=LOOKUP_GEMS) -> dict[str, Gems]:
    table = pd.read_csv(path, keep_default_na=False)
    gems = table[GEMS_COLS].astype(float).to_numpy().tolist()
    return {term: tuple(row) for term, row in zip(table["term"], gems)}


class GemsMapper(Mapper):
    name = "gems"
    cols = GEMS_COLS

    def __init__(self, table: dict[str, Gems]):
        self.table = table

    def to_vector(self, term: str) -> Gems | None:
        gems = self.table.get(term)
        return gems if gems and any(gems) else None

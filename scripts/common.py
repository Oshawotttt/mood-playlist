import ast
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
LYRICS_DIR = INTERIM / "lyrics"
PROMPT_DIR = INTERIM / "prompt"
MAPPING = ROOT / "data" / "mapping"
LOOKUP_VAD_LEXICON = MAPPING / "lookup_vad_lexicon.txt"
LOOKUP_VAD_OVERRIDES = MAPPING / "lookup_vad_overrides.csv"
LOOKUP_GEMS = MAPPING / "lookup_gems.csv"

SAMPLE_SIZE = 1000
SAMPLE_SEED = 42


MUSE_CSV = RAW / "muse" / "muse_v3.csv"
MUSE_CLEAN_CSV = LYRICS_DIR / "muse_clean.csv"


def load_muse(path=MUSE_CSV):
    muse = pd.read_csv(path)
    muse["seeds"] = muse["seeds"].apply(ast.literal_eval)
    return muse


def muse_sample(muse, n=SAMPLE_SIZE):
    return muse.sample(n, random_state=SAMPLE_SEED)


class Mapper(ABC):
    name: str
    cols: list[str]

    @abstractmethod
    def to_vector(self, term: str) -> tuple[float, ...] | None: ...

import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"

SAMPLE_SIZE = 1000
SAMPLE_SEED = 42


def load_muse():
    muse = pd.read_csv(RAW / "muse" / "muse_v3.csv")
    muse["seeds"] = muse["seeds"].apply(ast.literal_eval)
    return muse


def muse_sample(muse, n=SAMPLE_SIZE):
    return muse.sample(n, random_state=SAMPLE_SEED)


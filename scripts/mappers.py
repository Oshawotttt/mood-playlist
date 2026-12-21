from common import Mapper
from gems_mapper import GemsMapper, load_gems_table
from vad_mapper import VadMapper, load_lexicon, load_overrides

# Lambdas defer loading so a run reads only the chosen mapper's lookup data.
MAPPERS = {
    "vad": lambda: VadMapper(load_lexicon(), load_overrides()),
    "gems": lambda: GemsMapper(load_gems_table()),
}


def load_mapper(name: str) -> Mapper:
    return MAPPERS[name]()

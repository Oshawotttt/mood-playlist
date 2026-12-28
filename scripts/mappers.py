from common import Mapper
from mapper_gems import GemsMapper, load_gems_table
from mapper_vad import VadMapper, load_lexicon, load_overrides

MAPPERS = {
    "vad": lambda: VadMapper(load_lexicon(), load_overrides()),
    "gems": lambda: GemsMapper(load_gems_table()),
}


def load_mapper(name: str) -> Mapper:
    return MAPPERS[name]()

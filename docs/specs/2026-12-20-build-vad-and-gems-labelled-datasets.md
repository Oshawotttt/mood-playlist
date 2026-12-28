# Build VAD and GEMS labelled datasets for lyrics and prompts

**Status:** approved
**Base commit:** `a7607730a06101fe1c3cf92261d2d75f672b69ae`
**Repo:** `d:\SMU\dap\mapping` (worktree of mood-playlist)
**Context file to update:** none named

**Commands**
- Full test suite: `python -m pytest tests`
- Single test file: `python -m pytest tests/<file>.py`
- Typecheck: none
- Lint: none

## Dependencies and blockers

| Subtask | Blocked by |
|---|---|
| S1 | none |
| S2 | S1 |
| S3 | S2 |
| S4 | S2 |

Run order: S1, S2, S3, S4.

External blockers: none block the run. Notes for the human checks:
- `data/` is not in this worktree. The real inputs (`data/interim/lyrics/lyrics_with_muse_seeds.csv`, `data/interim/prompt/ed_situations.csv`, the NRC lexicon) are in `../mood-playlist/data/`. Needed only for the human checks.
- After S1 the user renames their local lexicon copy `data/mapping/map_vad_lexicon.txt` to `data/mapping/lookup_vad_lexicon.txt` (it is git-ignored, so the run cannot rename it).

## Branch plan

Starting branch: `map-gems`

| Order | Branch | Based on | Subtasks |
|---|---|---|---|
| 1 | `refactor/lookup-tables` | `map-gems` | S1, S2 |
| 2 | `feat/build-labeled` | `refactor/lookup-tables` | S3, S4 |

Grouping (user): S1 and S2 are the refactors, S3 and S4 the feature.

## Out of scope

- ED cleaning (21 empty situations, 78 conflicting repeats, 4 train/test overlaps) and MuSe de-duplication. The labelled datasets carry the silver rows as they are. Doc delta: S3, S4 (ARCHITECTURE.md).
- English filtering of lyrics. Transient.
- Weighting seeds: all mapped seeds count equally in the mean. Doc delta: S3 (ARCHITECTURE.md).
- A shared averaging function in `common.py`: only lyrics average, so the mean lives in `label_lyrics.py` (user: "average can just be in lyrics"). Doc delta: S3 (ARCHITECTURE.md).
- Training, stanza splitting, masking seed words. Transient.

## Interfaces

`scripts/common.py`:

```python
class Mapper(ABC):
    name: str          # "vad" or "gems"; used in output file names
    cols: list[str]    # vector component names, in vector order
    @abstractmethod
    def to_vector(self, term: str) -> tuple[float, ...] | None: ...
```

`scripts/map_vad.py`:

```python
class VadMapper(Mapper):
    name = "vad"; cols = VAD_COLS
    def __init__(self, lexicon: dict[str, Vad], overrides: dict[str, str] | None = None)
        # raises ValueError if an override target is not in the lexicon (as make_vad_mapper did)
    def to_vector(self, term) -> Vad | None   # same lookup order as make_vad_mapper
```

`scripts/map_gems.py`:

```python
class GemsMapper(Mapper):
    name = "gems"; cols = GEMS_COLS
    def __init__(self, table: dict[str, Gems])
    def to_vector(self, term) -> Gems | None  # exact lookup; all-zero or missing -> None
```

Mappers take loaded tables, never paths, so tests pass fixture tables; the label functions take a `Mapper`, so tests pass fixture mappers.

Each label script picks the mapper from `--mapper vad|gems` with a plain `if`, loading only that mapper's tables (a GEMS run needs no lexicon):

```python
if args.mapper == "vad":
    mapper = VadMapper(load_lexicon(), load_overrides())
else:
    mapper = GemsMapper(load_gems_table())
```

`scripts/label_lyrics.py`:

```python
def mean_vector(vectors: Iterable[tuple[float, ...] | None]) -> tuple[float, ...] | None
    # element-wise mean of the non-None vectors; None if there are none.
def label_lyrics(lyrics: pd.DataFrame, mapper: Mapper) -> pd.DataFrame
    # lyrics: lyrics_with_muse_seeds rows, seeds already list[str].
```

`scripts/label_prompts.py`:

```python
def label_prompts(ed: pd.DataFrame, mapper: Mapper) -> pd.DataFrame
    # ed: ed_situations rows; label = mapper.to_vector(emotion).
```

## Subtasks

### S1: Rename lookup tables to `lookup_*`

- **Goal:** every hand-written or downloaded lookup table in `data/mapping/` is named `lookup_*`; `map_*` is free for outputs. No behaviour change.
- **Blocked by:** none
- **Branch:** `refactor/lookup-tables`
- **Order on branch:** 1
- **Files:** `data/mapping/map_gems.csv` → `data/mapping/lookup_gems.csv`, `data/mapping/map_vad_overrides.csv` → `data/mapping/lookup_vad_overrides.csv` (`git mv`), `.gitignore`, `scripts/common.py` (`MAP_VAD_LEXICON`, `MAP_VAD_OVERRIDES`, `MAP_GEMS` → `LOOKUP_VAD_LEXICON`, `LOOKUP_VAD_OVERRIDES`, `LOOKUP_GEMS`, path `lookup_vad_lexicon.txt`), `scripts/map_vad.py`, `scripts/map_gems.py`, `tests/test_map_vad.py`, `tests/test_map_gems.py`, `tests/fixtures/mapping/*` (renamed `lookup_*_sample.*`), `tests/fixtures/README.md`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `python -m pytest tests`: catches broken paths and constants; misses the user's local lexicon file name.
  - `git ls-files data/mapping`: catches whether the renamed tables are still committed.
- **Decisions:**
  - "the look up tables csv should be renamed to lookup_. then the outputs should be map_" (user). Doc delta.
  - Test fixtures are renamed too: `map_*_sample.*` becomes `lookup_*_sample.*` (user: "yes"). Doc delta.
- **Acceptance criteria:**
  - [x] `python -m pytest tests` passes with no test logic changed (only paths and constant names).
  - [x] `git ls-files data/mapping` lists exactly `data/mapping/lookup_gems.csv` and `data/mapping/lookup_vad_overrides.csv`.
  - [x] `git grep -n "MAP_VAD\|MAP_GEMS\|map_vad_lexicon\|map_vad_overrides\|map_gems\.csv\|map_gems_sample"` returns nothing outside `docs/specs/`.
- **Doc deltas:** README.md Mapping section and ARCHITECTURE.md Mapping layer: lookup tables are named `lookup_*` (`lookup_vad_lexicon.txt`, `lookup_vad_overrides.csv`, `lookup_gems.csv`); outputs are named `map_*`. README download step copies the lexicon to `data/mapping/lookup_vad_lexicon.txt`. `tests/fixtures/README.md` fixture names.
  - Done in S1 because the `git grep` criterion covers `README.md` and `docs/ARCHITECTURE.md`: file names renamed there, and the README Mapping section and ARCHITECTURE Mapping layer intro state the `lookup_*` / `map_*` rule. No other design decisions.

### S2: Mapper classes (prefactor)

- **Goal:** VAD and GEMS mapping are two `Mapper` types with the same `to_vector(term)` method, `name` and `cols`. Lookup results are unchanged.
- **Blocked by:** S1
- **Branch:** `refactor/lookup-tables`
- **Order on branch:** 2
- **Files:** `scripts/common.py`, `scripts/map_vad.py`, `scripts/map_gems.py`, `tests/test_map_vad.py`, `tests/test_map_gems.py`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `VadMapper(lexicon, overrides).to_vector(term)`: catches the lookup order, `None`, the bad-override `ValueError`; misses the real lexicon.
  - `GemsMapper(table).to_vector(term)`: catches exact lookup and all-zero/missing `None`; misses the real table's content (`test_real_table_valid` covers that).
- **Decisions:**
  - "make both mapping functions classes like types of mappers that has a function that outputs a vector" (user). Doc delta.
  - `make_vad_mapper` and `make_gems_mapper` are removed, not kept beside the classes (user: "okay"). Doc delta.
  - No `load()` classmethod and no registry: label scripts construct the mapper in an `if` on `--mapper` (user: "yes to if statement for the mapper args"). Doc delta.
- **Acceptance criteria:**
  - [x] Every existing case in `tests/test_map_vad.py` and `tests/test_map_gems.py` passes with the same inputs and expected outputs, called through `to_vector` instead of the returned function.
  - [x] `VadMapper.name == "vad"`, `VadMapper.cols == VAD_COLS`, `GemsMapper.name == "gems"`, `GemsMapper.cols == GEMS_COLS` (tests in the two files).
  - [x] `Mapper()` raises `TypeError` (abstract) (`tests/test_map_gems.py`).
- **Doc deltas:** ARCHITECTURE.md Mapping layer and README.md usage examples: `VadMapper` / `GemsMapper` replace `make_vad_mapper` / `make_gems_mapper`; both subclass `common.Mapper` (`name`, `cols`, `to_vector`) and take loaded tables, not paths.
  - Mappers keep their tables as instance attributes (`VadMapper.lexicon`, `VadMapper.overrides`, `GemsMapper.table`) and `name`/`cols` as class attributes, so `VadMapper.name` works without an instance as the criteria require. Docs updated in S2 because the removed `make_*_mapper` names were in README and ARCHITECTURE examples.

### S3: `label_lyrics.py`

- **Goal:** `python scripts/label_lyrics.py --mapper vad|gems [--input PATH] [--output PATH]` writes the labelled lyrics, each song labelled with the mean of its seeds' vectors. `--input` defaults to `data/interim/lyrics/lyrics_with_muse_seeds.csv`; `--output` defaults to `data/mapping/map_<mapper>_<input stem>.csv` (e.g. `map_gems_lyrics_with_muse_seeds.csv`).
- **Blocked by:** S2
- **Branch:** `feat/build-labeled`
- **Order on branch:** 1
- **Files:** `scripts/label_lyrics.py` (new), `tests/test_label_lyrics.py` (new), `tests/fixtures/interim/lyrics/lyrics_with_muse_seeds_sample.csv` (new, made up, dummy lyrics), `tests/fixtures/README.md`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `mean_vector(vectors)`: catches the mean, `None` skipping, all-`None` and empty input; misses callers.
  - `label_lyrics(lyrics, mapper)`: catches seed averaging, dropped rows, column names and order; misses file I/O.
  - `main` with `--mapper gems --input <fixture>` and with `--output <tmp_path>/x.csv`: catches seeds parsed from the CSV string, the default output name derived from the input, `--output`, dropped-count print; misses real-data coverage.
- **Decisions:**
  - "for seeds, should be average of the seeds ... skip None" (user). Doc delta.
  - "average can just be in lyrics" (user). Doc delta.
  - Outputs named `map_*` (user). Doc delta.
  - Default output is `data/mapping/map_<mapper>_<input stem>.csv`, named after the input; `--output PATH` overrides it (user: "the names of output is dependent on the input right? also put as --output", "1) mapping"). Doc delta.
  - Rows whose label is `None` are dropped from the output, and the script prints how many were dropped (user: "yes"). Doc delta.
  - Label columns are spread out by name (`mapper.cols`, one float column per dimension), not stored as one tuple column (user: "okay"). Doc delta.
  - Output columns: lyrics `lastfm_url, lyrics, seeds, n_seeds, n_seeds_mapped` + `mapper.cols`; prompt `split, conv_id, emotion, situation` + `mapper.cols` (user: "okay"). Doc delta.
- **Acceptance criteria:**
  - [x] `mean_vector([(0, 1), None, (1, 0)]) == (0.5, 0.5)`; `mean_vector([None])` and `mean_vector([])` are `None` (`tests/test_label_lyrics.py`).
  - [x] A song with seeds `[a, b, unmapped]` gets the mean of `a` and `b`, `n_seeds == 3`, `n_seeds_mapped == 2` (`tests/test_label_lyrics.py`).
  - [x] A song whose seeds are all unmapped is absent from the output (`tests/test_label_lyrics.py`).
  - [x] Output columns equal the decided list in order, for both a VAD and a GEMS fixture mapper (`tests/test_label_lyrics.py`).
  - [x] `main --mapper gems --input <dir>/lyrics_with_muse_seeds_sample.csv` with the default output dir patched to `tmp_path` writes `map_gems_lyrics_with_muse_seeds_sample.csv`; with `--output <tmp_path>/x.csv` it writes `x.csv` (`tests/test_label_lyrics.py`).
- **Doc deltas:** README.md: how to run `label_lyrics.py`, inputs, outputs. ARCHITECTURE.md Mapping layer: `map_<mapper>_<input stem>.csv` outputs in `data/mapping/` (git-ignored), columns, mean-of-seeds rule, drop rule, no ED/MuSe cleaning here.
  - `n_seeds` is the length of the seeds list as given (repeats counted); `n_seeds_mapped` counts seeds whose vector is not `None`. No doc beyond the column list.
  - The `seeds` column is written back as the list's Python repr, the same format `lyrics_with_muse_seeds.csv` uses, so `ast.literal_eval` reads it back. ARCHITECTURE.md columns line.
  - The default output path is built in `main` from the module global `MAPPING`, so tests patch `label_lyrics.MAPPING`. No doc needed (test detail).
  - The test fixture seeds are real `lookup_gems.csv` terms, so `main --mapper gems` runs on the committed table without patching the loader. Documented in `tests/fixtures/README.md`.

### S4: `label_prompts.py`

- **Goal:** `python scripts/label_prompts.py --mapper vad|gems [--input PATH] [--output PATH]` writes the labelled situations, each labelled with its emotion's vector. `--input` defaults to `data/interim/prompt/ed_situations.csv`; `--output` defaults to `data/mapping/map_<mapper>_<input stem>.csv` (e.g. `map_gems_ed_situations.csv`).
- **Blocked by:** S2
- **Branch:** `feat/build-labeled`
- **Order on branch:** 2
- **Files:** `scripts/label_prompts.py` (new), `tests/test_label_prompts.py` (new), `tests/fixtures/interim/prompt/ed_situations_sample.csv` (new, made up), `tests/fixtures/README.md`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `label_prompts(ed, mapper)`: catches emotion lookup, dropped rows, columns; misses file I/O.
  - `main` with `--mapper gems --input <fixture>` and with `--output <tmp_path>/x.csv`: catches the default output name derived from the input, `--output`, dropped-count print; misses real-data coverage.
- **Decisions:**
  - Outputs named `map_*` (user). Doc delta.
  - Default output is `data/mapping/map_<mapper>_<input stem>.csv`, named after the input; `--output PATH` overrides it (user: "the names of output is dependent on the input right? also put as --output", "1) mapping"). Doc delta.
  - Rows whose label is `None` are dropped from the output, and the script prints how many were dropped (user: "yes"). Doc delta.
  - Label columns are spread out by name (`mapper.cols`, one float column per dimension), not stored as one tuple column (user: "okay"). Doc delta.
  - Output columns: lyrics `lastfm_url, lyrics, seeds, n_seeds, n_seeds_mapped` + `mapper.cols`; prompt `split, conv_id, emotion, situation` + `mapper.cols` (user: "okay"). Doc delta.
- **Acceptance criteria:**
  - [x] Each fixture situation gets its emotion's vector (`tests/test_label_prompts.py`).
  - [x] A situation whose emotion maps to `None` (all-zero GEMS row) is absent (`tests/test_label_prompts.py`).
  - [x] Output columns equal the decided list in order (`tests/test_label_prompts.py`).
  - [x] `main --mapper gems --input <dir>/ed_situations_sample.csv` with the default output dir patched to `tmp_path` writes `map_gems_ed_situations_sample.csv`; with `--output <tmp_path>/x.csv` it writes `x.csv` (`tests/test_label_prompts.py`).
- **Doc deltas:** README.md: how to run `label_prompts.py`, inputs, outputs. ARCHITECTURE.md Mapping layer: `map_<mapper>_<input stem>.csv` outputs in `data/mapping/` (git-ignored), columns, drop rule.
  - The input is read with `dtype=str, keep_default_na=False`, so free-text situations such as "NA" stay strings and `conv_id` is not parsed. No doc beyond the code comment.
  - `first_utterance` is in the input but not in the output, which follows the decided column list. ARCHITECTURE.md columns line.
  - The test fixture emotions are real ED labels, so `main --mapper gems` runs on the committed table. Documented in `tests/fixtures/README.md`.

## Human checks

- [ ] S1: rename local `data/mapping/map_vad_lexicon.txt` to `data/mapping/lookup_vad_lexicon.txt`, then `python -c "import sys; sys.path.insert(0,'scripts'); import map_vad; print(len(map_vad.load_lexicon()))"`. Expected: 54801.
- [ ] S3, S4: in the main checkout, run `label_lyrics.py` and `label_prompts.py` with `--mapper vad` and `--mapper gems`. Expected: 4 files in `data/mapping/`: `map_{vad,gems}_lyrics_with_muse_seeds.csv`, `map_{vad,gems}_ed_situations.csv`; dropped counts look sane (ED GEMS: only `disgusted` rows dropped; ED VAD: only rows whose emotion has no lexicon entry or override).

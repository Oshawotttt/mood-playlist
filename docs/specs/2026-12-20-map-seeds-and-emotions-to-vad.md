# Map MuSe seeds and ED emotions to VAD vectors with the NRC VAD Lexicon v2.1

**Status:** approved
**Base commit:** `7e66667439372a5a2b245cdbb862fd307029ba40`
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

Run order: S1.

External blockers:
- none beyond the lexicon download below.
- The lexicon file is not in the repo. It is downloaded by hand into `data/mapping/` (licence: "Do not redistribute the data"). Needed only for the human checks; tests use a dummy fixture.

## Branch plan

Starting branch: `feat/map-seeds`

| Order | Branch | Based on | Subtasks |
|---|---|---|---|
| 1 | `map-vad` | `feat/map-seeds` | S1 |

## Out of scope

- A build script or output tables of seed/emotion VAD vectors; the task delivers the mapping function only (user). Transient.
- Per-song / per-situation aggregation of vectors. Transient.
- Vectorising lyrics or situation text word by word. Doc delta: S1 (ARCHITECTURE.md).
- Averaging the parts of multi-part terms (`parts_mean`): dropped, see S1 Decisions. Doc delta: S1 (ARCHITECTURE.md).
- Lemmatisation or any NLP library; inflected forms go through the overrides. Doc delta: S1 (ARCHITECTURE.md).
- Committing the lexicon or any real lexicon scores, including in fixtures. Doc delta: S1 (README.md, tests/fixtures/README.md).

## Interfaces

Module `scripts/map_vad.py`:

```python
VAD_COLS = ["valence", "arousal", "dominance"]

def load_lexicon(path=MAP_VAD_LEXICON) -> dict[str, tuple[float, float, float]]
    # tab-separated, header term/valence/arousal/dominance; keep_default_na=False
    # so terms like "null"/"nan" stay strings.

def load_overrides(path=MAP_VAD_OVERRIDES) -> dict[str, str]
    # CSV columns term, lexicon_term.

def make_vad_mapper(lexicon, overrides=None) -> Callable[[str], tuple[float, float, float] | None]
    # raises ValueError at creation if an override's lexicon_term is not in the lexicon.
    # returned function, first hit wins: exact -> hyphen_space -> override -> None.
```

Usage with pandas:

```python
to_vad = make_vad_mapper(load_lexicon(), load_overrides())
ed["vad"] = ed["emotion"].map(to_vad)
muse["seed_vads"] = muse["seeds"].apply(lambda seeds: [to_vad(s) for s in seeds])
```

## Subtasks

### S1 — VAD mapping function

- **Goal:** `scripts/map_vad.py` turns a MuSe seed or ED emotion into a `(valence, arousal, dominance)` tuple, usable in `Series.map` / `Series.apply`.
- **Blocked by:** none
- **Branch:** `map-vad`
- **Order on branch:** 1
- **Files:** `scripts/map_vad.py`, `scripts/common.py` (add `MAPPING = ROOT / "data" / "mapping"`, `MAP_VAD_LEXICON`, `MAP_VAD_OVERRIDES`), `data/mapping/map_vad_overrides.csv`, `.gitignore`, `tests/test_map_vad.py`, `tests/fixtures/mapping/map_vad_lexicon_sample.txt` (made-up terms and scores), `tests/fixtures/mapping/map_vad_overrides_sample.csv`, `tests/fixtures/README.md`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `make_vad_mapper(lexicon, overrides)(term)`: catches each match step, step order, `None` on miss, bad override target; misses real-lexicon coverage.
  - `load_lexicon(path)`, `load_overrides(path)`: catch tab/CSV parsing, MWE terms with spaces, `null`-like terms kept as strings; miss real-file quirks beyond the fixture.
  - `Series.map(mapper)`: catches pandas usability; misses nothing extra.
- **Decisions:**
  - Lexicon: NRC VAD Lexicon v2.1, `NRC-VAD-Lexicon-v2.1.txt` (54,801 terms incl. multi-word, scores −1..1) (code: v2.1 README).
  - "my idea is just create the mapping function first. it cna be passed in as lambda to pandas to populate" (user).
  - Mapping files live in `data/mapping/`; "files should start with map i.e. map_vad" (user).
  - README: "write in README as a new section after Silver" (user).
  - Lookup order, first hit wins: exact → hyphen replaced by space (`laid-back` → `laid back`) → override → `None`.
  - A term with no lexicon entry and no override maps to `None` (user: "yes").
  - Scores stay on the lexicon's native −1..1 scale, no rescaling (user: "keep -1").
  - Role of VAD: "b. js an alternative/baseline. prob still doing GEMS" (user) — a 3-dim VAD shared space is an alternative/baseline to the named-mood space, which is probably GEMS.
  - No `parts_mean`: averaging parts gives wrong vectors, e.g. `child`+`like` valence 0.631 vs lexicon `childlike` 0.312; `scary`+`music` valence −0.105 vs `scary` −0.876 (code: v2.1 lexicon).
  - Overrides: a hand-written table `data/mapping/map_vad_overrides.csv` (columns `term, lexicon_term`), each row a seed/emotion with no lexicon entry and the lexicon word that stands in for it. Exactly these 19 rows (user: "ok"): `angst-ridden,angst`; `child-like,childlike`; `hymn-like,hymn`; `scary music,scary`; `consoling,console`; `driving,drive`; `flowing,flow`; `marching,march`; `swaggering,swagger`; `freewheeling,freewheel`; `funereal,funeral`; `spacey,space`; `trippy,trip`; `summery,summer`; `springlike,spring`; `sprawling,sprawl`; `understated,understate`; `unsettling,unsettle`; `anticipating,anticipation`. `good-natured`, `elegiac`, `motoric` have no row and map to `None`.
  - The overrides file is committed (user: "commit overrides"); the lexicon is not. `.gitignore` keeps `data/*` ignored and adds `!data/mapping/`, `data/mapping/*`, `!data/mapping/map_vad_overrides.csv`.
  - Lexicon never committed; fixtures hold made-up terms and scores only.
- **Acceptance criteria:**
  - [x] `test_exact` — term in lexicon returns its tuple.
  - [x] `test_hyphen_space` — `laid-back` returns the `laid back` tuple.
  - [x] `test_override` — override term returns its target's tuple.
  - [x] `test_exact_beats_override` — a term in both returns the exact tuple.
  - [x] `test_missing_returns_none`.
  - [x] `test_override_target_not_in_lexicon_raises` — `ValueError` from `make_vad_mapper`.
  - [x] `test_load_lexicon_keeps_null_like_terms` — fixture term `null` loads as `"null"`.
  - [x] `test_series_map_and_apply` — `Series.map(mapper)` on emotions and `Series.apply(lambda seeds: [...])` on seed lists give the expected tuples.
  - [x] `test_real_overrides_file` — `load_overrides(MAP_VAD_OVERRIDES)` returns exactly the 19 rows in Decisions.
  - [x] `git check-ignore data/mapping/map_vad_overrides.csv` exits 1 (not ignored) and `git check-ignore data/mapping/map_vad_lexicon.txt` exits 0 (ignored).
  - [x] `python -m pytest tests` passes.
- **Doc deltas:**
  - `README.md`: new **Mapping** section after Silver: download step for the lexicon (download `NRC-VAD-Lexicon-v2.1.zip` from saifmohammad.com, copy `NRC-VAD-Lexicon-v2.1.txt` to `data/mapping/map_vad_lexicon.txt`), the committed overrides file, and the pandas usage above.
  - `docs/ARCHITECTURE.md`: NRC VAD Lexicon v2.1 row in Data sources (non-commercial research use, no redistribution, at `data/mapping/`); `data/mapping/` layer and `map_vad.py` lookup order; no `parts_mean`, no lemmatisation; VAD as a 3-dim alternative/baseline shared space next to the named moods (probably GEMS); scores −1..1; missing terms map to `None`; overrides committed, lexicon not; no per-word lyrics/situation vectors.
  - `tests/fixtures/README.md`: rows for the two `mapping/` fixtures (made-up, not from the real file).
  - `load_lexicon` reads with `quoting=csv.QUOTE_NONE` as well as `keep_default_na=False`, so a term containing a `"` is read literally instead of starting a quoted field. No doc: the code comment covers the NA case and the quoting is a parsing detail.
  - Hyphen replacement is `str.replace("-", " ")` on every hyphen, not only the first, so multi-hyphen seeds also reach multi-word lexicon terms. No doc: covered by the lookup order line in ARCHITECTURE.md.

## Human checks

- [ ] **S1** — Download the lexicon to `data/mapping/`, then in Python map all 276 MuSe seeds and 32 ED emotions. Expected: `None` only for `good-natured`, `elegiac`, `motoric`; spot-check `sad`, `euphoric`, `laid-back` against the lexicon file.
- [ ] **S1** — Read every override row. Expected: each stand-in keeps the seed's meaning (e.g. `driving` as musical drive).

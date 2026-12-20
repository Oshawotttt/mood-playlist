# Map MuSe seeds and ED emotions to GEMS weight vectors with one hand-written lookup table

**Status:** approved
**Base commit:** ac2275a71fcae2cc21487221fc86b77461ee9fa1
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

Run order: S1, S2.

External blockers:
- The real MuSe file is not in this worktree. `../mood-playlist/data/raw/muse/muse_v3.csv` has it, for the S2 seed list and the human checks.

## Branch plan

Starting branch: `map-vad`

| Order | Branch | Based on | Subtasks |
|---|---|---|---|
| 1 | `map-gems` | `map-vad` | S1, S2 |

## Out of scope

- Separate tables per source. A word has one GEMS vector whether it comes from MuSe or ED (user: "shouldn't it be one table? like if happy maps to happy in one shouldn't that be the case for both"). Doc delta: S1 (ARCHITECTURE.md).
- Merging the GEMS mapper with `make_vad_mapper`, or changing `map_vad.py`. The VAD mapper's hyphen and override steps don't apply to an exact-match table. Doc delta: S1 (ARCHITECTURE.md).
- Aggregating several seeds into one song vector (user: "okay"). Transient.
- Choosing sigmoid vs softmax for the head, and training (user: "okay"). Transient.
- Using VAD to set any GEMS weight. VAD stays a separate baseline, so the GEMS vs VAD comparison stays independent (user). Doc delta: S1 (ARCHITECTURE.md).
- Transcendence: dropped from the mood space (user: "drop transcendence"). Doc delta: S1 (ARCHITECTURE.md).
- The earlier 16-mood grouping (`data/interim/mood_clusters.csv`) is not used (user: "ignore my previous lookup table"). Doc delta: S1 (ARCHITECTURE.md).

## Interfaces

Module `scripts/map_gems.py`:

```python
GEMS_COLS = ["wonder", "tenderness", "nostalgia", "peacefulness",
             "power", "joyful_activation", "tension", "sadness"]

Gems = tuple[float, float, float, float, float, float, float, float]

def load_gems_table(path=MAP_GEMS) -> dict[str, Gems]
    # CSV columns: term, the 8 GEMS_COLS, reason. Columns read by name.
    # Reads only term and GEMS_COLS; reason is never read into the result.
    # keep_default_na=False. No validation: the table is checked by test_real_table_valid.

def make_gems_mapper(table) -> Callable[[str], Gems | None]
    # exact lookup; all-zero row or missing term -> None.
```

`scripts/common.py` adds `MAP_GEMS = MAPPING / "map_gems.csv"`.

Usage with pandas:

```python
to_gems = make_gems_mapper(load_gems_table())
ed["gems"] = ed["emotion"].map(to_gems)
muse["seed_gems"] = muse["seeds"].apply(lambda seeds: [to_gems(s) for s in seeds])
```

## Subtasks

### S1: GEMS mapper and the ED rows

- **Goal:** `scripts/map_gems.py` loads the GEMS lookup table and returns a mapper usable in `Series.map` / `Series.apply`. `data/mapping/map_gems.csv` is committed with all 32 ED emotions.
- **Blocked by:** none
- **Branch:** `map-gems`
- **Order on branch:** 1
- **Files:** `scripts/map_gems.py`, `scripts/common.py`, `data/mapping/map_gems.csv`, `.gitignore`, `tests/test_map_gems.py`, `tests/fixtures/mapping/map_gems_sample.csv` (made-up terms), `tests/fixtures/README.md`, `README.md`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `make_gems_mapper(table)(term)`: catches exact hit, `None` on miss and on all-zero rows; misses real-data coverage.
  - `load_gems_table(path)`: catches columns read by name, `reason` ignored; misses quirks of files not in the fixture.
  - `Series.map(mapper)`: catches pandas usability.
- **Decisions:**
  - One table, `data/mapping/map_gems.csv`, holds every MuSe seed and every ED emotion, one row per word. A word that is both a seed and an emotion (`angry`, `anxious`, `confident`, `lonely`, `nostalgic`, `sad`, `sentimental`) has one row (user: "shouldn't it be one table? like if happy maps to happy in one shouldn't that be the case for both"). One mapper function reads it.
  - Mood space is GEMS with transcendence dropped: 8 dimensions in the `GEMS_COLS` order above (user: "drop transcendence"; order from Zentner et al. 2008 minus transcendence).
  - Weights are hand-picked, not derived from VAD (user: "write the ED to GEMS mapping table with hand-picked weights"). Emotions with no GEMS counterpart get a soft mix instead of being forced into one dimension (user: "instead of forcing, map to a vector so like angry is like .5 .5 smth").
  - "put reason into lookup table that the function doesn't use. write into csv" (user). The `reason` column is the last column and the loader never reads it into the result.
  - Mapping files start with `map_` (docs: ARCHITECTURE.md).
  - First column is named `term`, as in `map_vad_overrides.csv` (code: `data/mapping/map_vad_overrides.csv`).
  - Terms are written exactly as in MuSe's `seeds` column and ED's `emotion` column (lowercase, hyphens kept), so the mapper needs no normalising step.
  - `.gitignore` adds `!data/mapping/map_gems.csv` after the overrides line.
  - All-zero row and missing term map to `None` (user: "okay"). Callers skip `None`.
  - The loader does no validation. A test on the real file checks it instead: unique terms, every weight in 0..1, every row summing to 0 or 1 (tolerance 1e-6), all 8 GEMS columns present (user: "yes" to "Loader stays dumb ... One test on the real file").
  - After S1, `map_gems.csv` holds exactly these rows (drafted in this conversation, user: "write the ED to GEMS mapping table"):

    ```csv
    term,wonder,tenderness,nostalgia,peacefulness,power,joyful_activation,tension,sadness,reason
    afraid,0,0,0,0,0,0,1,0,Fear is the core of GEMS tension.
    angry,0,0,0,0,0.3,0,0.7,0,GEMS has no anger. Mostly tension; some power for the forceful energy.
    annoyed,0,0,0,0,0,0,1,0,Low-level irritation: unease with no forceful energy.
    anticipating,0,0,0,0,0,0.6,0.4,0,Eager excitement with unresolved suspense.
    anxious,0,0,0,0,0,0,1,0,Worry and nervousness are GEMS tension.
    apprehensive,0,0,0,0,0,0,1,0,Uneasy expectation is tension.
    ashamed,0,0,0,0,0,0,0.4,0.6,GEMS has no shame. Mostly low and withdrawn (sadness) with some inner unease (tension).
    caring,0,1,0,0,0,0,0,0,Warmth and affection toward others is GEMS tenderness.
    confident,0,0,0,0,1,0,0,0,Feeling strong and capable is GEMS power.
    content,0,0,0,1,0,0,0,0,Satisfied calm is GEMS peacefulness.
    devastated,0,0,0,0,0,0,0,1,Intense grief is sadness.
    disappointed,0,0,0,0,0,0,0,1,Let-down feeling is sadness.
    disgusted,0,0,0,0,0,0,0,0,Dropped: revulsion has no GEMS counterpart and neither tension nor power describes it. All-zero row means skip.
    embarrassed,0,0,0,0,0,0,0.6,0.4,GEMS has no embarrassment. Awkward discomfort (tension) with some deflation (sadness). More arousal than ashamed.
    excited,0,0,0,0,0,1,0,0,High-energy positive feeling is GEMS joyful activation.
    faithful,0,0.6,0,0.4,0,0,0,0,Loyalty and faith: devotion (tenderness) with steady calm (peacefulness). Transcendence was dropped.
    furious,0,0,0,0,0.4,0,0.6,0,Stronger than angry: more power for the higher intensity.
    grateful,0,0.7,0,0.3,0,0,0,0,Warm thankfulness (tenderness) with settled ease (peacefulness).
    guilty,0,0,0,0,0,0,0.4,0.6,GEMS has no guilt. Regret (sadness) with inner unease (tension).
    hopeful,0,0,0,0.4,0,0.6,0,0,Positive looking-forward (joyful activation) with calm reassurance (peacefulness).
    impressed,1,0,0,0,0,0,0,0,Admiration and amazement are GEMS wonder.
    jealous,0,0,0,0,0,0,0.5,0.5,GEMS has no jealousy. Agitated resentment (tension) and sense of loss (sadness) in equal parts.
    joyful,0,0,0,0,0,1,0,0,Joy is GEMS joyful activation.
    lonely,0,0,0.3,0,0,0,0,0.7,Mostly sadness; some longing for absent people (nostalgia).
    nostalgic,0,0,1,0,0,0,0,0,Direct match to GEMS nostalgia.
    prepared,0,0,0,0,1,0,0,0,Ready and in control is GEMS power.
    proud,0,0,0,0,0.7,0.3,0,0,Feeling accomplished and strong (power) with elation (joyful activation).
    sad,0,0,0,0,0,0,0,1,Direct match to GEMS sadness.
    sentimental,0,0.4,0.6,0,0,0,0,0,Fond memories (nostalgia) with affection (tenderness).
    surprised,0.6,0,0,0,0,0,0.4,0,ED surprises are both good and bad: amazement (wonder) with being startled (tension).
    terrified,0,0,0,0,0,0,1,0,Extreme fear is tension.
    trusting,0,0.6,0,0.4,0,0,0,0,Closeness to others (tenderness) with security (peacefulness).
    ```
- **Acceptance criteria:**
  - [x] `test_exact`: a fixture term returns its 8-tuple in `GEMS_COLS` order.
  - [x] `test_missing_returns_none`.
  - [x] `test_all_zero_row_returns_none`.
  - [x] `test_reason_not_read`: two fixture rows that differ only in `reason` load to equal tuples, and no tuple holds 9 values.
  - [x] `test_real_table_valid`: reads `MAP_GEMS` with pandas directly (not through the loader, which would hide duplicates) and checks unique `term`, all 8 `GEMS_COLS` present, every weight in 0..1, every row sum 0 or 1 (tolerance 1e-6).
  - [x] `test_series_map_and_apply`: `Series.map(mapper)` and `Series.apply(lambda seeds: [...])` give the expected tuples.
  - [x] `test_real_table_has_ed_emotions`: `load_gems_table(MAP_GEMS)` contains the 32 ED terms in Decisions with their weights, and `disgusted` maps to `None`.
  - [x] `git check-ignore data/mapping/map_gems.csv` exits 1 (not ignored).
  - [x] `python -m pytest tests` passes.
- **Doc deltas:**
  - `docs/ARCHITECTURE.md`: the shared mood space is the 8 GEMS dimensions in `GEMS_COLS` order (transcendence dropped; this replaces "about 10 named moods" and the 16-mood grouping in Status). `map_gems.py` and `map_gems.csv`: one table for MuSe seeds and ED emotions, one row per word, format `term`, 8 weights, `reason` (not read by the loader); rows sum to 1; an all-zero row means dropped. Emotions with no GEMS counterpart get hand-picked soft mixes. GEMS weights are never derived from VAD, which stays a separate baseline. Not merged with `make_vad_mapper`.
  - `README.md`: Mapping section: the GEMS table and the pandas usage above.
  - `tests/fixtures/README.md`: row for `mapping/map_gems_sample.csv` (made up). Its GEMS columns are in a different order from `GEMS_COLS` (tension first) so `test_exact` proves the loader reads columns by name; `glimmery` and `glowish` differ only in `reason`; `humdrum` is the all-zero row.
  - No doc needed: `test_real_table_has_ed_emotions` holds the 32 expected tuples as a literal copied from the spec's CSV block, so a changed weight in `map_gems.csv` fails the test until both are updated on purpose.

### S2: MuSe seed rows

- **Goal:** `data/mapping/map_gems.csv` covers all 276 MuSe seeds as well as the 32 ED emotions: 301 rows.
- **Blocked by:** S1
- **Branch:** `map-gems`
- **Order on branch:** 2
- **Files:** `data/mapping/map_gems.csv`, `tests/test_map_gems.py`, `docs/ARCHITECTURE.md`.
- **Seams:**
  - `load_gems_table(MAP_GEMS)`: catches format, row count (validity through `test_real_table_valid`); misses whether each weight is sensible (human check).
- **Decisions:**
  - Adds the 269 seeds that are not ED emotions. The 7 shared words keep their S1 rows unchanged (user: one table).
  - Same format and `None` rules as S1 (user).
  - These 16 sound or style seeds get all-zero rows (user: "okay"): circular, complex, crunchy, elaborate, exotic, greasy, hungry, knotty, literate, lyrical, mechanical, messy, narrative, ornate, serious, technical.
  - The S2 executor drafts every seed row with a `reason`; the user reviews them in the S2 human check (user: "yes").
- **Acceptance criteria:**
  - [x] `test_real_table_size`: `load_gems_table(MAP_GEMS)` loads without error and has 301 terms.
  - [x] `test_real_table_valid` and `test_real_table_has_ed_emotions` still pass.
  - [x] `python -m pytest tests` passes.
- **Doc deltas:**
  - `docs/ARCHITECTURE.md`: `map_gems.csv` covers all 276 seeds and 32 emotions (301 words), and which seeds are dropped.
  - No doc needed: rows are sorted alphabetically by `term` across seeds and emotions, so a word is found by eye in one place; the 7 shared words sit among the seeds unchanged.
  - No doc needed: religious or spiritual seeds (`devotional`, `hymn-like`, `monastic`, `mystical`, `reverent`, `sacred`, `spiritual`) split across wonder, peacefulness and tenderness because transcendence was dropped; each `reason` says so.
  - No doc needed: near-synonyms reuse an existing split and say so in `reason` (`outraged` as `furious`, `optimistic` as `hopeful`, `scary music` as `scary`, `sexy` as `sexual`).

## Human checks

- [ ] **S1**: read every ED row of `map_gems.csv`. Expected: each weight split matches its `reason`. Review in particular disgusted (dropped), faithful, surprised, angry vs furious, ashamed vs embarrassed.
- [ ] **S2**: in Python, map every seed in `../mood-playlist/data/raw/muse/muse_v3.csv` and every emotion in `ed_situations.csv` with `to_gems`. Expected: `None` only for the all-zero rows.
- [ ] **S2**: read every seed row of `map_gems.csv`. Expected: each weight split matches its `reason`, and the 7 shared words read right as song tags too.

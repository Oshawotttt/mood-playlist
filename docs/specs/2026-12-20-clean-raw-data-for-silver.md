# Clean raw MuSe, LRCLIB lyrics and ED situations for silver

**Status:** approved
**Base commit:** 7e66667439372a5a2b245cdbb862fd307029ba40
**Repo:** `d:\SMU\dap\mood-playlist`
**Context file to update:** none named

**Commands** (run from repo root):
- Full test suite: `python -m pytest -q`
- Single test file: `python -m pytest -q tests/<file>.py`
- Typecheck: none
- Lint: none

## Dependencies and blockers

| Subtask | Blocked by |
|---|---|
| S1 clean_muse.py, fetch on cleaned MuSe | none |
| S2 `lang` column in matched lyrics | none |
| S3 lyrics_with_muse_seeds on cleaned MuSe, English only | S1, S2 |
| S4 clean ED situations | none |
| S5 delete stale datasets | S1, S2, S3, S4 |

Run order: S1, S2, S3, S4, S5.

External blockers: none.

## Branch plan

Starting branch: `feat/scripts-silver-clean-first`

| Order | Branch | Based on | Subtasks |
|---|---|---|---|
| 1 | `feat/scripts-silver-clean-first` | none | S1, S2, S3, S4, S5 |

## Out of scope

- Tightening `norm()` in `fetch_lrclib.py` (stripping everything after `" - "` can match different songs to one lyrics text) (user). `transient`.
- ED length outliers, case and typos: kept as is (EDA plan). `transient`.
- MuSe V/A/D out-of-range flag and `genre` fill. `transient`.

## Interfaces

- **`matched_lyrics_*.csv`** (S2 → S3): current columns (`lastfm_url, artist_name, track_name, album_name, has_lyrics, n_matches, n_agree, lrclib_id, lyrics`) plus `lang` (string: langdetect code, `unknown`, or empty when `has_lyrics` is False). Doc delta: S2.
- **Cleaned MuSe CSV** (S1 → S3): `data/interim/lyrics/muse_clean.csv`, columns of raw MuSe in raw order (`lastfm_url, track, artist, seeds, number_of_emotion_tags, valence_tags, arousal_tags, dominance_tags, mbid, spotify_id, genre`), rows in raw order, `seeds` written as a Python list literal (readable by `common.load_muse`). `lastfm_url` and non-null `spotify_id` are unique. Doc delta: S1.

## Subtasks

### S1 — Cleaned MuSe

- **Goal:** `python scripts/clean_muse.py` writes a MuSe CSV with one row per `spotify_id`.
- **Blocked by:** none
- **Branch:** `feat/scripts-silver-clean-first`
- **Order on branch:** 1
- **Files:** `scripts/clean_muse.py` (new), `scripts/common.py`, `scripts/fetch_lrclib.py`, `tests/test_clean_muse.py` (new), `tests/test_fetch_lrclib.py` (new), `README.md`, `docs/ARCHITECTURE.md`
- **Seams:**
  - `dedupe_muse(muse) -> DataFrame`: catches grouping, seed union, kept-row choice, tie rule, null `spotify_id` untouched, row order; misses file I/O.
  - `main()` via `sys.argv` with `--muse`/`--output` on tmp files: catches arguments, list-literal round trip through `load_muse`; misses the real 90,001-row file.
  - `select_songs(args)` in `fetch_lrclib.py` with `load_muse` pointed at a tmp file: catches that the cleaned MuSe is read and `--start`/`--end` slice its rows; misses the API.
- **Decisions:**
  - Remove duplicates by `spotify_id` (user). ADR 0001.
  - Seeds = union of the group's seeds; other columns from the row with the most `number_of_emotion_tags`; tie: first in file order (user: Q1 = a). ADR 0001. Union order: the kept row's seeds, then each new seed of the other rows in file order, no repeats. `transient`.
  - `fetch_lrclib.py` reads cleaned MuSe (`MUSE_CLEAN_CSV`); `--start`/`--end` count row positions in cleaned MuSe; `clean_muse.py` must run before the fetch (user: "fetch uses muse_clean"). ADR 0001.
  - Script `scripts/clean_muse.py` (name: user) with `--muse PATH` (default `data/raw/muse/muse_v3.csv`) and `--output PATH` (default `data/interim/lyrics/muse_clean.csv`); `common.py` gets `MUSE_CLEAN_CSV`; same columns and row order as raw MuSe; rows with no `spotify_id` are never merged (user: ok). Doc delta: script and output path only.
  - Cleaning output is silver, under `data/interim/` (user; docs: docs/ARCHITECTURE.md "Silver (`data/interim/`): cleaned, one row per entity").
- **Acceptance criteria:**
  - [x] Rows sharing one `spotify_id` become one row whose `seeds` are the union of theirs and whose other columns come from the row with the most `number_of_emotion_tags` (`tests/test_clean_muse.py`).
  - [x] Tie on `number_of_emotion_tags` keeps the first row in file order (same file).
  - [x] Rows with null `spotify_id` all survive unchanged, in raw order (same file).
  - [x] `main()` writes `--output`; `load_muse(output)` returns lists in `seeds` (same file).
  - [x] `select_songs` reads `MUSE_CLEAN_CSV` and `--start 0 --end 2` returns its first 2 rows (`tests/test_fetch_lrclib.py`).
  - [x] On real data: 90,001 − 974 = 89,027 rows and no duplicate non-null `spotify_id` (`python scripts/clean_muse.py`, then a pandas check; skipped if `data/raw/muse/muse_v3.csv` is absent).
  - [x] `python -m pytest -q` passes.
- **Doc deltas:**
  - New ADR `docs/adr/0001-dedupe-muse-before-fetch.md`: MuSe is de-duplicated by `spotify_id` (seeds = union; other columns from the row with the most `number_of_emotion_tags`, tie: first in file order), and the LRCLIB fetch reads cleaned MuSe, so `--start`/`--end` count cleaned row positions.
  - docs/ARCHITECTURE.md, Data layers: `clean_muse.py` and its output under Silver; `fetch_lrclib.py` reads cleaned MuSe. Delete the Status line "MuSe needs de-duplicating…".
  - README.md: run `python scripts/clean_muse.py` before the LRCLIB fetch.
  - The real-data check is also a pytest test (`test_real_muse_has_one_row_per_spotify_id`, skipped when raw MuSe is absent) that runs `dedupe_muse` in memory, so the full suite re-checks the 89,027 count without writing files. `transient`.

### S2 — Language of matched lyrics

- **Goal:** `matched_lyrics_*.csv` has a `lang` column.
- **Blocked by:** none
- **Branch:** `feat/scripts-silver-clean-first`
- **Order on branch:** 2
- **Files:** `scripts/build_matched_lyrics.py`, `tests/test_build_matched_lyrics.py`, `README.md`, `docs/ARCHITECTURE.md`
- **Seams:**
  - `detect_lang(text) -> str`: catches seed 0 determinism, `unknown` when langdetect raises (e.g. `"123"`); misses accuracy on real lyrics.
  - `main()` via `sys.argv` on `tests/fixtures/raw/lrclib/muse_all_sample.jsonl`: catches `lang` as last column and empty `lang` for no-lyrics rows; misses real languages (fixture lyrics are dummy text).
- **Decisions:**
  - Add a `lang` column to matched_lyrics using `langdetect` with seed=0, treating errors as unknown (user). `transient` except the column itself (doc delta).
  - Language is a step of `build_matched_lyrics.py`, not a separate cleaning script or file. `lang` is the last column of `matched_lyrics_*.csv`: the `langdetect` code with `DetectorFactory.seed = 0`, `unknown` when langdetect raises, empty (NaN) when `has_lyrics` is False (user: ok). `transient`.
- **Acceptance criteria:**
  - [x] `detect_lang` is `en` for an English sentence, `fr` for a French one, same result on repeat calls (`tests/test_build_matched_lyrics.py`).
  - [x] `detect_lang` is `unknown` when langdetect raises (same file).
  - [x] `main()` output has `lang` as last column; rows with `has_lyrics` False have empty `lang` (same file).
  - [x] `python -m pytest -q` passes.
- **Doc deltas:**
  - docs/ARCHITECTURE.md: add `lang` to the `matched_lyrics` column list.
  - `lang` is added in `main()` over the built frame, not in `to_row()`, so `to_row()` and its tests keep one job (picking the match); `DetectorFactory.seed = 0` is set once at import. `transient`.
  - `langdetect` becomes a dependency of `scripts/` (it was only a notebook dependency in README.md). README.md should list it for the scripts. Doc delta: README.

### S3 — Lyrics with MuSe seeds: cleaned MuSe, English only

- **Goal:** `build_lyrics_with_muse_seeds.py` reads cleaned MuSe by default, keeps only rows with `lang == "en"`, and still raises `ValueError` for a lyrics row whose `lastfm_url` is not in cleaned MuSe.
- **Blocked by:** S1, S2
- **Branch:** `feat/scripts-silver-clean-first`
- **Order on branch:** 3
- **Files:** `scripts/build_lyrics_with_muse_seeds.py`, `tests/test_build_lyrics_with_muse_seeds.py`, `README.md`, `docs/ARCHITECTURE.md`
- **Seams:**
  - `combine(matched, muse)`: catches English filter, raising for URLs not in cleaned MuSe; misses file paths.
  - `main()` via `sys.argv`: catches the new `--muse` default and the printed counts; misses real data.
- **Decisions:**
  - Point `--muse` of build_lyrics_with_muse_seeds.py at the cleaned file (user). Doc delta: README default.
  - Keep only `en` in lyrics_with_muse_seeds (user); `unknown` is dropped. `transient` (docs/ARCHITECTURE.md already scopes the catalogue to English songs).
  - Output columns unchanged (`COLUMNS`, no `lang`; every row is `en`) (user: ok). `transient`.
  - Lyrics rows not in cleaned MuSe keep raising `ValueError`, because S5 deletes the raw-MuSe fetch and every later bronze file is fetched on cleaned MuSe (user). `transient`.
  - `norm()` stays as is (user: out of scope). `transient`.
- **Acceptance criteria:**
  - [x] Rows with `lang` other than `en` (including `unknown`) are not in the output (`tests/test_build_lyrics_with_muse_seeds.py`).
  - [x] A lyrics row whose `lastfm_url` is not in cleaned MuSe raises `ValueError` (existing test kept).
  - [x] `parse_args()` default for `--muse` is `MUSE_CLEAN_CSV` (same file).
  - [x] `main()` prints kept, dropped-without-lyrics and dropped-non-English counts (same file).
  - [x] Existing tests, updated to inputs with `lang`, pass: `python -m pytest -q`.
- **Doc deltas:**
  - README.md: `--muse` default is `data/interim/lyrics/muse_clean.csv`.
  - The not-in-MuSe check runs on every row with lyrics before the English filter, so a non-English song missing from cleaned MuSe still raises (a missing song means the bronze file was fetched on another MuSe). `transient`.
  - "Dropped as not English" counts rows with lyrics whose `lang` is not `en` (including `unknown`). `transient`.

### S4 — Clean ED situations

- **Goal:** `data/interim/prompt/ed_clean.csv` holds no placeholder, conflicting or cross-split situations.
- **Blocked by:** none
- **Branch:** `feat/scripts-silver-clean-first`
- **Order on branch:** 4
- **Files:** `scripts/build_ed_situations.py` (renamed to `scripts/clean_ed.py`), `tests/test_clean_ed.py` (new), `README.md`, `docs/ARCHITECTURE.md`
- **Seams:**
  - `clean_situations(ed) -> DataFrame` on small hand-built frames: catches strip, no-letter drop, repeat rule, cross-split rule, step order; misses the CSV reader (`QUOTE_NONE`, `_comma_`).
  - `main()` on real files: counts only; skipped when `data/raw/empatheticdialogues/` is absent.
- **Decisions:**
  - Drop the 21 empty situations (user). Empty = no ASCII letter `[A-Za-z]` after stripping (`1` ×10, `2` ×6, `3` ×5) (user: ok). ADR 0002.
  - Same text, same label: keep 1 row, the first in file order (user). ADR 0002.
  - Same text, different labels: keep 1 row with the winning label; "if no clear way to determine winning label, just drop" (user). Winning label = the label used on more copies of the text than any other label (`sad, sad, lonely` → `sad`; `afraid ×3, angry ×2, sad ×2` → `afraid`); if two labels share the top count, every row of the text is dropped. The kept row is the first in file order with the winning label (user: ok). ADR 0002.
  - Same text, tied labels: drop (user). ADR 0002.
  - A text in more than one split: drop every row of it (user). ADR 0002.
  - Drop the lazy situations `C`, `I've got`, `her` by exact match after stripping (fixed list in the script); keep borderline fragments such as `boy`, `of dying`, `my work` (user: Q5 = b). ADR 0002.
  - Strip leading/trailing whitespace from `situation` before any check (user: ok). ADR 0002.
  - `scripts/build_ed_situations.py` is renamed to `scripts/clean_ed.py` and holds the cleaning (user); output is `data/interim/prompt/ed_clean.csv` (user), same columns as before (`split, conv_id, emotion, situation, first_utterance`); the script prints how many rows each step dropped (user: ok). Doc delta: script name.
  - Steps run in order: strip, no-letter drop, lazy-list drop, cross-split drop, repeats. Cross-split runs before repeats: otherwise `My cat died.` (train sad, valid sad) collapses to 1 row and survives. ADR 0002.
- **Acceptance criteria:**
  - [x] `"  1 "` and `"2"` are dropped; `"Lies"` stays (`tests/test_clean_ed.py`).
  - [x] Two copies with one label become 1 row, the first in file order (same file).
  - [x] `sad, sad, lonely` becomes 1 `sad` row; `terrified, confident` drops both rows (same file).
  - [x] A text in train and valid with the same label drops both rows (same file).
  - [x] `C`, `I've got`, `her` are dropped; `boy` stays (same file).
  - [x] On real data: no `situation` without a letter, no repeated `situation`, no text in more than one `split` (pandas check on `ed_clean.csv` after `python scripts/clean_ed.py`; skipped if raw ED is absent).
  - [x] `python -m pytest -q` passes.
- **Doc deltas:**
  - New ADR `docs/adr/0002-ed-situation-cleaning-rules.md`: the cleaning rules and their order (strip; drop no-letter; drop `C`, `I've got`, `her`; drop texts in more than one split; one row per repeated text, winning label, ties dropped).
  - docs/ARCHITECTURE.md, Data layers: `build_ed_situations.py` renamed to `clean_ed.py`, output `prompt/ed_clean.csv`; silver scripts named `clean_*` clean one raw source, `build_*` pick from or join cleaned files. Delete the Status line "ED needs cleaning…".
  - README.md: script name `clean_ed.py` and output `ed_clean.csv` in the ED situations entry.
  - Each step is its own function in a `STEPS` list; `clean_situations` prints `<n> rows dropped: <step>` after each. On real data: 21 no letter, 3 lazy, 4 cross-split, 388 repeats; 24,850 → 24,434 rows. `transient`.
  - The winning-label step loops over text groups in Python (~10 s on real ED); fast enough for a one-off script, so not vectorised. `transient`.
  - The real-data check is a pytest test (skipped when raw ED is absent) that runs `main()` with `PROMPT_DIR` monkeypatched to a tmp dir; `clean_ed.py` keeps taking no arguments. `transient`.

### S5 — Delete stale datasets

- **Goal:** the lyrics files built on raw MuSe and the uncleaned `ed_situations.csv` are gone, so none can be mistaken for output of the new pipeline.
- **Blocked by:** S1, S2, S3, S4
- **Branch:** `feat/scripts-silver-clean-first`
- **Order on branch:** 5
- **Files:** none in git (`data/` is git-ignored). Deleted:
  - `data/raw/lrclib/muse_all_0-1000.jsonl` (fetched on raw MuSe)
  - `data/interim/lyrics/matched_lyrics_all.csv` (built from it, no `lang`)
  - `data/interim/lyrics/lyrics_with_muse_seeds.csv` (built on raw MuSe)
  - `data/interim/prompt/ed_situations.csv` (uncleaned; replaced by `ed_clean.csv`)
- **Seams:** none (file deletion only).
- **Decisions:**
  - Delete stale / to-be-replaced datasets; do not re-fetch. The user runs the fetch and rebuilds the lyrics files later (user). `transient`.
  - `data/interim/lyrics/muse_clean.csv` and `data/interim/prompt/ed_clean.csv` are not deleted: S1 and S4 write them in their real-data checks. `transient`.
  - Every other file in `data/` stays. `transient`.
- **Acceptance criteria:**
  - [ ] The four files above do not exist (`ls`).
  - [ ] `data/raw/muse/muse_v3.csv`, `data/raw/empatheticdialogues/*.csv`, `data/interim/lyrics/muse_clean.csv` and `data/interim/prompt/ed_clean.csv` exist (`ls`).
- **Doc deltas:** docs/ARCHITECTURE.md, Status: delete "The full-catalogue LRCLIB fetch has started (`muse_all_0-1000.jsonl` so far)."

## Human checks

- [ ] S1: open `data/interim/lyrics/muse_clean.csv`, find `spotify_id` `00Dfku0uAqsx21N8yxv9yk` (My Vitriol). Expected: one row, track "Always: Your Way" (the row with 6 emotion tags beats "Always Your Way" with 1), seeds `['driving', 'optimistic']`.
- [ ] S3, after your own fetch (`python scripts/fetch_lrclib.py`, `python scripts/build_matched_lyrics.py`, `python scripts/build_lyrics_with_muse_seeds.py`): read 10 random rows of `lyrics_with_muse_seeds.csv`. Expected: all English lyrics.
- [ ] S4: look up `I used to be afraid of the dark but now I am not so much, I had a nightlight for a long time` in `ed_clean.csv`. Expected: 1 row, `afraid` (raw: afraid ×5, angry, terrified). `Going roller coaster riding`: no row.

# MoodMix architecture

Current plan as of 2026-12-20. The full proposal and older designs are in [proposal/archive/](../proposal/archive/).

## Goal

A user describes how they feel in their own words ("I'm going through a breakup"). MoodMix returns songs that match that feeling, and shows the moods each song was matched on.

## Design: two encoders, one shared mood space

```
user prompt ──> Prompt encoder ──> prompt vector (N mood scores, 0–1) ─┐
                                                                       ├─> cosine similarity ──> ranked songs
song lyrics ──> Song encoder   ──> song vector   (N mood scores, 0–1) ─┘
```

- **Shared mood space.** The 8 GEMS dimensions (Zentner et al. 2008, transcendence dropped), in `GEMS_COLS` order: wonder, tenderness, nostalgia, peacefulness, power, joyful_activation, tension, sadness. Both encoders output one 0–1 score per mood, in the same order. Prompts and songs therefore line up without any paired prompt–song data, and each result can be explained ("matched on sadness + nostalgia").
- **Encoder layers (same on both sides).** A frozen sentence transformer (`all-MiniLM-L6-v2`, 384-dim embedding) followed by a small trained MLP head (384 → N, sigmoid). Only the head is trained.
- **Prompt encoder.** Trained on EmpatheticDialogues situations. Each situation's single emotion label is mapped to GEMS weights through `lookup_gems.csv`.
- **Song encoder.** Input is the song's lyrics. Labels are MuSe's seed mood words, mapped to GEMS weights through `lookup_gems.csv`. All seeds are kept, including sound words such as "crunchy", and results are reported per mood.
- **Long lyrics.** Split into stanzas, embed each stanza, mean-pool the embeddings. Max-pool is an ablation.
- **Seed words in lyrics.** Train once with seed words masked in the lyrics and once unmasked, then compare.
- **Baseline.** Zero-shot: cosine between the lyric embedding and each mood's definition embedding.
- **Calibration.** Align the two encoders' score scales so neither side scores systematically higher.
- **Matching.** Cosine similarity between the prompt vector and every song vector; return the top K.

## Catalogue scope

English songs from MuSe that have lyrics. Songs without lyrics, instrumentals and non-English songs are out of scope. Audio input is a stretch goal.

## Data sources

| Source | Role | Location |
|---|---|---|
| MuSe (Kaggle, CC BY 4.0) | Song catalogue (90,001 songs) and seed mood words as labels | `data/raw/muse/muse_v3.csv` |
| LRCLIB API (no key) | Lyrics, the song encoder's input | `data/raw/lrclib/*.jsonl` |
| Genius lyrics dump (Kaggle, carlosgdcj) | Fallback lyrics, only if a mood ends up short of songs | not fetched |
| Music4All (by request) | Second fallback | not requested |
| EmpatheticDialogues (CC BY-NC) | Prompt encoder training data, ~25k situations, 32 emotions | `data/raw/empatheticdialogues/` |
| NRC VAD Lexicon v2.1 (non-commercial research use, no redistribution) | Valence/arousal/dominance scores (−1..1) for 54,801 terms incl. multi-word | `data/mapping/lookup_vad_lexicon.txt` |

`data/` is git-ignored: datasets are downloaded locally (size and licences). Lyrics are copyrighted and are never republished in the repo, report or demo.

## Data layers and scripts

Scripts live in [scripts/](../scripts/) and run from the repo root. Shared paths and the sample definition (1,000 songs, seed 42) are in [common.py](../scripts/common.py).

**Bronze (`data/raw/`)**: raw downloads and API responses. MuSe and EmpatheticDialogues are plain downloads (see the README).

[fetch_lrclib.py](../scripts/fetch_lrclib.py) fetches LRCLIB lyrics for cleaned MuSe songs (`data/interim/lyrics/muse_clean.csv`, so `--start`/`--end` count cleaned row positions):

- `LrclibClient(cache, user_agent, delay, retries)`. `fetch_one(artist, track)` makes one `/api/search` call. `fetch_all(df)` needs columns `lastfm_url`, `artist`, `track`. It resumes from the cache file and retries error records.
- Primary key is `lastfm_url`, the only complete and unique MuSe column (`spotify_id` has 28,371 nulls and 974 duplicates).
- Record: `{lastfm_url, candidates: [all fields except plainLyrics, syncedLyrics, lyricsfile], matches: [{id, plainLyrics}]}`. `matches` holds every candidate whose normalised artist and title match and that has lyrics. Error record: `{lastfm_url, error}`.
- Bronze makes no choice between matches; silver does. Filtering to normalised matches avoids storing ~8 GB of full responses.
- CLI: `--sample N` or `--all`, plus optional `--start I --end J`. With no arguments it fetches the first 1,000 MuSe rows (`muse_all_0-1000.jsonl`). The output file is named by run, e.g. `muse_all_0-30000.jsonl`.

**Silver (`data/interim/`)**: cleaned, one row per entity. Song files go in `lyrics/`, prompt files in `prompt/`.

Scripts named `clean_*` clean one raw source; `build_*` pick from or join cleaned files.

- [clean_muse.py](../scripts/clean_muse.py) keeps one MuSe row per `spotify_id` (rules in ADR 0001). Writes `lyrics/muse_clean.csv` with the raw MuSe columns and row order; `lastfm_url` and non-null `spotify_id` are unique. It must run before `fetch_lrclib.py`, which reads this file.
- [build_matched_lyrics.py](../scripts/build_matched_lyrics.py) picks one lyrics text per song: the match whose word content most uploads agree on, with ties going to LRCLIB's search order. Adds `lang`, the `langdetect` code (seed 0). Writes `lyrics/matched_lyrics_<run>.csv`, named after the input (`muse_all_*.jsonl` gives `matched_lyrics_all.csv`), with `lastfm_url, artist_name, track_name, album_name, has_lyrics, n_matches, n_agree, lrclib_id, lyrics, lang`. `lang` is `unknown` when langdetect raises and empty when `has_lyrics` is False.
- [build_lyrics_with_muse_seeds.py](../scripts/build_lyrics_with_muse_seeds.py) keeps songs with English lyrics (`lang == "en"`; `unknown` is dropped) and adds cleaned MuSe's artist, track and seeds. A lyrics row whose `lastfm_url` is not in cleaned MuSe raises `ValueError`. Writes `lyrics/lyrics_with_muse_seeds_<run>.csv`, `<run>` taken from the `--lrclib` file name after `matched_lyrics_` (e.g. `lyrics_with_muse_seeds_all.csv`) (`lastfm_url, muse_artist, muse_track, lrclib_artist, lrclib_track, lrclib_album, lrclib_id, n_matches, n_agree, lyrics, seeds`).
- [clean_ed.py](../scripts/clean_ed.py) keeps the first utterance of each EmpatheticDialogues conversation and cleans the situations (rules and order in ADR 0002). Writes `prompt/ed_clean.csv` (`split, conv_id, emotion, situation, first_utterance`): no situation without a letter, none repeated, none in more than one split. ED length outliers, case and typos are kept as is.

**Mapping (`data/mapping/`)**: lookup tables are named `lookup_*` (`lookup_vad_lexicon.txt`, `lookup_vad_overrides.csv`, `lookup_gems.csv`); outputs are named `map_*`. `lookup_vad_overrides.csv` and `lookup_gems.csv` are committed (`.gitignore` ignores the rest of `data/`, including the lexicon).

- Both mappers subclass `common.Mapper` (abstract): class attributes `name` (`"vad"` or `"gems"`, used in output file names) and `cols` (vector component names, in vector order), and `to_vector(term)` returning the vector or `None`. They take loaded tables, not paths, so tests pass fixture tables. Callers build the mapper they need directly; there is no registry or `load()` classmethod.
- [mapper_vad.py](../scripts/mapper_vad.py): `load_lexicon`, `load_overrides`, `VadMapper(lexicon, overrides)` (`cols = VAD_COLS`); `to_vector` maps a seed or emotion to `(valence, arousal, dominance)`, usable as `Series.map(mapper.to_vector)`. Lookup order, first hit wins: exact, then every hyphen replaced by a space (`laid-back` to `laid back`), then override, else `None`. `VadMapper` raises `ValueError` if an override's `lexicon_term` is not in the lexicon.
- `lookup_vad_overrides.csv` (`term, lexicon_term`): 19 hand-written rows, each a seed with no lexicon entry and the lexicon word that stands in for it. `good-natured`, `elegiac` and `motoric` have no row and map to `None`.
- Scores stay on the lexicon's −1..1 scale. VAD is a 3-dim shared space, an alternative/baseline to the named-mood space (probably GEMS).
- Not done: no `parts_mean` (averaging the parts of a multi-part term gives wrong vectors, e.g. `child`+`like` valence 0.631 vs `childlike` 0.312), no lemmatisation or NLP library (inflected forms go through the overrides), no per-word vectors for lyrics or situation text.
- [mapper_gems.py](../scripts/mapper_gems.py): `GEMS_COLS`, `load_gems_table(path=LOOKUP_GEMS)` returns `{term: 8-tuple}` (columns read by name; `reason` is never read; no validation), `GemsMapper(table)` (`cols = GEMS_COLS`); `to_vector` maps a seed or emotion to the 8-tuple in `GEMS_COLS` order. Exact lookup only; a missing term or an all-zero row gives `None` (callers skip `None`). Not merged with `VadMapper`: its hyphen and override steps don't apply to an exact-match table. `LOOKUP_GEMS` is in `common.py`.
- `lookup_gems.csv` (`term`, the 8 GEMS columns, `reason`): one table for every MuSe seed and every ED emotion, one row per word (the 7 shared words `angry`, `anxious`, `confident`, `lonely`, `nostalgic`, `sad`, `sentimental` have one row; there are no separate tables per source). 301 rows: all 276 seeds and 32 emotions, sorted alphabetically by `term`. Terms are written as in MuSe's `seeds` and ED's `emotion` columns (lowercase, hyphens kept). Weights are hand-picked, each row sums to 1 (all-zero rows excepted), and each row's `reason` explains the split. Emotions with no GEMS counterpart get a soft mix instead of one forced dimension (e.g. `angry` is 0.7 tension, 0.3 power). `reason` is for human review only. Weights are never derived from VAD, which stays a separate baseline so the GEMS vs VAD comparison is independent.
- Dropped (all-zero rows, map to `None`): `disgusted` (no GEMS counterpart) and 16 sound or style seeds: circular, complex, crunchy, elaborate, exotic, greasy, hungry, knotty, literate, lyrical, mechanical, messy, narrative, ornate, serious, technical. The religious or spiritual seeds (`devotional`, `hymn-like`, `monastic`, `mystical`, `reverent`, `sacred`, `spiritual`) are split across wonder, peacefulness and tenderness because transcendence was dropped. The earlier 16-mood grouping (`data/interim/mood_clusters.csv`) is not used.
- [label_lyrics.py](../scripts/label_lyrics.py) and [label_prompts.py](../scripts/label_prompts.py) build the labelled datasets: `--mapper vad|gems`, `--input PATH`, `--output PATH`. Both build the chosen mapper with `load_mapper(name)` from [mappers.py](../scripts/mappers.py), whose `MAPPERS` registry also gives `--mapper` its choices; only that mapper's lookup data is loaded, so a GEMS run needs no lexicon. Output defaults to `data/mapping/map_<mapper>_<input stem>.csv` (git-ignored), e.g. `map_gems_lyrics_with_muse_seeds_all.csv`, `map_vad_ed_clean.csv`. Label columns are one float column per dimension (`mapper.cols`), not a tuple column. Rows whose label is `None` are dropped and the count is printed.
  - Lyrics (`label_lyrics(lyrics, mapper)`): columns `lastfm_url, lyrics, seeds, n_seeds, n_seeds_mapped` + `mapper.cols`. The label is the mean of the song's seed vectors (`mean_vector`, element-wise, `None` seeds skipped; all seeds count equally, no weighting). `n_seeds` is the seed list length as given (repeats counted); `n_seeds_mapped` counts seeds with a vector. `seeds` is written as the list's Python repr, as in `lyrics_with_muse_seeds_<run>.csv`. The mean lives in `label_lyrics.py`, not `common.py`, because only lyrics average.
  - Prompts (`label_prompts(ed, mapper)`): columns `split, conv_id, emotion, situation` + `mapper.cols`; `first_utterance` is not carried over. The label is `mapper.to_vector(emotion)`.
  - The labelled datasets carry the silver rows as they are: no ED cleaning (empty situations, conflicting repeats, train/test overlaps) and no MuSe de-duplication.

## Status and findings so far

- EDA on a 1,000-song sample: 59% of songs have LRCLIB lyrics and 54% have English lyrics (~49k songs if it holds). A hand check of 50 matches found all 50 correct. Coverage is skewed: ~87% for pop/rock, 44% for electronic, 4% for ambient.
- 55% of lyrics exceed the encoder's input length, hence stanza pooling.
- The mood space is fixed as the 8 GEMS dimensions, and all 276 seeds and 32 emotions have hand-picked weights in `lookup_gems.csv`. Whether each mood has enough songs and situations is still to be checked.

## Milestones

1. **Choose the moods.** Done: 8 GEMS dimensions, seeds and emotions mapped in `lookup_gems.csv`. Remaining: check each mood has enough songs and situations.
2. **Song encoder.** Fetch lyrics for the whole catalogue, filter to English, and train. It must beat the zero-shot baseline on held-out songs.
3. **Prompt encoder.** Train on ED situations with the emotions mapped to GEMS weights.
4. **Shared mood space.** Check that both encoders use the same mood order, and calibrate their score scales.
5. **Matching, evaluation and demo.** Build a test set of 50–100 realistic prompts with team-picked songs and measure precision@10. Build a demo with Spotify playlist export.

## Research questions

1. How useful are song labels and descriptions for judging a song's relevance to a user's prompt?
2. How far can an ML system meet a user's subjective requirements?
3. Can people's own descriptions of how they feel be matched to songs through a small set of named moods, without paired prompt–song examples?

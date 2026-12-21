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

- **Shared mood space.** About 10 named moods (e.g. sadness, nostalgia, tension, joy), each with a short definition. Both encoders output one 0–1 score per mood, in the same order. Prompts and songs therefore line up without any paired prompt–song data, and each result can be explained ("matched on sadness + nostalgia").
- **Encoder layers (same on both sides).** A frozen sentence transformer (`all-MiniLM-L6-v2`, 384-dim embedding) followed by a small trained MLP head (384 → N, sigmoid). Only the head is trained.
- **Prompt encoder.** Trained on EmpatheticDialogues situations. Each situation's single emotion label is mapped onto our moods.
- **Song encoder.** Input is the song's lyrics. Labels are MuSe's seed mood words, grouped into our moods. All seeds are kept, including sound words such as "crunchy", and results are reported per mood.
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
| NRC VAD Lexicon v2.1 (non-commercial research use, no redistribution) | Valence/arousal/dominance scores (−1..1) for 54,801 terms incl. multi-word | `data/mapping/map_vad_lexicon.txt` |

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
- [build_lyrics_with_muse_seeds.py](../scripts/build_lyrics_with_muse_seeds.py) keeps songs with English lyrics (`lang == "en"`; `unknown` is dropped) and adds cleaned MuSe's artist, track and seeds. A lyrics row whose `lastfm_url` is not in cleaned MuSe raises `ValueError`. Writes `lyrics/lyrics_with_muse_seeds.csv` (`lastfm_url, muse_artist, muse_track, lrclib_artist, lrclib_track, lrclib_album, lrclib_id, n_matches, n_agree, lyrics, seeds`).
- [clean_ed.py](../scripts/clean_ed.py) keeps the first utterance of each EmpatheticDialogues conversation and cleans the situations (rules and order in ADR 0002). Writes `prompt/ed_clean.csv` (`split, conv_id, emotion, situation, first_utterance`): no situation without a letter, none repeated, none in more than one split. ED length outliers, case and typos are kept as is.

**Mapping (`data/mapping/`)**: lookup tables, files named `map_*`. Only `map_vad_overrides.csv` is committed (`.gitignore` ignores the rest of `data/`, including the lexicon).

- [map_vad.py](../scripts/map_vad.py): `load_lexicon`, `load_overrides`, `make_vad_mapper(lexicon, overrides)` returns a function from a seed or emotion to `(valence, arousal, dominance)`, usable in `Series.map` / `Series.apply`. Lookup order, first hit wins: exact, then every hyphen replaced by a space (`laid-back` to `laid back`), then override, else `None`. `make_vad_mapper` raises `ValueError` if an override's `lexicon_term` is not in the lexicon.
- `map_vad_overrides.csv` (`term, lexicon_term`): 19 hand-written rows, each a seed with no lexicon entry and the lexicon word that stands in for it. `good-natured`, `elegiac` and `motoric` have no row and map to `None`.
- Scores stay on the lexicon's −1..1 scale. VAD is a 3-dim shared space, an alternative/baseline to the named-mood space (probably GEMS).
- Not done: no `parts_mean` (averaging the parts of a multi-part term gives wrong vectors, e.g. `child`+`like` valence 0.631 vs `childlike` 0.312), no lemmatisation or NLP library (inflected forms go through the overrides), no per-word vectors for lyrics or situation text. No build script or output tables yet; the function only.

## Status and findings so far

- EDA on a 1,000-song sample: 59% of songs have LRCLIB lyrics and 54% have English lyrics (~49k songs if it holds). A hand check of 50 matches found all 50 correct. Coverage is skewed: ~87% for pop/rock, 44% for electronic, 4% for ambient.
- 55% of lyrics exceed the encoder's input length, hence stanza pooling.
- A first grouping of the 276 MuSe seeds and 32 ED emotions gives 16 candidate moods. Some have songs but no situations, or too few songs. These still need merging down to ~10.

## Milestones

1. **Choose the moods.** Finish the EDA and group seeds and emotions into ~10 defined moods with enough songs and situations for each.
2. **Song encoder.** Fetch lyrics for the whole catalogue, filter to English, and train. It must beat the zero-shot baseline on held-out songs.
3. **Prompt encoder.** Map ED emotions onto the moods and train.
4. **Shared mood space.** Check that both encoders use the same mood order, and calibrate their score scales.
5. **Matching, evaluation and demo.** Build a test set of 50–100 realistic prompts with team-picked songs and measure precision@10. Build a demo with Spotify playlist export.

## Research questions

1. How useful are song labels and descriptions for judging a song's relevance to a user's prompt?
2. How far can an ML system meet a user's subjective requirements?
3. Can people's own descriptions of how they feel be matched to songs through a small set of named moods, without paired prompt–song examples?

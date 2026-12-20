# mood-playlist

**DAP EDA Notebooks:** [proposal/DAP_IEDA_Template.ipynb](proposal/DAP_IEDA_Template.ipynb) (main EDA) [proposal/FAILED_edas.ipynb](proposal/FAILED_edas.ipynb) (failed Last.fm tag fetch) and [proposal/explorations_eda.ipynb](proposal/explorations_eda.ipynb) (coverage of Spotify audio features, AcousticBrainz and the Million Playlist Dataset; needs `kagglehub`). [proposal/acousticbrainz_eda.ipynb](proposal/acousticbrainz_eda.ipynb) explores every AcousticBrainz field for the 1,000-song lyrics sample (needs `pyarrow`).
## Setup

```sh
pip install -r requirements.txt
```

## Data

### Bronze

Run from repo root:

**MuSe** ([Kaggle](https://www.kaggle.com/datasets/cakiki/muse-the-musical-sentiment-dataset)). Gives `data/raw/muse/muse_v3.csv`.

```sh
kaggle datasets download cakiki/muse-the-musical-sentiment-dataset -p data/raw/muse --unzip
```

**EmpatheticDialogues** ([GitHub](https://github.com/facebookresearch/EmpatheticDialogues)). Gives `data/raw/empatheticdialogues/{train,valid,test}.csv`.

```sh
mkdir -p data/raw
curl -L https://dl.fbaipublicfiles.com/parlai/empatheticdialogues/empatheticdialogues.tar.gz | tar -xz -C data/raw
```

**LRCLIB** ([API](https://lrclib.net), no key). Needs cleaned MuSe first: run `python scripts/clean_muse.py` (`--muse PATH`, default `data/raw/muse/muse_v3.csv`; `--output PATH`, default `data/interim/lyrics/muse_clean.csv`), which keeps one row per `spotify_id`. Searches LRCLIB for each cleaned MuSe song and appends to a file in `data/raw/lrclib/` named by the run: `muse_sample1000.jsonl`, `muse_all.jsonl`, and so on. About 1 song per second; re-runs skip cached songs and retry failed ones.

```sh
python scripts/fetch_lrclib.py               # first 1,000 cleaned MuSe rows -> muse_all_0-1000.jsonl
python scripts/fetch_lrclib.py --sample 1000 # 1,000-song random sample (seed 42) -> muse_sample1000.jsonl
python scripts/fetch_lrclib.py --all         # all 89,027 cleaned songs
```

`--start I --end J` (row positions, end excluded; `--all` is implied when `--sample` is not given). The range is added to the file name, e.g. `muse_all_0-30000.jsonl`:

```sh
python scripts/fetch_lrclib.py --all --start 0 --end 30000
```

### Silver

Run from repo root, after Bronze. Each dataset is cleaned and joined with its own labels.

#### Lyrics

Song files, written to `data/interim/lyrics/`.

**Matched lyrics.** Picks one LRCLIB lyrics text per MuSe song: the one most uploads agree on. Adds a `lang` column (`langdetect`). Writes `matched_lyrics_<run>.csv`, named after the input (`muse_all_*.jsonl` gives `matched_lyrics_all.csv`). Takes `--input PATH` (a path or quoted glob, default `data/raw/lrclib/muse_all_*.jsonl`) and `--output PATH`.

```sh
python scripts/build_matched_lyrics.py                                                 # all data/raw/lrclib/muse_all_*.jsonl files
python scripts/build_matched_lyrics.py --input data/raw/lrclib/muse_all_0-1000.jsonl   # one file
```

**Lyrics with MuSe seeds.** Needs matched lyrics first. Keeps English songs with lyrics and adds MuSe's artist, track and seeds next to LRCLIB's artist, track and album. Writes `lyrics_with_muse_seeds.csv`. Takes `--lrclib PATH` (default `data/interim/lyrics/matched_lyrics_all.csv`), `--muse PATH` (default `data/interim/lyrics/muse_clean.csv`) and `--output PATH`.

```sh
python scripts/build_lyrics_with_muse_seeds.py   # defaults
python scripts/build_lyrics_with_muse_seeds.py --lrclib data/interim/lyrics/matched_lyrics_all_0-1000.csv --muse data/interim/lyrics/muse_clean.csv --output data/interim/lyrics/lyrics_with_muse_seeds_0-1000.csv
```

#### Prompt

Prompt files, written to `data/interim/prompt/`.

**ED situations.** Keeps the first utterance of each EmpatheticDialogues conversation and cleans the situations. Writes `ed_clean.csv`. Takes no arguments; prints how many rows each step dropped.

```sh
python scripts/clean_ed.py
```

### Mapping

Lookup tables in `data/mapping/` start with `lookup_`; outputs start with `map_`. `scripts/map_vad.py` maps a MuSe seed or an ED emotion to a `(valence, arousal, dominance)` tuple from the NRC VAD Lexicon v2.1 (scores −1..1). The lexicon is not in the repo (licence: do not redistribute). Download `NRC-VAD-Lexicon-v2.1.zip` from [saifmohammad.com](https://saifmohammad.com/WebPages/nrc-vad.html) and copy `NRC-VAD-Lexicon-v2.1.txt` to `data/mapping/lookup_vad_lexicon.txt`. The 19 hand-written overrides in `data/mapping/lookup_vad_overrides.csv` (columns `term, lexicon_term`) are committed. A term with no lexicon entry and no override maps to `None`.

```python
vad = VadMapper(load_lexicon(), load_overrides())
ed["vad"] = ed["emotion"].map(vad.to_vector)
muse["seed_vads"] = muse["seeds"].apply(lambda seeds: [vad.to_vector(s) for s in seeds])
```

`scripts/map_gems.py` maps a seed or an emotion to 8 GEMS weights (wonder, tenderness, nostalgia, peacefulness, power, joyful_activation, tension, sadness; transcendence dropped) from the hand-written `data/mapping/lookup_gems.csv` (committed). One table holds all 276 MuSe seeds and 32 ED emotions, one row per word; `reason` explains each row and is not read. An all-zero row or a term not in the table maps to `None`.

```python
gems = GemsMapper(load_gems_table())
ed["gems"] = ed["emotion"].map(gems.to_vector)
muse["seed_gems"] = muse["seeds"].apply(lambda seeds: [gems.to_vector(s) for s in seeds])
```

#### Labelled datasets

`label_lyrics.py` and `label_prompts.py` write the silver data with a VAD or GEMS label. Both take `--mapper vad|gems` (required), `--input PATH` and `--output PATH`. The default output is `data/mapping/map_<mapper>_<input stem>.csv` (git-ignored). A GEMS run needs no lexicon.

- `label_lyrics.py`: input defaults to `data/interim/lyrics/lyrics_with_muse_seeds.csv`. Each song is labelled with the mean of its seeds' vectors, skipping unmapped seeds. Output columns: `lastfm_url, lyrics, seeds, n_seeds, n_seeds_mapped` + the mapper's columns. Songs with no mapped seed are dropped and the count is printed.
- `label_prompts.py`: input defaults to `data/interim/prompt/ed_situations.csv`. Each situation is labelled with its emotion's vector. Output columns: `split, conv_id, emotion, situation` + the mapper's columns. Situations whose emotion maps to `None` are dropped and the count is printed.

```sh
python scripts/label_lyrics.py --mapper gems    # data/mapping/map_gems_lyrics_with_muse_seeds.csv
python scripts/label_prompts.py --mapper vad    # data/mapping/map_vad_ed_situations.csv
```

## EDA

[proposal/DAP_IEDA_Template.ipynb](proposal/DAP_IEDA_Template.ipynb) runs top to bottom from `proposal/`. It needs `pandas`, `numpy`, `matplotlib` and `langdetect`. The failed Last.fm tag fetch is kept in [proposal/FAILED_edas.ipynb](proposal/FAILED_edas.ipynb).

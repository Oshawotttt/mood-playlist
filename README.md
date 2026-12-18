# mood-playlist

**DAP EDA Notebooks:** [proposal/DAP_IEDA_Template.ipynb](proposal/DAP_IEDA_Template.ipynb) (main EDA) [proposal/FAILED_edas.ipynb](proposal/FAILED_edas.ipynb) (failed Last.fm tag fetch) and [proposal/explorations_eda.ipynb](proposal/explorations_eda.ipynb) (coverage of Spotify audio features, AcousticBrainz and the Million Playlist Dataset; needs `kagglehub`). [proposal/acousticbrainz_eda.ipynb](proposal/acousticbrainz_eda.ipynb) explores every AcousticBrainz field for the 1,000-song lyrics sample (needs `pyarrow`).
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

**LRCLIB** ([API](https://lrclib.net), no key). Needs MuSe first. Searches LRCLIB for each MuSe song and appends to a file in `data/raw/lrclib/` named by the run: `muse_sample1000.jsonl`, `muse_all.jsonl`, and so on. About 1 song per second; re-runs skip cached songs and retry failed ones.

```sh
python scripts/fetch_lrclib.py              # 1,000-song sample (seed 42)
python scripts/fetch_lrclib.py --sample 200 # first 200 songs of the same sample
python scripts/fetch_lrclib.py --all        # all 90,001 songs
```

`--start I --end J` (row positions, end excluded). The range is added to the file name, e.g. `muse_all_0-30000.jsonl`:

```sh
python scripts/fetch_lrclib.py --all --start 0 --end 30000
```

## EDA

[proposal/DAP_IEDA_Template.ipynb](proposal/DAP_IEDA_Template.ipynb) runs top to bottom from `proposal/`. It needs `pandas`, `numpy`, `matplotlib` and `langdetect`. The failed Last.fm tag fetch is kept in [proposal/FAILED_edas.ipynb](proposal/FAILED_edas.ipynb).

# Test fixtures

Small copies of real files from `data/`, laid out the same way (`raw/`, `interim/`, `processed/`). Song text is copyrighted and `data/` is not committed, so lyrics are replaced with dummy text. Every other field is copied unchanged.

Rebuild with `python tests/fixtures/make_fixtures.py` (needs the real files in `data/`).

| Fixture | Source | Dummied |
|---|---|---|
| `raw/lrclib/muse_all_sample.jsonl` | 4 records from `data/raw/lrclib/muse_all_0-1000.jsonl` | `matches[].plainLyrics`. Uploads with the same words (by `word_key`) get the same dummy text, so the vote in `best_match` picks the same upload as on the real data. |
| `mapping/lookup_vad_lexicon_sample.txt` | Made up, not from the real NRC VAD file (the lexicon must not be redistributed) | Terms and scores are invented. |
| `mapping/lookup_vad_overrides_sample.csv` | Made up | Terms and targets are invented. |
| `mapping/lookup_gems_sample.csv` | Made up | Terms and weights are invented. GEMS columns are in a different order from `GEMS_COLS` (tension first) so `test_exact` proves columns are read by name. `glimmery` and `glowish` differ only in `reason`; `humdrum` is the all-zero row. |
| `interim/lyrics/lyrics_with_muse_seeds_sample.csv` | Made up, in the shape of `data/interim/lyrics/lyrics_with_muse_seeds.csv` | Everything; lyrics are dummy text. Seeds are real `lookup_gems.csv` terms so `main` runs on the committed table: song a has two mapped seeds and the all-zero `crunchy`, song c has no mapped seed and is dropped. |
| `interim/prompt/ed_situations_sample.csv` | Made up, in the shape of `data/interim/prompt/ed_situations.csv` | Everything. Emotions are real ED labels so `main` runs on the committed `lookup_gems.csv`: `disgusted` is the all-zero row and is dropped. |

`processed/` is empty for now.

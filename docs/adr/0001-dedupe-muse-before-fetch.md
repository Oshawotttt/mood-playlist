# De-duplicate MuSe by spotify_id before the LRCLIB fetch

MuSe lists the same song several times under slightly different titles (974 duplicate `spotify_id` rows). `clean_muse.py` keeps one row per `spotify_id`: `seeds` is the union of the group's seeds, and the other columns come from the row with the most `number_of_emotion_tags` (tie: first in file order). Rows with no `spotify_id` are never merged. The LRCLIB fetch reads this cleaned MuSe, so `--start`/`--end` count cleaned row positions and `clean_muse.py` must run before the fetch.

## Consequences

- Bronze lyrics files fetched on raw MuSe are not compatible with cleaned MuSe: `build_lyrics_with_muse_seeds.py` raises `ValueError` for a lyrics row whose `lastfm_url` is not in cleaned MuSe.

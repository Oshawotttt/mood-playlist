import argparse
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from common import LYRICS_DIR
from fetch_lrclib import LRCLIB_DIR


def lyric_matches(record):
    return [m for m in record.get("matches") or [] if (m.get("plainLyrics") or "").strip()]


def word_key(text):
    return " ".join(re.findall(r"[a-z0-9']+", text.lower()))


def best_match(record):
    """Return the match whose words most uploads agree on; ties go to LRCLIB's search order."""
    matches = lyric_matches(record)
    if not matches:
        return None
    votes = Counter(word_key(m["plainLyrics"]) for m in matches)
    return max(matches, key=lambda m: votes[word_key(m["plainLyrics"])])


def load_records(input_glob):
    records = {}
    for path in sorted(LRCLIB_DIR.glob(input_glob)):
        with path.open(encoding="utf-8") as f:
            for record in map(json.loads, f):
                records[record["lastfm_url"]] = record
    if not records:
        raise FileNotFoundError(f"no records in {LRCLIB_DIR / input_glob}")
    return records


def candidate(record, lrclib_id):
    return next((c for c in record.get("candidates") or [] if c.get("id") == lrclib_id), {})


def to_row(record):
    match = best_match(record)
    keys = [word_key(m["plainLyrics"]) for m in lyric_matches(record)]
    picked = candidate(record, match["id"]) if match else {}
    return {"lastfm_url": record["lastfm_url"],
            "artist_name": picked.get("artistName"),
            "track_name": picked.get("trackName"),
            "album_name": picked.get("albumName"),
            "has_lyrics": match is not None,
            "n_matches": len(keys),
            "n_agree": keys.count(word_key(match["plainLyrics"])) if match else 0,
            "lrclib_id": match["id"] if match else None,
            "lyrics": match["plainLyrics"].strip() if match else None}


def default_output(input_glob):
    """muse_all_0-1000.jsonl -> matched_lyrics_all_0-1000.csv; wildcards are dropped, so muse_all_*.jsonl -> matched_lyrics_all.csv."""
    run = Path(input_glob).stem.removeprefix("muse_")
    run = re.sub(r"[*?]", "", run).strip("_-")
    return LYRICS_DIR / f"matched_lyrics_{run}.csv"


def parse_args():
    parser = argparse.ArgumentParser(description="Pick one LRCLIB lyrics text per MuSe song.")
    parser.add_argument("--input", default="muse_all_*.jsonl", help="file name or glob of bronze files under data/raw/lrclib")
    parser.add_argument("--output", type=Path, help="default: named after --input, e.g. matched_lyrics_all.csv")
    return parser.parse_args()


def main():
    args = parse_args()
    records = load_records(args.input)
    errors = [r for r in records.values() if "error" in r]
    rows = pd.DataFrame([to_row(r) for r in records.values() if "error" not in r])
    rows["lrclib_id"] = rows["lrclib_id"].astype("Int64")

    out = args.output or default_output(args.input)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(out, index=False)
    print(f"{rows['has_lyrics'].sum():,}/{len(rows):,} songs have lyrics, "
          f"{len(errors):,} skipped as fetch errors -> {out}")


if __name__ == "__main__":
    main()

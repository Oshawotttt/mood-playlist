import argparse
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from urllib.error import HTTPError, URLError

from common import MUSE_CLEAN_CSV, RAW, SAMPLE_SEED, SAMPLE_SIZE, load_muse, muse_sample

LRCLIB_DIR = RAW / "lrclib"
LYRIC_FIELDS = {"plainLyrics", "syncedLyrics", "lyricsfile"}
REQUIRED_COLS = ["lastfm_url", "artist", "track"]
DEFAULT_RANGE = (0, 1000)  # with no arguments: the first 1,000 cleaned MuSe rows, as muse_all_0-1000.jsonl


def norm(name):
    name = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"\(.*?\)|\[.*?\]| - .*$", "", name)
    return re.sub(r"[^a-z0-9]+", " ", name).strip()


def is_match(candidate, artist, track):
    """True if an LRCLIB candidate has the same normalized artist and track and non-empty plain lyrics."""
    return (norm(candidate.get("artistName") or "") == norm(artist)
            and norm(candidate.get("trackName") or "") == norm(track)
            and bool((candidate.get("plainLyrics") or "").strip()))


def without_lyrics(candidate):
    return {k: v for k, v in candidate.items() if k not in LYRIC_FIELDS}


def check_columns(songs):
    missing = [c for c in REQUIRED_COLS if c not in songs.columns]
    if missing:
        raise ValueError(f"songs is missing columns: {missing}")


class LrclibClient:
    def __init__(self, cache=LRCLIB_DIR / f"muse_sample{SAMPLE_SIZE}.jsonl", user_agent="MoodMix-student-project/0.1", delay=1.0, retries=5):
        self.cache = cache
        self.user_agent = user_agent
        self.delay = delay
        self.retries = retries

    def fetch_one(self, artist, track):
        query = urllib.parse.urlencode({"artist_name": artist, "track_name": track})
        request = urllib.request.Request(f"https://lrclib.net/api/search?{query}",
                                         headers={"User-Agent": self.user_agent})
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(request, timeout=30) as r:
                    return json.load(r)
            except HTTPError as e:
                error = {"error": e.code}
                if e.code < 500 and e.code != 429:
                    return error
            except (URLError, TimeoutError, ValueError) as e:
                error = {"error": -1, "message": str(e)}
            time.sleep(2 ** attempt)
        return error

    def to_record(self, row, response):
        if isinstance(response, dict):
            return {"lastfm_url": row.lastfm_url, **response}
        matches = [{"id": c.get("id"), "plainLyrics": c["plainLyrics"]}
                   for c in response if is_match(c, row.artist, row.track)]
        return {"lastfm_url": row.lastfm_url,
                "candidates": [without_lyrics(c) for c in response],
                "matches": matches}

    def cached_keys(self):
        if not self.cache.exists():
            return set()
        with self.cache.open(encoding="utf-8") as f:
            records = {r["lastfm_url"]: r for r in map(json.loads, f)}
        return {k for k, r in records.items() if "error" not in r}

    def fetch_all(self, songs):
        check_columns(songs)
        done = self.cached_keys()
        todo = songs[~songs["lastfm_url"].isin(done)]
        self.cache.parent.mkdir(parents=True, exist_ok=True)
        with self.cache.open("a", encoding="utf-8") as f:
            for i, row in enumerate(todo.itertuples(), 1):
                started = time.monotonic()
                record = self.to_record(row, self.fetch_one(row.artist, row.track))
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()
                if i % 100 == 0:  # progress update every 100 songs
                    print(f"{i}/{len(todo)} fetched")
                # rate limit: at most one request per self.delay seconds
                time.sleep(max(0, self.delay - (time.monotonic() - started)))
        print(f"{len(songs) - len(todo):,} already cached, {len(todo):,} fetched now -> {self.cache}")


def parse_args():
    parser = argparse.ArgumentParser(description="Fetch LRCLIB lyrics for MuSe songs.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", type=int, metavar="N", help=f"random sample of N songs (seed {SAMPLE_SEED})")
    mode.add_argument("--all", action="store_true")
    parser.add_argument("--start", type=int, metavar="I")
    parser.add_argument("--end", type=int, metavar="J")
    args = parser.parse_args()
    if args.sample is None and not args.all and args.start is None and args.end is None:
        args.start, args.end = DEFAULT_RANGE
    return args


def select_songs(args):
    """Return the songs to fetch and the cache file name for them. Reads cleaned MuSe (run clean_muse.py first),
    so --start/--end count cleaned row positions."""
    muse = load_muse(MUSE_CLEAN_CSV)
    songs = muse if args.sample is None else muse_sample(muse, args.sample)
    name = "muse_all" if args.sample is None else f"muse_sample{args.sample}"
    if args.start is None and args.end is None:
        return songs, name
    start = args.start or 0
    end = len(songs) if args.end is None else min(args.end, len(songs))
    return songs.iloc[start:end], f"{name}_{start}-{end}"


def main():
    songs, name = select_songs(parse_args())
    LrclibClient(cache=LRCLIB_DIR / f"{name}.jsonl").fetch_all(songs)


if __name__ == "__main__":
    main()

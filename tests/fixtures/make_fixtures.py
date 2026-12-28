"""Rebuild the test fixtures from the real files in data/, with copyrighted text replaced.

Run from the repo root: python tests/fixtures/make_fixtures.py
"""
import json
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
sys.path.insert(0, str(FIXTURES.parents[1] / "scripts"))

from build_matched_lyrics import word_key  # noqa: E402
from common import RAW  # noqa: E402

LRCLIB_SOURCE = RAW / "lrclib" / "muse_all_0-1000.jsonl"
LRCLIB_FIXTURE = FIXTURES / "raw" / "lrclib" / "muse_all_sample.jsonl"
LRCLIB_URLS = [  # one record per case the tests need, in this order
    "https://www.last.fm/music/eminem/_/%2527till%2bi%2bcollapse",  # 20 matches, first is a minority version
    "https://www.last.fm/music/mudvayne/_/lethal%2bdosage",          # 1 match
    "https://www.last.fm/music/beck/_/mutherfuker",                  # no candidates
    "https://www.last.fm/music/the%2bstooges/_/l.a.%2bblues",        # candidates, no name match
]


def dummy_lyrics(record):
    """Replace each match's plainLyrics; uploads with the same words get the same dummy text."""
    versions = {}
    for m in record["matches"]:
        n = versions.setdefault(word_key(m["plainLyrics"]), len(versions) + 1)
        m["plainLyrics"] = f"\nDummy lyrics, version {n}\nSecond line of version {n}\n"
    return record


def main():
    with LRCLIB_SOURCE.open(encoding="utf-8") as f:
        records = {r["lastfm_url"]: r for r in map(json.loads, f)}
    LRCLIB_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    with LRCLIB_FIXTURE.open("w", encoding="utf-8") as f:
        for url in LRCLIB_URLS:
            f.write(json.dumps(dummy_lyrics(records[url]), ensure_ascii=False) + "\n")
    print(f"wrote {len(LRCLIB_URLS)} records -> {LRCLIB_FIXTURE}")


if __name__ == "__main__":
    main()

"""Print the raw entries of a few feeds, to see why items are filtered out. Run from the "Probe feeds" workflow."""
import sys
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import canonical, clean, fetch_feed, published_of  # noqa: E402

URLS = [
    "https://tools.cdc.gov/api/v2/resources/media/285676.rss",
    "https://tools.cdc.gov/api/v2/resources/media/342778.rss",
]
for url in URLS:
    status, ctype, body = fetch_feed(url)
    p = feedparser.parse(body)
    print(f"\\n== {url} status {status}, {len(p.entries)} entries")
    ents = sorted(p.entries, key=lambda e: published_of(e) or 0, reverse=True) if all(published_of(e) for e in p.entries) else p.entries
    for e in ents[:6]:
        print("  title:", repr(clean(e.get("title"), 120)))
        print("  link :", e.get("link"), "| canonical:", canonical(e.get("link") or ""))
        print("  date :", published_of(e), "| keys:", sorted(e.keys())[:12])

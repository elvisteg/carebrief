"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
import time
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

from urllib.parse import quote

from signals import US_JURISDICTIONS  # noqa: E402

QUERY = '"{}" (outbreak OR "health department" OR measles OR salmonella OR "bird flu") when:7d'
CANDIDATES = {
    "Google News, one query per US state": [
        "https://news.google.com/rss/search?q=" + quote(QUERY.format(name)) + "&hl=en-US&gl=US&ceid=US:en"
        for name in US_JURISDICTIONS
    ],
}

for group, urls in CANDIDATES.items():
    print(f"\n== {group}")
    for url in urls:
        time.sleep(1.0)  # be gentle: 52 requests in a row
        try:
            status, ctype, body = fetch_feed(url)
            if status != 200:
                print(f"  HTTP {status}  {url}")
                continue
            p = feedparser.parse(body)
            if not p.entries:
                print(f"  NO ENTRIES ({ctype})  {url}")
                continue
            dates = [d for d in (published_of(e) for e in p.entries) if d]
            newest = max(dates).strftime("%Y-%m-%d") if dates else "no dates"
            title = p.entries[0].get("title", "")[:70]
            print(f"  OK {len(p.entries)} entries, newest {newest}  {url}\n      e.g. {title}")
        except Exception as exc:
            print(f"  ERROR {str(exc)[:80]}  {url}")

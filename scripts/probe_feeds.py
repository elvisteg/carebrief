"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

CANDIDATES = {
    "Public hashtags (Mastodon)": [
        "https://mastodon.social/tags/outbreak.rss",
        "https://mastodon.social/tags/measles.rss",
        "https://mastodon.social/tags/h5n1.rss",
        "https://mastodon.social/tags/cholera.rss",
    ],
    "Personal blog tag feeds": [
        "https://en.wordpress.com/tag/outbreak/feed/",
        "https://wordpress.com/tag/measles/feed/",
        "https://www.tumblr.com/tagged/outbreak/rss",
        "https://medium.com/feed/tag/outbreak",
        "https://medium.com/feed/tag/epidemiology",
        "https://www.blogger.com/feeds/posts/default/-/outbreak",
    ],
    "Individual expert newsletters": [
        "https://yourlocalepidemiologist.substack.com/feed",
        "https://www.outbreakoutlook.com/feed",
        "https://erictopol.substack.com/feed",
        "https://www.forceofinfection.com/feed",
    ],
    "Other social": [
        "https://bsky.app/profile/cidrap.umn.edu/rss",
        "https://www.reddit.com/r/epidemiology/.rss",
        "https://lemmy.world/feeds/c/medicine.xml?sort=New",
    ],
}

for group, urls in CANDIDATES.items():
    print(f"\n== {group}")
    for url in urls:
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

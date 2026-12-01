"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
import time
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

CANDIDATES = {
    "Official / international": [
        "https://travel.state.gov/_res/rss/TAsTWs.xml",
        "https://reliefweb.int/updates/rss.xml",
        "https://reliefweb.int/disasters/rss.xml",
        "https://news.un.org/feed/subscribe/en/news/topic/peace-and-security/feed/rss.xml",
        "https://news.un.org/feed/subscribe/en/news/topic/climate-change/feed/rss.xml",
        "https://www.epa.gov/newsreleases/search/rss",
        "https://www.epa.gov/rss/epa-news-releases.xml",
        "https://www.cloudflarestatus.com/history.rss",
        "https://www.crisisgroup.org/rss",
        "https://www.gdacs.org/xml/rss.xml",
    ],
    "News searches": [
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28war+OR+airstrike+OR+%22armed+conflict%22+OR+ceasefire+OR+offensive%29+killed+when%3A2d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28protest+OR+protesters+OR+riot+OR+unrest+OR+curfew%29+police+when%3A2d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28strike+OR+walkout+OR+%22on+strike%22%29+%28nurses+OR+workers+OR+union+OR+hospital%29+when%3A3d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28%22gang+violence%22+OR+%22mass+shooting%22+OR+%22shooting+spree%22+OR+carjacking+OR+%22crime+wave%22%29+when%3A2d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28%22global+outage%22+OR+%22nationwide+outage%22+OR+%22widespread+outage%22+OR+%22systems+down%22+OR+%22IT+outage%22%29+when%3A2d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28%22air+quality+alert%22+OR+%22boil+water%22+OR+%22chemical+spill%22+OR+%22toxic+leak%22+OR+%22water+contamination%22+OR+smog%29+when%3A3d",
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
            print(f"  OK {len(p.entries)} entries, newest {newest}  {url}")
            for e in p.entries[:4]:
                print('      e.g. ' + e.get('title', '')[:110])
        except Exception as exc:
            print(f"  ERROR {str(exc)[:80]}  {url}")

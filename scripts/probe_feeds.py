"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

CANDIDATES = {
    "WHO Disease Outbreak News": [
        "https://www.who.int/rss-feeds/disease-outbreak-news-english.xml",
        "https://www.who.int/feeds/entity/don/en/rss.xml",
        "https://www.who.int/feeds/entity/csr/don/en/rss.xml",
        "https://www.who.int/rss-feeds/news-english.xml",
    ],
    "CMS Newsroom": [
        "https://www.cms.gov/newsroom/rss.xml",
        "https://www.cms.gov/newsroom/press-releases/rss.xml",
        "https://www.cms.gov/about-cms/contact/newsroom/rss.xml",
        "https://www.cms.gov/rss/newsroom",
    ],
    "ProMED": [
        "https://promedmail.org/feed/",
        "https://www.promedmail.org/feed/",
        "https://promedmail.org/rss/",
        "https://promedmail.org/promed-posts/feed/",
    ],
    "CDC Health Alert Network": [
        "https://tools.cdc.gov/api/v2/resources/media/404952.rss",
        "https://www2c.cdc.gov/podcasts/createrss.asp?c=19&t=r",
        "https://www.cdc.gov/han/rss.xml",
        "https://emergency.cdc.gov/han/rss.xml",
    ],
    "HHS News": [
        "https://www.hhs.gov/rss/news.xml",
        "https://www.hhs.gov/about/news/rss.xml",
    ],
    "Other candidates": [
        "https://www.statnews.com/feed/",
        "https://www.medpagetoday.com/rss/headlines.xml",
        "https://www.cidrap.umn.edu/news/rss",
        "https://www.paho.org/en/rss.xml",
        "https://www.afro.who.int/rss/news.xml",
        "https://africacdc.org/feed/",
        "https://www.healthaffairs.org/action/showFeed?type=etoc&feed=rss&jc=forefront",
        "https://www.beckershospitalreview.com/rss/",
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

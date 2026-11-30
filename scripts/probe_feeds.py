"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

CANDIDATES = {
    "US federal and national": [
        "https://tools.cdc.gov/api/v2/resources/media/132608.rss",
        "https://www.cdc.gov/media/rss.htm",
        "https://emergency.cdc.gov/han/rss.asp",
        "https://www.cidrap.umn.edu/news/feed",
        "https://www.cidrap.umn.edu/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/food-safety-recalls/rss.xml",
        "https://www.usda.gov/rss/latest-releases.xml",
        "https://www.fsis.usda.gov/fsis-content/rss/recalls.xml",
        "https://www.aphis.usda.gov/rss/rss.xml",
    ],
    "State health departments": [
        "https://www.dshs.texas.gov/news-alerts/rss",
        "https://www.dshs.texas.gov/news/rss.xml",
        "https://www.cdph.ca.gov/Pages/NewsRoom.aspx?rss=1",
        "https://health.ny.gov/press/releases/rss.xml",
        "https://www.floridahealth.gov/newsroom/rss.xml",
        "https://doh.wa.gov/news/rss",
        "https://www.health.state.mn.us/news/rss.xml",
        "https://www.michigan.gov/mdhhs/news/rss",
        "https://dph.illinois.gov/news.rss",
        "https://www.health.pa.gov/topics/Documents/rss.xml",
        "https://www.nj.gov/health/news/rss.xml",
        "https://www.dhs.wisconsin.gov/news/rss.xml",
        "https://odh.ohio.gov/rss",
        "https://www.mass.gov/orgs/department-of-public-health/rss",
        "https://dphhs.mt.gov/rss",
        "https://health.hawaii.gov/news/feed/",
        "https://health.maryland.gov/newsroom/feed/",
        "https://dhhr.wv.gov/News/Pages/rss.xml",
        "https://www.nmhealth.org/news/feed/",
        "https://coloradohealth.org/rss.xml",
    ],
    "US local news that covers outbreaks": [
        "https://news.google.com/rss/search?q=outbreak+health+department+when:3d&hl=en-US&gl=US&ceid=US:en",
        "https://news.google.com/rss/search?q=measles+cases+state+health+when:7d&hl=en-US&gl=US&ceid=US:en",
        "https://news.google.com/rss/search?q=salmonella+OR+listeria+outbreak+when:7d&hl=en-US&gl=US&ceid=US:en",
        "https://www.statnews.com/category/health/feed/",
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

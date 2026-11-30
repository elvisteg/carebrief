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
    "CDC": [
        "https://tools.cdc.gov/api/v2/resources/media/285676.rss",   # Outbreaks, US based
        "https://tools.cdc.gov/api/v2/resources/media/281321.rss",   # Outbreaks
        "https://tools.cdc.gov/api/v2/resources/media/342778.rss",   # MMWR
        "https://tools.cdc.gov/api/v2/resources/media/277692.rss",   # Flu what's new
        "https://www2c.cdc.gov/podcasts/createrss.asp?c=146",       # Food safety
        "https://www2c.cdc.gov/podcasts/createrss.asp?c=19&t=r",    # Emergency preparedness what's new
        "https://tools.cdc.gov/api/v2/resources/media/404952.rss",
        "https://rss.fortbendcountytx.gov/Health-Alerts-RSS.php",   # a county that republishes CDC HAN
    ],
    "WHO": [
        "https://www.afro.who.int/rss/emergencies.xml",
        "https://www.who.int/rss-feeds/news-english.xml",
        "https://www.who.int/feeds/entity/csr/don/en/rss.xml",
        "https://www.who.int/rss-feeds/disease-outbreak-news-english.xml",
        "https://www.who.int/emergencies/disease-outbreak-news/rss",
        "https://www.emro.who.int/rss/emergencies.xml",
    ],
    "CIDRAP and other outbreak desks": [
        "https://www.cidrap.umn.edu/news/rss",
        "https://www.cidrap.umn.edu/news-perspective/feed",
        "https://www.cidrap.umn.edu/rss.xml",
        "https://www.cidrap.umn.edu/feed",
    ],
    "State health departments": [
        "https://www.dshs.texas.gov/news-alerts?nav=rss",
        "https://www.dshs.texas.gov/news-alerts/rss.xml",
        "https://www.dshs.texas.gov/news-alerts/feed",
        "https://health.hawaii.gov/news/feed/",
        "https://www.dhs.wisconsin.gov/news/rss.xml",
        "https://www.health.ny.gov/rss/press_releases.xml",
        "https://www.cdph.ca.gov/Programs/OPA/Pages/rss.aspx",
        "https://www.doh.wa.gov/Newsroom/RSS",
        "https://www.health.state.mn.us/news/index.rss",
        "https://www.floridahealth.gov/newsroom/rss/index.html",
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

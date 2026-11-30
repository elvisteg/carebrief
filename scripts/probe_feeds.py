"""Try candidate feed URLs from GitHub's network and report which ones work.

Run it from the "Probe feeds" workflow (Actions tab > Probe feeds > Run workflow).
"""
import sys
from pathlib import Path

import feedparser

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed, published_of  # noqa: E402

CANDIDATES = {
    "WHO and regional offices": [
        "https://www.who.int/rss-feeds/emergencies-english.xml",
        "https://www.who.int/feeds/entity/emergencies/en/rss.xml",
        "https://www.who.int/rss-feeds/news-english.xml",
        "https://www.emro.who.int/rss-feeds/news.xml",
        "https://www.who.int/europe/rss.xml",
        "https://www.who.int/southeastasia/rss.xml",
    ],
    "UK, Canada, Europe": [
        "https://www.gov.uk/government/organisations/uk-health-security-agency.atom",
        "https://www.canada.ca/en/public-health.atom.xml",
        "https://www.ecdc.europa.eu/en/rss.xml",
        "https://www.ecdc.europa.eu/en/taxonomy/term/1310/feed",
        "https://www.eurosurveillance.org/rss/current",
    ],
    "US food and outbreak": [
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/outbreaks/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/food-safety-recalls/rss.xml",
        "https://www.fsis.usda.gov/fsis-content/rss/recalls.xml",
        "https://www.cdc.gov/foodsafety/rss/foodsafety-outbreaks.xml",
        "https://tools.cdc.gov/api/v2/resources/media/316422.rss",
    ],
    "Research and news": [
        "https://www.cidrap.umn.edu/rss.xml",
        "https://www.cidrap.umn.edu/news-perspective/feed",
        "https://www.beckershospitalreview.com/feed/",
        "https://www.healthaffairs.org/rss/site_updates.xml",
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

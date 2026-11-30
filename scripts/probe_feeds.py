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
    "FTC": [
        "https://consumer.ftc.gov/consumer-alerts/feed",
        "https://consumer.ftc.gov/blog/gd-rss.xml",
        "https://www.consumer.ftc.gov/blog/gd-rss.xml",
        "https://consumer.ftc.gov/consumer-alerts/rss.xml",
        "https://consumer.ftc.gov/rss.xml",
        "https://www.ftc.gov/feeds/press-release-consumer-protection.xml",
        "https://www.ftc.gov/feeds/press-release.xml",
    ],
    "HHS OIG": [
        "https://oig.hhs.gov/rss/consumer-alerts.xml",
        "https://oig.hhs.gov/fraud/consumer-alerts/rss.xml",
        "https://oig.hhs.gov/rss/enforcement.xml",
        "https://oig.hhs.gov/rss/fraud.xml",
        "https://oig.hhs.gov/rss/newsroom.xml",
        "https://oig.hhs.gov/rss/oig-news.xml",
        "https://oig.hhs.gov/rss.xml",
        "https://oig.hhs.gov/feed/",
        "https://oig.hhs.gov/rss/",
    ],
    "DOJ / FBI": [
        "https://www.justice.gov/feeds/opa/justice-news.xml",
        "https://www.justice.gov/news/rss?type=press_release&m=1",
        "https://www.fbi.gov/feeds/national-press-releases/rss.xml",
    ],
    "FDA / USDA": [
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/consumer-updates/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
        "https://www.fsis.usda.gov/fsis-content/rss/recalls.xml",
        "https://www.fsis.usda.gov/rss/recalls.xml",
    ],
    "Insurance fraud groups": [
        "https://www.nicb.org/rss.xml",
        "https://www.nicb.org/news/news-releases/rss.xml",
        "https://insurancefraud.org/feed/",
        "https://content.naic.org/rss.xml",
    ],
    "Google News": [
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%22Medicare+scam%22+OR+%22Medicaid+scam%22+OR+%22Medicare+fraud%22+when%3A7d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%22health+insurance%22+%28scam+OR+fraud%29+when%3A7d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%22health+care+fraud%22+%28charged+OR+sentenced+OR+indicted+OR+pleaded%29+when%3A7d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%22food+fraud%22+OR+%22counterfeit+food%22+OR+%22food+scam%22+OR+%22fake+food%22+when%3A14d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28counterfeit+OR+fake%29+%28Ozempic+OR+semaglutide+OR+medication+OR+medicine+OR+pills%29+warning+when%3A7d",
        "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q=%28scam+OR+fraud%29+%28hospital+OR+clinic+OR+pharmacy+OR+%22medical+bill%22%29+consumers+warned+when%3A7d",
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

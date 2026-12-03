"""Probe drug shortage sources."""
import json, urllib.request
def get(url, n=1500):
    print("## GET", url)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)"})
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read(); print("  ", r.status, len(b)); print("   ", b[:n].decode("utf-8", "replace").replace("\n", " / "))
    except Exception as e:
        print("   ERR", e)
get("https://api.fda.gov/drug/shortages.json?limit=2&sort=update_date:desc", 3000)
get("https://api.fda.gov/drug/shortages.json?search=status:%22Current%22&limit=1", 300)
get("https://www.accessdata.fda.gov/scripts/drugshortages/default.cfm", 300)
get("https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/drug-shortages/rss.xml", 1200)
get("https://www.ashp.org/drug-shortages/current-shortages", 300)

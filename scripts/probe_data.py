"""Probe warning letters through Google News."""
import urllib.request, xml.etree.ElementTree as ET
H = {"User-Agent": "Mozilla/5.0 (compatible; Sanivius/1.0)"}
for q in ["site:fda.gov+%22warning+letter%22+when:60d", "site:fda.gov+inurl:warning-letters+when:60d", "%22FDA+warning+letter%22+when:14d"]:
    u = "https://news.google.com/rss/search?q=" + q + "&hl=en-US&gl=US&ceid=US:en"
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40) as r:
        root = ET.fromstring(r.read())
    its = root.findall(".//item")
    print("Q", q, len(its))
    for it in its[:12]:
        print("  ", it.findtext("pubDate")[:16], "|", it.findtext("title")[:140])

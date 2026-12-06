"""Probe FDA warning letter sources."""
import urllib.request
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36", "Accept": "*/*"}
for u in [
    "https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters",
    "https://www.fda.gov/datatables/views/ajax?field_change_date_2_value=&search_api_fulltext=&view_name=warning_letter_solr_index&view_display_id=warning_letter_solr_block&start=0&length=5&draw=1",
    "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/warning-letters/rss.xml",
    "https://www.fda.gov/files/api/datatables/static/warning-letters.json",
    "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/medwatch/rss.xml",
    "https://news.google.com/rss/search?q=site:fda.gov+%22warning+letter%22+when:30d&hl=en-US&gl=US&ceid=US:en",
]:
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40) as r:
            b = r.read()
            print("OK", r.status, r.headers.get("content-type"), len(b), u[:110]); print("   ", b[:300].decode("utf-8", "replace").replace("\n", " "))
    except Exception as e:
        print("ERR", e, u[:110])

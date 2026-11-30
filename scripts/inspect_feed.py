"""Check pages we might read official figures from. Run from the "Probe feeds" workflow."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed  # noqa: E402

PAGES = [
    "https://www.cdc.gov/measles/data-research/index.html",
    "https://www.cdc.gov/measles/data-research/",
    "https://www.cdc.gov/measles/cases-outbreaks.html",
]
PATTERN = re.compile(r"As of ([A-Z][a-z]+ \d{1,2}, \d{4}),\s*([\d,]+)\s+confirmed\*{0,2}\s+measles cases", re.I)
for url in PAGES:
    try:
        status, ctype, body = fetch_feed(url)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR {str(exc)[:100]}  {url}")
        continue
    text = re.sub(r"<[^>]+>", " ", body.decode("utf-8", "replace")) if status == 200 else ""
    text = re.sub(r"\s+", " ", text)
    m = PATTERN.search(text)
    print(f"HTTP {status} {ctype}  {url}  bytes={len(body)}  match={m.groups() if m else None}")
    if status == 200 and not m:
        i = text.find("confirmed")
        print("   context:", text[max(0, i - 120): i + 160])

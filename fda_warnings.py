"""FDA warning letters, so recalls, quick checks and the shortage early warning can link a product's company
to the warnings the FDA has sent it. fda.gov blocks automated downloads, so the list is collected from Google
News, which indexes each letter as "Company - 123456 - MM/DD/YYYY - U.S. Food and Drug Administration (.gov)".
Letters are kept for two years in a cache, because the news search only reaches back a few months."""
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

KEEP_DAYS = 730
TITLE_RE = re.compile(r"^(?P<company>.+?)\s+-\s+(?P<num>\d{5,7})\s+-\s+(?P<date>\d{2}/\d{2}/\d{4})\s+-\s+U\.S\. Food and Drug Administration", re.I)
QUERIES = ['site:fda.gov "warning letter" when:{d}d', 'site:fda.gov "warning letters" CGMP when:{d}d', 'site:fda.gov "warning letter" food when:{d}d',
           'site:fda.gov "warning letter" device when:{d}d']
SUFFIX_RE = re.compile(r"\b(inc|incorporated|llc|l\.l\.c|ltd|limited|co|corp|corporation|company|pvt|private|plc|gmbh|sa|s\.a|ag|lp|llp|pllc|pc|dba|d/b/a|the|usa|us|international|intl|group|holdings?)\b\.?", re.I)


def key(name):
    """Comparable company key: 'Conopco Inc. d/b/a Unilever' -> 'conopco unilever'."""
    n = SUFFIX_RE.sub(" ", (name or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


def parse(xml_bytes):
    out = []
    root = ET.fromstring(xml_bytes)
    for it in root.findall(".//item"):
        m = TITLE_RE.match((it.findtext("title") or "").strip())
        if not m:
            continue
        try:
            d = dt.datetime.strptime(m.group("date"), "%m/%d/%Y").date().isoformat()
        except ValueError:
            continue
        out.append({"company": m.group("company").strip(), "key": key(m.group("company")), "num": m.group("num"), "date": d,
                    "url": (it.findtext("link") or "").strip()})
    return out


def fetch(now, cache_path=".cache/fda_warnings.json", get=None):
    def _get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Sanivius/1.0; +https://sanivius.com)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    get = get or _get
    have = {}
    if os.path.exists(cache_path):
        try:
            for w in json.load(open(cache_path, encoding="utf-8")):
                have[w["num"]] = w
        except Exception:  # noqa: BLE001
            pass
    days = 365 if not have else 60  # first run reaches as far back as the search allows
    found = 0
    for q in QUERIES:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q.format(d=days), "hl": "en-US", "gl": "US", "ceid": "US:en"})
        try:
            for w in parse(get(url)):
                found += 1
                have.setdefault(w["num"], w)
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] FDA warning letters: {exc}")
    cut = (now.date() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    rows = sorted((w for w in have.values() if w["date"] >= cut), key=lambda w: w["date"], reverse=True)
    os.makedirs(os.path.dirname(cache_path) or ".", exist_ok=True)
    json.dump(rows, open(cache_path, "w", encoding="utf-8"))
    print(f"FDA warning letters: {found} in search, {len(rows)} kept")
    return rows

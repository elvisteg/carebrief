"""Probe USDA FSIS recall API and FDA food enforcement wording."""
import json, urllib.request, urllib.parse
def get(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Sanivius/1.0; +https://sanivius.com)", "Accept": accept})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, dict(r.headers), r.read()
for u in ["https://www.fsis.usda.gov/fsis/api/recall/v/1"]:
    try:
        st, h, b = get(u)
        print("FSIS", st, {k: v for k, v in h.items() if k.lower() in ("content-type", "access-control-allow-origin")}, len(b))
        d = json.loads(b)
        print(type(d), len(d))
        for r in d[:3]:
            print({k: str(v)[:100] for k, v in r.items()})
    except Exception as e:
        print("FSIS ERR", e)
for q in ['product_description:"cucumbers"', 'product_description:"cucumber"', 'product_description:cucumber*', 'product_description:"peanut butter"']:
    try:
        st, h, b = get("https://api.fda.gov/food/enforcement.json?" + urllib.parse.urlencode({"search": q + " AND report_date:[20251201 TO 20261231]", "limit": 2}))
        d = json.loads(b); print("FDA", q, d["meta"]["results"]["total"], [x["product_description"][:80] for x in d["results"]])
    except Exception as e:
        print("FDA", q, "ERR", e)

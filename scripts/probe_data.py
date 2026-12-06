"""Probe openFDA fields for the supply risk score."""
import json, urllib.request, urllib.parse, collections

def get(path, params):
    url = "https://api.fda.gov" + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0"}), timeout=40) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

for g in ["metformin", "amoxicillin", "lisdexamfetamine", "semaglutide", "cisplatin", "albuterol", "levothyroxine", "methylphenidate"]:
    a = get("/drug/ndc.json", {"search": f'generic_name:"{g}"', "count": "application_number.exact", "limit": 1000})
    apps = [r["term"] for r in a.get("results", [])]
    kinds = collections.Counter(t[:3] for t in apps)
    lab = get("/drug/ndc.json", {"search": f'generic_name:"{g}"', "count": "labeler_name.exact", "limit": 1000})
    s = get("/drug/shortages.json", {"search": f'generic_name:"{g}"', "limit": 100})
    st = collections.Counter(r.get("status") for r in s.get("results", []))
    av = collections.Counter(r.get("availability") for r in s.get("results", []))
    dates = sorted({(r.get("update_date") or "")[:10] for r in s.get("results", [])})[-3:]
    e = get("/drug/enforcement.json", {"search": f'product_description:"{g}" AND report_date:[20251201 TO 20261231]', "limit": 100})
    ec = collections.Counter((r.get("classification"), r.get("status")) for r in e.get("results", []))
    print(g, "| apps", len(apps), dict(kinds), apps[:6], "| labelers", len(lab.get("results", [])), "| shortage status", dict(st), dict(av), dates, "| recalls 12m", dict(ec), a.get("error") or "")
r = get("/drug/shortages.json", {"search": 'status:"To Be Discontinued"', "limit": 2})
print("TBD total", r.get("meta", {}).get("results", {}).get("total"), r.get("error"))
r = get("/drug/shortages.json", {"count": "status.exact"})
print("statuses", r.get("results"))
r = get("/drug/shortages.json", {"search": 'generic_name:"metformin"', "limit": 3})
for x in r.get("results", [])[:3]:
    print({k: str(v)[:80] for k, v in x.items() if k != "openfda"})

"""Probe openFDA: CORS headers, NDC lookups, device and drug enforcement volumes and shortage presentation fields."""
import json, urllib.request, urllib.parse

def get(url, origin=True):
    h = {"User-Agent": "Sanivius/1.0 (+https://sanivius.com)"}
    if origin:
        h["Origin"] = "https://sanivius.com"
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=40) as r:
        return dict(r.headers), json.loads(r.read())

B = "https://api.fda.gov"
for u in [B + "/drug/ndc.json?search=brand_name:advil&limit=1", B + "/device/enforcement.json?limit=1"]:
    try:
        h, d = get(u)
        print("CORS", u.split("?")[0], {k: v for k, v in h.items() if k.lower().startswith("access-control")})
    except Exception as e:
        print("ERR", u, e)

for q in ['brand_name:"advil"', 'generic_name:"ibuprofen"', 'brand_name:"ozempic"', 'generic_name:"amoxicillin"', 'brand_name:"tylenol"']:
    try:
        _, d = get(B + "/drug/ndc.json?" + urllib.parse.urlencode({"search": q, "limit": 3}))
        for r in d["results"][:2]:
            print("NDC", q, "|", r.get("brand_name"), "|", r.get("generic_name"), "|", r.get("product_type"), "|", [a.get("name") for a in r.get("active_ingredients", [])][:3])
    except Exception as e:
        print("ERR ndc", q, e)
try:
    _, d = get(B + "/drug/ndc.json?" + urllib.parse.urlencode({"search": 'active_ingredients.name:"IBUPROFEN" AND product_type:"HUMAN OTC DRUG"', "count": "brand_name.exact", "limit": 15}))
    print("OTC alts", [r["term"] for r in d["results"]])
except Exception as e:
    print("ERR count", e)

for kind in ("device", "drug"):
    try:
        _, d = get(B + f"/{kind}/enforcement.json?" + urllib.parse.urlencode({"search": "report_date:[20250901 TO 20261231]", "limit": 2, "sort": "report_date:desc"}))
        print(kind, "total since Sep 2025", d["meta"]["results"]["total"])
        for r in d["results"]:
            print(" ", {k: (str(v)[:140]) for k, v in r.items() if k in ("product_description", "reason_for_recall", "classification", "recalling_firm", "report_date", "recall_number", "code_info", "status", "distribution_pattern")})
        _, d = get(B + f"/{kind}/enforcement.json?" + urllib.parse.urlencode({"search": "report_date:[20260801 TO 20261231]", "limit": 1}))
        print(kind, "total since Aug 2026", d["meta"]["results"]["total"])
    except Exception as e:
        print("ERR enf", kind, e)

_, d = get(B + "/drug/shortages.json?" + urllib.parse.urlencode({"search": 'status:"Current"', "limit": 3}))
for r in d["results"]:
    print("SHORT", {k: str(v)[:120] for k, v in r.items() if k != "openfda"})

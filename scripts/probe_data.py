"""Probe openFDA fields for the supply risk score."""
import json, urllib.request, urllib.parse, collections

def get(path, params):
    url = "https://api.fda.gov" + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0"}), timeout=40) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}

for g in ["metformin", "lisdexamfetamine", "cisplatin", "levothyroxine"]:
    for field in ["application_number", "openfda.manufacturer_name.exact", "openfda.application_number.exact", "labeler_name.exact"]:
        a = get("/drug/ndc.json", {"search": f'generic_name:"{g}" AND finished:true', "count": field, "limit": 1000})
        res = a.get("results", [])
        print(g, field, len(res), [r["term"] for r in res[:8]], a.get("error") or "")
    a = get("/drug/ndc.json", {"search": f'generic_name:"{g}"', "limit": 2})
    for r in a.get("results", [])[:2]:
        print("  keys", sorted(r.keys())[:40], r.get("application_number"), r.get("labeler_name"), r.get("marketing_category"))

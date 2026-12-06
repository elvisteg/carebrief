"""Probe NDC package lookups."""
import json, urllib.request, urllib.parse
def get(params):
    url = "https://api.fda.gov/drug/ndc.json?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0"}), timeout=40) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}
d = get({"search": 'brand_name:"ozempic"', "limit": 3})
for r in d.get("results", []):
    print("OZ", r.get("product_ndc"), [p.get("package_ndc") for p in r.get("packaging", [])])
for q in ['packaging.package_ndc:"0169-4132-12"', 'packaging.package_ndc:0169-4132-12', 'packaging.package_ndc:"0169-4132-12" OR packaging.package_ndc:"01694-132-12"', 'product_ndc:"0169-4132"', 'packaging.package_ndc.exact:"0169-4132-12"']:
    d = get({"search": q, "limit": 1}); print("Q", q, "->", (d.get("results") or [{}])[0].get("brand_name"), d.get("error", ""))

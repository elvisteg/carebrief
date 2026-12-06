"""Probe Open Food Facts coverage for baby formula."""
import json, urllib.request, urllib.parse
H = {"User-Agent": "Sanivius/1.0 (hello@sanivius.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40) as r:
        return json.loads(r.read())
for q in ["similac", "enfamil", "byheart", "gerber good start", "parents choice infant formula", "kendamil"]:
    try:
        d = get("https://world.openfoodfacts.org/cgi/search.pl?" + urllib.parse.urlencode({"search_terms": q, "json": 1, "page_size": 5, "fields": "code,product_name,brands,countries_tags"}))
        us = [p for p in d.get("products", []) if "en:united-states" in (p.get("countries_tags") or [])]
        print("OFF", q, "total", d.get("count"), "| US sample:", [(p.get("code"), (p.get("product_name") or "")[:40], p.get("brands")) for p in us[:3]])
    except Exception as e:
        print("OFF", q, "ERR", e)

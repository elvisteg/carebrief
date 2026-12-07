"""Probe Nominatim and Overpass from GitHub Actions."""
import json, urllib.request, urllib.parse
H = {"User-Agent": "Sanivius/1.0 (hello@sanivius.com)", "Referer": "https://sanivius.com/"}
try:
    with urllib.request.urlopen(urllib.request.Request("https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=us&q=Houston%2C%20TX", headers=H), timeout=30) as r:
        print("NOM", r.status, r.headers.get("access-control-allow-origin"), r.read()[:200])
except Exception as e:
    print("NOM ERR", e)
q = '[out:json][timeout:20];(nwr(around:15000,29.76,-95.37)[amenity=hospital];);out center tags;'
for host in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]:
    try:
        req = urllib.request.Request(host, data=("data=" + urllib.parse.quote(q)).encode(), headers=dict(H, **{"Content-Type": "application/x-www-form-urlencoded", "Origin": "https://sanivius.com"}))
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read()); print("OVP", host, r.status, r.headers.get("access-control-allow-origin"), len(d.get("elements", [])), [e.get("tags", {}).get("name") for e in d["elements"][:4]])
    except Exception as e:
        print("OVP ERR", host, e)

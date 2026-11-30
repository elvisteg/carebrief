"""Build data/us_places.json: US cities and counties that identify one state.

Run once (needs `pip install geonamescache`); the result is committed, so the site build needs no extra package.
A name is kept only when it points to one state with confidence:
  - cities: unique name, or one city at least 4x the size of the next and over 300k people;
    never a common word or person name, and never a name shared with a large city elsewhere in the world
  - counties: unique county name across all states ("Gaines County" is Texas; "Washington County" is dropped)
"""
import json
from pathlib import Path

import geonamescache

BLOCK = {
    "Mobile", "Normal", "Reading", "Bath", "Lincoln", "Madison", "Jackson", "Washington", "Jefferson", "Franklin",
    "Grant", "Orange", "Independence", "Union", "Hamilton", "Warren", "Marion", "Clinton", "Salem", "Eugene",
    "Austin", "Chester", "Dover", "Mesa", "Surprise", "Eden", "Lebanon", "Florence", "Kingston", "Jordan",
    "Chelsea", "Victoria", "Georgetown", "Charlotte", "Elizabeth", "Troy", "Troy", "Sterling", "Lyons", "Rochester",
    "Concord", "Hope", "Liberty", "Providence", "Santa Claus", "Industry", "Commerce", "Cleveland", "Wilson",
    "Johnson", "Jordan", "Monroe", "Lawrence", "Peoria", "Bristol", "Aurora", "Avon", "Buffalo", "Denver",
}
gc = geonamescache.GeonamesCache(min_city_population=15000)
world = {}
for c in gc.get_cities().values():
    if c["countrycode"] != "US" and c["population"] >= 500000:
        world[c["name"]] = True

by_name = {}
for c in gc.get_cities().values():
    if c["countrycode"] == "US":
        by_name.setdefault(c["name"], []).append(c)
cities = {}
for name, rows in by_name.items():
    if name in BLOCK or name in world or len(name) < 4:
        continue
    rows.sort(key=lambda r: -r["population"])
    states = {r["admin1code"] for r in rows}
    if len(states) == 1 or (rows[0]["population"] >= 300000 and rows[0]["population"] >= 4 * rows[1]["population"]):
        cities[name] = rows[0]["admin1code"]
# a few well-known cities the size rule drops or the block list removed
cities.update({"Denver": "CO", "Buffalo": "NY", "Cleveland": "OH", "Charlotte": "NC", "Austin": "TX", "Providence": "RI"})

counties = {}
by_county = {}
for c in geonamescache.GeonamesCache().get_us_counties():
    base = c["name"].replace(" County", "").replace(" Parish", "")
    by_county.setdefault(base, set()).add(c["state"])
for base, st in by_county.items():
    if len(st) == 1:
        counties[base] = next(iter(st))

out = Path(__file__).resolve().parent.parent / "data" / "us_places.json"
out.write_text(json.dumps({"cities": cities, "counties": counties}, separators=(",", ":"), sort_keys=True))
print(len(cities), "cities,", len(counties), "counties ->", out, out.stat().st_size // 1024, "KB")

"""Build data/us_local.json: every US county (and Puerto Rico municipio) and every incorporated city with 2,500+ people,
with the county or counties each city lies in. Source: US Census Bureau population estimates (public domain),
sub-est2023.csv, where SUMLEV 050 rows are counties, 162 rows are incorporated places and 157 rows are the parts of a
place that fall in each county. Run from the "Build local data" workflow, which commits the result.
"""
import csv
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from signals import POSTAL  # noqa: E402

URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2023/cities/totals/sub-est2023.csv"
PR_URL = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_counties_national.zip"
MIN_POP = 2500
SUFFIX = re.compile(r"\s+(city and borough|consolidated government|metropolitan government|metro government|unified government|"
                    r"city|town|village|borough|township|municipality|urban county|charter township|plantation|CDP)$", re.I)
CODE = {name: code for code, name in POSTAL.items()}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def clean_city(name):
    """'Oklahoma City city' -> 'Oklahoma City'; 'Nashville-Davidson metropolitan government (balance)' -> 'Nashville-Davidson'.
    Removes one legal suffix only, so names that end in City keep it."""
    name = re.sub(r"\s*\(balance\)\s*$", "", name).strip()
    return SUFFIX.sub("", name, count=1).strip()


def main():
    rows = list(csv.DictReader(io.StringIO(get(URL).decode("latin-1"))))
    counties, county_name = {}, {}
    for r in rows:
        if r["SUMLEV"] == "050":
            st = CODE.get(r["STNAME"])
            if st:
                fips = r["STATE"] + r["COUNTY"]
                county_name[fips] = r["NAME"]
                counties.setdefault(st, []).append([r["NAME"], fips, int(r["POPESTIMATE2023"] or 0)])
    # Puerto Rico municipios are not in the city file; take them from the gazetteer.
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(get(PR_URL)))
    for line in z.read(z.namelist()[0]).decode("latin-1").splitlines()[1:]:
        f = line.split("\t")
        if f[0] == "PR":
            counties.setdefault("PR", []).append([f[3].strip(), f[1].strip(), 0])
            county_name[f[1].strip()] = f[3].strip()
    place_pop, parts = {}, {}
    for r in rows:
        key = r["STATE"] + r["PLACE"]
        if r["SUMLEV"] == "162":
            place_pop[key] = (r["NAME"], r["STNAME"], int(r["POPESTIMATE2023"] or 0))
        elif r["SUMLEV"] == "157" and r["COUNTY"] != "000":
            parts.setdefault(key, []).append((int(r["POPESTIMATE2023"] or 0), r["STATE"] + r["COUNTY"]))
    cities = {}
    for key, (name, stname, pop) in place_pop.items():
        st = CODE.get(stname)
        if not st or pop < MIN_POP:
            continue
        cs = [county_name[f] for p, f in sorted(parts.get(key, []), reverse=True) if f in county_name]
        if not cs:
            continue
        cname = clean_city(name)
        if cname in CODE:  # a city named like a state ("Delaware", "Nevada") is too ambiguous
            continue
        names = [cname]
        short = re.split(r"[-/]", cname)[0].strip()  # "Nashville-Davidson" -> "Nashville", "Louisville/Jefferson County" -> "Louisville"
        if short != cname and len(short) > 3:
            names.append(short)
        for nm in names:
            old = cities.setdefault(st, {}).get(nm)
            if not old or old["pop"] < pop:  # two places with the same short name: keep the bigger
                cities[st][nm] = {"counties": cs, "pop": pop}
    for st in counties:
        counties[st].sort()
    out = {"source": "US Census Bureau, Vintage 2023 population estimates and 2023 Gazetteer",
           "counties": counties, "cities": {st: {c: [v["counties"], v["pop"]] for c, v in sorted(d.items())} for st, d in cities.items()}}
    path = ROOT / "data" / "us_local.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"{sum(len(v) for v in counties.values())} counties, {sum(len(v) for v in cities.values())} cities; "
          f"{path.stat().st_size // 1024} KB")
    print("Checks:", {k: out["cities"].get(st, {}).get(k, [None])[0] for st, k in (("OK", "Oklahoma City"), ("MO", "Kansas City"), ("UT", "Salt Lake City"), ("TN", "Nashville"), ("KY", "Louisville"), ("KY", "Lexington"), ("GA", "Augusta"), ("IN", "Indianapolis"), ("NJ", "Jersey City"))})
    print("TX sample:", list(out["cities"]["TX"].items())[:3], "| Houston:", out["cities"]["TX"].get("Houston"))


if __name__ == "__main__":
    main()

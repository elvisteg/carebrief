"""County and city detail for the "My area" view.

- find_local(text, states): counties and cities a report names, within states it already names.
- county_key(): one spelling for a county across Census, CDC ER (NSSP) and wastewater (NWSS) data.
- write_local_files(): site/local/XX.json per state, with each county's ER visits and wastewater sites,
  and the state's cities mapped to their counties.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from signals import POSTAL

DATA = Path(__file__).resolve().parent / "data" / "us_local.json"
CODE = {name: code for code, name in POSTAL.items()}
COUNTY_SUFFIX = re.compile(r"\s+(county|parish|borough|census area|city and borough|municipality|municipio)$", re.I)
# City names that are also people's names, states or ordinary words: matched only as "Name, State" or "City of Name".
AMBIGUOUS = {"Washington", "Jackson", "Lincoln", "Madison", "Franklin", "Clinton", "Monroe", "Jefferson", "Marion", "Union", "Independence",
             "Mission", "Commerce", "Hope", "Victoria", "Orange", "Columbia", "Mobile", "Moore", "Garland", "Irving", "Lawrence", "Warren",
             "Howard", "Wilson", "Taylor", "Hamilton", "Grant", "Kent", "Florence", "Eugene", "Edison", "Allen", "Logan", "Carson",
             "Sterling", "Paris", "Athens", "Troy", "Dublin", "Jordan", "Lancaster", "Bristol", "Cleveland", "Kansas City", "Delaware",
             "Nevada", "Wyoming", "Indiana", "Kansas", "Michigan City", "Liberty", "Normal", "Plymouth", "Salem", "Concord", "Newport",
             "Riverside", "Fairfield", "Greenville", "Springfield", "Clayton", "Burlington", "Manchester", "Richmond", "Portland",
             "Aurora", "Austin", "Charlotte", "Phoenix", "Gary", "Tyler", "Douglas", "Sherman", "Bryan", "Marshall", "Henderson"}
BIG = 100_000


def county_key(name):
    return COUNTY_SUFFIX.sub("", (name or "").strip()).lower()


@lru_cache(maxsize=1)
def _data():
    try:
        return json.loads(DATA.read_text())
    except (OSError, ValueError):
        return {"counties": {}, "cities": {}}


@lru_cache(maxsize=60)
def _patterns(st):
    d = _data()
    counties = [c[0] for c in d["counties"].get(st, [])]
    if st == "PR":  # news writes "San Juan", not "San Juan Municipio"
        counties = counties + [c.replace(" Municipio", "") for c in counties]
    county_re = re.compile(r"\b(" + "|".join(re.escape(c) for c in sorted(counties, key=len, reverse=True)) + r")\b") if counties else None
    state_name = POSTAL.get(st, "")
    cities = d["cities"].get(st, {})
    names = sorted(cities, key=len, reverse=True)
    any_city = re.compile(r"\b(" + "|".join(re.escape(c) for c in names) + r")\b") if names else None
    return county_re, any_city, cities, state_name


def find_local(text, states):
    """Counties and cities named in text, for the given states. Returns (["TX|Harris County"], ["TX|Houston"])."""
    counties, cities = [], []
    for state in states:
        st = CODE.get(state)
        if not st:
            continue
        county_re, any_city, table, state_name = _patterns(st)
        if county_re:
            for m in county_re.finditer(text):
                name = m.group(1)
                if st == "PR" and not name.endswith(" Municipio"):
                    name += " Municipio"
                k = f"{st}|{name}"
                if k not in counties:
                    counties.append(k)
        if any_city:
            for m in any_city.finditer(text):
                name = m.group(1)
                after = text[m.end():m.end() + 25]
                before = text[max(0, m.start() - 8):m.start()]
                explicit = re.match(r",?\s+(" + re.escape(state_name) + r"|" + st + r")\b", after) or before.endswith("City of ")
                if re.match(r"\s+County\b", after):
                    continue  # "Harris County" is a county, not a city
                if explicit or (table[name][1] >= BIG and name not in AMBIGUOUS):
                    k = f"{st}|{name}"
                    if k not in cities:
                        cities.append(k)
    return counties, cities


def write_local_files(site, ww, clinical, facilities=None):
    """Write site/local/XX.json for every state from the cached wastewater and ER county data."""
    d = _data()
    out_dir = Path(site) / "local"
    out_dir.mkdir(parents=True, exist_ok=True)
    wwc = (ww or {}).get("counties", {})
    erc = (clinical or {}).get("counties", {})
    n = 0
    for st, rows in d["counties"].items():
        state = POSTAL.get(st, "")
        counties = {}
        for name, fips, pop, *ll in rows:
            key = county_key(name)
            c = {"fips": fips}
            if ll:
                c["ll"] = ll
            if pop:
                c["pop"] = pop
            er = erc.get(state, {}).get(key)
            if er:
                c["er"] = er
            w = wwc.get(state, {}).get(key)
            if w:
                c["ww"] = w
            counties[name] = c
        for f in (facilities or {}).values():
            if f["st"] != st:
                continue
            for cn in f["counties"][:1]:
                if cn in counties:
                    counties[cn].setdefault("facilities", []).append(
                        {"name": f["name"], "city": f["city"], "ccn": f["ccn"],
                         "fines": sorted(f["fines"], key=lambda x: x["date"], reverse=True)[:3],
                         "ij": sorted(f["ij"], key=lambda x: x["date"], reverse=True)[:3]})
        cities = {c: v[0] for c, v in d["cities"].get(st, {}).items()}
        city_ll = {c: v[2:4] for c, v in d["cities"].get(st, {}).items() if len(v) >= 4}
        (out_dir / f"{st}.json").write_text(json.dumps({"state": state, "week_end": (clinical or {}).get("county_week", ""),
                                                        "counties": counties, "cities": cities, "city_ll": city_ll}, separators=(",", ":")))
        n += 1
    return n

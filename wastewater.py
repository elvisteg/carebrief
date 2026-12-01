"""CDC wastewater surveillance (NWSS) for the Threat watch.

Two kinds of data, both from data.cdc.gov and updated weekly by CDC:
- Activity levels (WVAL) for COVID-19, influenza A and RSV, per sampling site and week.
  A state's level here is the median of its sites' categories, and we also count how many sites are High or Very High.
- Detections for measles, mpox and avian influenza A(H5): whether each sample tested positive.
  We count sites with at least one positive sample in the last 21 days.

Disease names match signals.DISEASES so the page can attach them to threat cards.
"""
import json
import statistics
import urllib.parse
from datetime import date, timedelta

from signals import POSTAL

API = "https://data.cdc.gov/resource/{}.json"
LEVEL_DS = "atcp-73re"
DETECT_DS = {"Measles": "akvg-8vrb", "Mpox": "xpxn-rzgz", "Avian influenza": "mtpu-urpp"}
LEVEL_NAMES = {"SARS-CoV-2": "COVID-19", "Influenza A virus": "Influenza", "RSV": "RSV"}
CATS = ["Very Low", "Low", "Moderate", "High", "Very High"]
WINDOW_DAYS = 21
RESP_PAGE = "https://www.cdc.gov/wastewater/respiratory-viruses/state.html"
EMERGING_PAGE = "https://www.cdc.gov/wastewater/emerging-viruses/index.html"
PAGES = {"COVID-19": RESP_PAGE, "Influenza": RESP_PAGE, "RSV": RESP_PAGE,
         "Measles": EMERGING_PAGE, "Mpox": EMERGING_PAGE, "Avian influenza": EMERGING_PAGE}
NOTES = {
    "Avian influenza": "H5 in wastewater can come from birds, other animals or milk, not only from people.",
    "Measles": "Counts wild-type measles only, so recent vaccination does not cause a positive.",
    "Mpox": "Counts mpox-specific tests only (clade I and clade II).",
}
STATE_OF = {k.lower(): v for k, v in POSTAL.items()}


def _state(raw):
    raw = (raw or "").strip()
    if raw.lower() in STATE_OF:
        return STATE_OF[raw.lower()]
    for name in POSTAL.values():
        if name.lower() == raw.lower():
            return name
    return ""


def _median_cat(cats):
    idx = sorted(CATS.index(c) for c in cats if c in CATS)
    if not idx:
        return ""
    return CATS[idx[(len(idx) - 1) // 2]]  # lower median, so an even split never rounds up


def _trend(this, last):
    """Compare mean category score between two weeks."""
    a = [CATS.index(c) for c in this if c in CATS]
    b = [CATS.index(c) for c in last if c in CATS]
    if len(a) < 2 or len(b) < 2:
        return ""
    d = statistics.mean(a) - statistics.mean(b)
    return "rising" if d >= 0.3 else "falling" if d <= -0.3 else "steady"


def summarize_levels(rows):
    """rows: dicts with state_territory, pathogen_target, site_wval_category, week_end (two most recent weeks)."""
    weeks = sorted({r["week_end"][:10] for r in rows if r.get("week_end")})
    if not weeks:
        return {}, {}, ""
    latest, prev = weeks[-1], (weeks[-2] if len(weeks) > 1 else "")
    by = {}
    for r in rows:
        name = LEVEL_NAMES.get(r.get("pathogen_target"))
        st = _state(r.get("state_territory"))
        if not name or not st:
            continue
        wk = "this" if r["week_end"][:10] == latest else "last" if r["week_end"][:10] == prev else ""
        if not wk:
            continue
        for key in (st, "US"):
            by.setdefault(key, {}).setdefault(name, {"this": [], "last": []})[wk].append(r.get("site_wval_category", ""))
    states, national = {}, {}
    for key, per in by.items():
        for name, w in per.items():
            if not w["this"]:
                continue
            high = sum(1 for c in w["this"] if c in ("High", "Very High"))
            out = {"kind": "level", "level": _median_cat(w["this"]), "sites": len(w["this"]), "high": high,
                   "trend": _trend(w["this"], w["last"]), "week_end": latest, "url": PAGES[name]}
            (national if key == "US" else states.setdefault(key, {}))[name] = out
    return states, national, latest


def summarize_detections(name, rows, today=None):
    """rows: dicts with state_territory, site, counties_served, sample_collect_date, pcr_target, pcr_target_detect."""
    if name == "Mpox":
        rows = [r for r in rows if (r.get("pcr_target") or "").startswith("hmpxv")]
    if name == "Measles":
        rows = [r for r in rows if (r.get("pcr_target") or "") == "mev_wt"]
    dates = [r["sample_collect_date"][:10] for r in rows if r.get("sample_collect_date")]
    if not dates:
        return {}, {}
    end = max(dates)
    start = (date.fromisoformat(end) - timedelta(days=WINDOW_DAYS)).isoformat()
    sites, hits, counties, last, clade1 = {}, {}, {}, {}, {}
    for r in rows:
        d = r.get("sample_collect_date", "")[:10]
        st = _state(r.get("state_territory"))
        if not st or d <= start:
            continue
        site = r.get("site", "")
        sites.setdefault(st, set()).add(site)
        if r.get("pcr_target_detect") == "yes":
            hits.setdefault(st, set()).add(site)
            last[st] = max(last.get(st, ""), d)
            for c in (r.get("counties_served") or "").split(","):
                if c.strip():
                    counties.setdefault(st, set()).add(c.strip())
            if "clade i" == (r.get("pcr_target") or "").replace("hmpxv ", ""):
                clade1[st] = True
    states = {}
    for st, s in sites.items():
        h = hits.get(st, set())
        out = {"kind": "detect", "detected_sites": len(h), "sites": len(s), "last_detect": last.get(st, ""),
               "counties": sorted(counties.get(st, set()))[:6], "since": start, "through": end, "url": PAGES[name]}
        if clade1.get(st):
            out["clade_i"] = True
        if NOTES.get(name):
            out["note"] = NOTES[name]
        states[st] = out
    pos = sorted(st for st, v in states.items() if v["detected_sites"])
    national = {"kind": "detect", "states_detected": pos, "states_sampled": len(states),
                "detected_sites": sum(v["detected_sites"] for v in states.values()),
                "sites": sum(v["sites"] for v in states.values()), "since": start, "through": end, "url": PAGES[name]}
    if any(v.get("clade_i") for v in states.values()):
        national["clade_i_states"] = sorted(st for st, v in states.items() if v.get("clade_i"))
    if NOTES.get(name):
        national["note"] = NOTES[name]
    return states, national


def _query(get, ds, soql):
    status, _, body = get(API.format(ds) + "?" + urllib.parse.urlencode({"$query": soql}))
    if status != 200:
        raise RuntimeError(f"{ds}: HTTP {status}")
    return json.loads(body)


def fetch(get):
    """Download and summarize. `get(url)` returns (status, content_type, bytes). Returns the news.json 'wastewater' block."""
    out = {"states": {}, "national": {}, "errors": []}
    try:
        weeks = _query(get, LEVEL_DS, "SELECT week_end GROUP BY week_end ORDER BY week_end DESC LIMIT 2")
        wk = [w["week_end"][:10] for w in weeks]
        rows = _query(get, LEVEL_DS, "SELECT state_territory, pathogen_target, site_wval_category, week_end WHERE week_end IN ("
                      + ", ".join(f"'{w}'" for w in wk) + ") LIMIT 20000")
        st, nat, latest = summarize_levels(rows)
        county_rows = _query(get, LEVEL_DS, "SELECT state_territory, counties_served, site, population_served, pathogen_target, site_wval_category "
                             f"WHERE week_end = '{wk[0]}' LIMIT 20000")
        for s, per in st.items():
            out["states"].setdefault(s, {}).update(per)
        out["national"].update(nat)
        out["week_end"] = latest
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"levels: {exc}")
    since = (date.today() - timedelta(days=WINDOW_DAYS + 14)).isoformat()
    detect_rows = {}
    for name, ds in DETECT_DS.items():
        try:
            rows = _query(get, ds, "SELECT state_territory, site, counties_served, sample_collect_date, pcr_target, pcr_target_detect "
                          f"WHERE sample_collect_date > '{since}' LIMIT 50000")
            detect_rows[name] = rows
            st, nat = summarize_detections(name, rows)
            for s, v in st.items():
                out["states"].setdefault(s, {})[name] = v
            if nat:
                out["national"][name] = nat
        except Exception as exc:  # noqa: BLE001
            out["errors"].append(f"{name}: {exc}")
    try:
        out["counties"] = summarize_counties(locals().get("county_rows", []), detect_rows)
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"counties: {exc}")
    return out


def attach(events, ww):
    """Give US threat cards the matching wastewater summary (state cards get their state's, national cards the national one)."""
    for e in events:
        if e.get("country") != "United States":
            continue
        src = ww.get("states", {}).get(e.get("state", "")) if e.get("scope") == "state" else ww.get("national")
        if src and e.get("disease") in src:
            e["ww"] = src[e["disease"]]


def summarize_counties(level_rows, detect):
    """Per state and county (local.county_key): wastewater sites serving it, with this week's levels and recent detections.

    level_rows: latest-week rows with state_territory, counties_served, site, population_served, pathogen_target, site_wval_category.
    detect: {disease: rows} as passed to summarize_detections."""
    from local import county_key
    out = {}

    def site_of(st, county, site):
        return out.setdefault(st, {}).setdefault(county, {}).setdefault(site, {})

    for r in level_rows:
        st, name = _state(r.get("state_territory")), LEVEL_NAMES.get(r.get("pathogen_target"))
        if not st or not name or r.get("site_wval_category") not in CATS:
            continue
        for c in (r.get("counties_served") or "").split(","):
            if c.strip():
                s = site_of(st, county_key(c), r.get("site", ""))
                s[name] = r["site_wval_category"]
                if r.get("population_served"):
                    s["pop"] = int(float(r["population_served"]))
    for name, rows in detect.items():
        if name == "Mpox":
            rows = [r for r in rows if (r.get("pcr_target") or "").startswith("hmpxv")]
        if name == "Measles":
            rows = [r for r in rows if (r.get("pcr_target") or "") == "mev_wt"]
        dates = [r["sample_collect_date"][:10] for r in rows if r.get("sample_collect_date")]
        if not dates:
            continue
        start = (date.fromisoformat(max(dates)) - timedelta(days=WINDOW_DAYS)).isoformat()
        for r in rows:
            d = (r.get("sample_collect_date") or "")[:10]
            st = _state(r.get("state_territory"))
            if not st or d <= start or r.get("pcr_target_detect") != "yes":
                continue
            for c in (r.get("counties_served") or "").split(","):
                if c.strip():
                    s = site_of(st, county_key(c), r.get("site", ""))
                    s[name + " detected"] = max(s.get(name + " detected", ""), d)
    # dict of sites -> list, biggest first
    return {st: {c: sorted(({"site": k, **v} for k, v in sites.items()), key=lambda x: -x.get("pop", 0))[:8] for c, sites in cs.items()}
            for st, cs in out.items()}

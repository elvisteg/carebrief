"""CDC emergency department and hospital data by state, for the Threat watch.

- ER visits (NSSP, dataset rdmq-nq56): share of emergency department visits for COVID-19, flu and RSV,
  with CDC's level (Very Low to Very High) and trend (Increasing, Decreasing, No Change). State rows have county "All".
- Hospital admissions (NHSN, dataset vdzy-6i9v): weekly lab-confirmed admissions per 100,000 people and CDC's level.
- Respiratory illness overall (dataset f3zz-zga5): CDC's acute respiratory illness level, from ER visits.

All are weekly. Disease names match signals.DISEASES.
"""
import json
import urllib.parse

from signals import POSTAL

API = "https://data.cdc.gov/resource/{}.json"
ED_DS, HOSP_DS, ARI_DS = "rdmq-nq56", "vdzy-6i9v", "f3zz-zga5"
PAGE = "https://www.cdc.gov/respiratory-viruses/data/index.html"
ED_COLS = {"COVID-19": ("percent_visits_covid", "ed_covid_level", "ed_trends_covid"),
           "Influenza": ("percent_visits_influenza", "ed_flu_level", "ed_trends_influenza"),
           "RSV": ("percent_visits_rsv", "ed_rsv_level", "ed_trends_rsv")}
HOSP_COLS = {"COVID-19": "totalconfc19newadm", "Influenza": "totalconfflunewadm", "RSV": "totalconfrsvnewadm"}
LEVELS = ("Very Low", "Low", "Moderate", "High", "Very High")
TRENDS = {"Increasing": "rising", "Decreasing": "falling", "No Change": "steady"}
NAMES = {n.lower(): n for n in POSTAL.values()}
NAMES["united states"] = "US"


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _state(raw):
    raw = (raw or "").strip()
    if raw.upper() == "USA":
        return "US"
    if raw.upper() in POSTAL:
        return POSTAL[raw.upper()]
    return NAMES.get(raw.lower(), "")


def summarize_ed(rows):
    out = {}
    for r in rows:
        if (r.get("county") or "All") != "All":
            continue
        st = _state(r.get("geography"))
        if not st:
            continue
        for name, (pct, lvl, trend) in ED_COLS.items():
            level = r.get(lvl, "")
            if level not in LEVELS:
                continue
            out.setdefault(st, {})[name] = {"level": level, "trend": TRENDS.get(r.get(trend, ""), ""),
                                            "pct": _num(r.get(pct)), "week_end": (r.get("week_end") or "")[:10]}
    return out


def summarize_hosp(rows):
    """rows from the two most recent weeks. Adds the change against the week before."""
    weeks = sorted({(r.get("weekendingdate") or "")[:10] for r in rows if r.get("weekendingdate")})
    if not weeks:
        return {}
    latest, prev = weeks[-1], (weeks[-2] if len(weeks) > 1 else "")
    by = {}
    for r in rows:
        st = _state(r.get("jurisdiction"))
        if st:
            by.setdefault(st, {}).setdefault((r.get("weekendingdate") or "")[:10], {}).update(r)
    out = {}
    for st, wk in by.items():
        now, before = wk.get(latest), wk.get(prev)
        if not now:
            continue
        for name, col in HOSP_COLS.items():
            level = now.get(col + "per100klevel", "")
            if level not in LEVELS:
                continue
            rate, n = _num(now.get(col + "per100k")), _num(now.get(col))
            old = _num(before.get(col)) if before else None
            change = round((n - old) / old * 100) if n is not None and old and old >= 20 else None
            out.setdefault(st, {})[name] = {"level": level, "rate": rate, "admissions": int(n) if n is not None else None,
                                            "change_pct": change, "week_end": latest}
    return out


def summarize_ari(rows):
    out = {}
    for r in rows:
        st = _state(r.get("geography"))
        if st and r.get("label") in LEVELS:
            out[st] = {"level": r["label"], "pct": _num(r.get("percent_visits_ari")), "week_end": (r.get("week_end") or "")[:10]}
    return out


def _query(get, ds, soql):
    status, _, body = get(API.format(ds) + "?" + urllib.parse.urlencode({"$query": soql}))
    if status != 200:
        raise RuntimeError(f"{ds}: HTTP {status}")
    return json.loads(body)


def _latest(get, ds, col, n=1):
    """Most recent n weeks. Uses max() rather than GROUP BY, which is slow on the large ER dataset."""
    last = _query(get, ds, f"SELECT max({col}) AS m")[0]["m"][:10]
    if n == 1:
        return [last]
    prev = _query(get, ds, f"SELECT max({col}) AS m WHERE {col} < '{last}'")[0]["m"][:10]
    return [last, prev]


def fetch(get):
    """Returns {"states": {state: {"er": {...}, "hosp": {...}, "ari": {...}}}, "national": {...}, "errors": [...]}."""
    out, errors = {}, []

    def put(part, summary):
        for st, v in summary.items():
            out.setdefault(st, {})[part] = v

    try:
        wk = _latest(get, ED_DS, "week_end")[0]
        cols = ", ".join(["week_end", "geography", "county"] + [c for t in ED_COLS.values() for c in t])
        put("er", summarize_ed(_query(get, ED_DS, f"SELECT {cols} WHERE week_end = '{wk}T00:00:00.000' AND county = 'All' LIMIT 200")))
        county_er = summarize_ed_counties(_query(get, ED_DS, f"SELECT {cols} WHERE week_end = '{wk}T00:00:00.000' AND county != 'All' LIMIT 4000"))
        county_week = wk
    except Exception as exc:  # noqa: BLE001
        errors.append(f"ER visits: {exc}")
    try:
        wks = _latest(get, HOSP_DS, "weekendingdate", 2)
        cols = ", ".join(["jurisdiction", "weekendingdate"] + [c + s for c in HOSP_COLS.values() for s in ("", "per100k", "per100klevel")])
        put("hosp", summarize_hosp(_query(get, HOSP_DS, f"SELECT {cols} WHERE weekendingdate IN ("
                                          + ", ".join(f"'{w}'" for w in wks) + ") LIMIT 400")))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"hospital admissions: {exc}")
    try:
        wk = _latest(get, ARI_DS, "week_end")[0]
        put("ari", summarize_ari(_query(get, ARI_DS, f"SELECT geography, label, percent_visits_ari, week_end WHERE week_end = '{wk}T00:00:00.000' LIMIT 200")))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"respiratory illness level: {exc}")
    national = out.pop("US", {})
    res = {"states": out, "national": national, "url": PAGE, "errors": errors}
    if locals().get("county_er"):
        res["counties"], res["county_week"] = county_er, county_week
    return res


def fetch_series(get, weeks=20):
    """Weekly share of ER visits for flu, COVID-19 and RSV over the last `weeks` weeks, for every state and the US:
    {state or "US": {disease: [[week_end, pct], ...]}}. Feeds the Be aware forecast charts."""
    import datetime as dt
    last = _latest(get, ED_DS, "week_end")[0]
    start = (dt.date.fromisoformat(last) - dt.timedelta(weeks=weeks)).isoformat()
    cols = ", ".join(["week_end", "geography"] + [t[0] for t in ED_COLS.values()])
    rows = _query(get, ED_DS, f"SELECT {cols} WHERE county = 'All' AND week_end > '{start}T00:00:00.000' ORDER BY week_end LIMIT 5000")
    out = {}
    for r in rows:
        st = _state(r.get("geography"))
        if not st:
            continue
        wk = (r.get("week_end") or "")[:10]
        for name, (pct, _, _) in ED_COLS.items():
            v = _num(r.get(pct))
            if v is not None:
                out.setdefault(st, {}).setdefault(name, []).append([wk, round(v, 3)])
    for st in out.values():
        for name, pts in st.items():
            seen = {}
            for wk, v in pts:
                seen[wk] = v
            st[name] = sorted(seen.items())
    return out


def attach(events, data):
    """COVID-19, flu and RSV cards in the US get that place's ER and hospital figures."""
    for e in events:
        if e.get("country") != "United States" or e.get("disease") not in ED_COLS:
            continue
        src = data.get("states", {}).get(e.get("state", "")) if e.get("scope") == "state" else data.get("national")
        if not src:
            continue
        c = {k: src[k][e["disease"]] for k in ("er", "hosp") if e["disease"] in src.get(k, {})}
        if c:
            e["clinical"] = c


def summarize_ed_counties(rows):
    """Latest-week county rows -> {state: {county_key: {disease: {level, trend, pct}}}}. CDC computes county values for the
    surrounding health service area, so neighbouring counties often share values."""
    from local import county_key
    out = {}
    for r in rows:
        st = _state(r.get("geography"))
        county = r.get("county") or ""
        if not st or not county or county == "All":
            continue
        per = {}
        for name, (pct, lvl, trend) in ED_COLS.items():
            if r.get(lvl) in LEVELS:
                per[name] = {"level": r[lvl], "trend": TRENDS.get(r.get(trend, ""), ""), "pct": _num(r.get(pct))}
        if per:
            out.setdefault(st, {})[county_key(county)] = per
    return out

"""Builds the Sanivius Data feed for organizations from the files each run already makes.

Output: one JSON file with five tables (illness, alerts, signals, outbreaks, shortages), written to
the path given (default /tmp/feed/latest.json). The deploy step uploads it to private storage
behind the feed server; nothing here is published on the website.

  python3 scripts/build_feed.py site/ /tmp/feed/latest.json
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

VIRUSES = ("Influenza", "COVID-19", "RSV")
OUTLOOK_WORD = {"rise": "rising", "rising": "rising", "fall": "falling", "falling": "falling", "steady": "steady"}


def _load(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return {}


def _parse(ts):
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def illness_rows(news, outlook, local_dir):
    rows = []
    ww = (news.get("wastewater") or {}).get("states") or {}
    cl = (news.get("clinical") or {}).get("states") or {}
    ol = (outlook or {}).get("states") or {}
    states = sorted(set(ww) | set(cl) | set(ol))
    for st in ["United States"] + states:
        if st == "United States":
            w, c, o = (news.get("wastewater") or {}).get("national") or {}, (news.get("clinical") or {}).get("national") or {}, (outlook or {}).get("national") or {}
        else:
            w, c, o = ww.get(st) or {}, cl.get(st) or {}, ol.get(st) or {}
        resp = {r.get("key"): r for r in (o.get("resp") or [])}
        for v in VIRUSES:
            wv, er, hp, r = (w.get(v) or {}), ((c.get("er") or {}).get(v) or {}), ((c.get("hosp") or {}).get(v) or {}), (resp.get(v) or {})
            if not (wv or er or hp or r):
                continue
            rows.append({
                "geo": "national" if st == "United States" else "state", "state": st, "county": None, "fips": None, "virus": v,
                "wastewater_level": wv.get("level"), "wastewater_trend": wv.get("trend"), "wastewater_sites": wv.get("sites"), "wastewater_week": wv.get("week_end"),
                "er_level": er.get("level"), "er_trend": er.get("trend"), "er_pct_visits": er.get("pct"), "er_week": er.get("week_end"),
                "hosp_level": hp.get("level"), "hosp_admissions": hp.get("admissions"), "hosp_rate_per_100k": hp.get("rate"), "hosp_change_pct": hp.get("change_pct"), "hosp_week": hp.get("week_end"),
                "outlook_2wk": OUTLOOK_WORD.get(r.get("outlook"), r.get("outlook")), "outlook_confidence": r.get("confidence"),
            })
    for f in sorted(Path(local_dir).glob("*.json")) if local_dir else []:
        loc = _load(f)
        st = loc.get("state")
        for name, c in (loc.get("counties") or {}).items():
            er, w = c.get("er") or {}, c.get("ww") or {}
            for v in VIRUSES:
                e1, w1 = (er.get(v) or {}) if isinstance(er, dict) else {}, (w.get(v) or {}) if isinstance(w, dict) else {}
                if not (e1 or w1):
                    continue
                rows.append({
                    "geo": "county", "state": st, "county": name, "fips": c.get("fips"), "virus": v,
                    "wastewater_level": w1.get("level"), "wastewater_trend": w1.get("trend"), "wastewater_sites": w1.get("sites"), "wastewater_week": w1.get("week_end"),
                    "er_level": e1.get("level"), "er_trend": e1.get("trend"), "er_pct_visits": e1.get("pct"), "er_week": e1.get("week_end"),
                    "hosp_level": None, "hosp_admissions": None, "hosp_rate_per_100k": None, "hosp_change_pct": None, "hosp_week": None,
                    "outlook_2wk": None, "outlook_confidence": None,
                })
    return rows


def _confirmation(i):
    if i.get("official"):
        return "Official"
    n = len(i.get("also") or []) + 1
    return "Corroborated" if n >= 2 else "Unconfirmed"


def alert_rows(news):
    out = []
    for i in news.get("items") or []:
        if i.get("category") != "Alerts" or i.get("country") != "United States":
            continue
        out.append({
            "id": i.get("id"), "published": i.get("published"), "kind": i.get("kind"), "topic": i.get("topic"), "risk": i.get("risk"),
            "confirmation": _confirmation(i), "title": i.get("title"), "states": i.get("states") or [], "counties": i.get("counties") or [],
            "cities": i.get("cities") or [], "source": i.get("source"), "url": i.get("url"),
            # Agency notices are public records; news summaries stay out (link to the publisher instead)
            "summary": (i.get("summary") or None) if i.get("official") else None,
            "units": i.get("units"), "action": i.get("action") or None,
        })
    out.sort(key=lambda r: r["published"] or "", reverse=True)
    return out


def signal_rows(news, now):
    """News and alert volume by state and topic: the early-warning layer. Counts only, no article text."""
    d1, d7, d14 = now - timedelta(days=1), now - timedelta(days=7), now - timedelta(days=14)
    agg = defaultdict(lambda: {"reports_24h": 0, "reports_7d": 0, "reports_prev_7d": 0, "official_7d": 0})
    for i in news.get("items") or []:
        if i.get("country") != "United States":
            continue
        t = _parse(i.get("published"))
        if not t or t < d14:
            continue
        topic = i.get("topic") or i.get("kind") or i.get("category") or "Other"
        for st in (i.get("states") or ["United States"]):
            a = agg[(st, i.get("category") or "Other", topic)]
            if t >= d7:
                a["reports_7d"] += 1
                a["official_7d"] += 1 if i.get("official") else 0
                if t >= d1:
                    a["reports_24h"] += 1
            else:
                a["reports_prev_7d"] += 1
    rows = []
    for (st, cat, topic), a in agg.items():
        prev, cur = a["reports_prev_7d"], a["reports_7d"]
        change = None if prev == 0 else round(100 * (cur - prev) / prev)
        trend = "new" if prev == 0 and cur > 0 else "rising" if change is not None and change >= 50 and cur >= 3 else "falling" if change is not None and change <= -50 else "steady"
        rows.append({"state": st, "category": cat, "topic": topic, **a, "change_pct": change, "trend": trend})
    rows.sort(key=lambda r: (-r["reports_7d"], r["state"], r["topic"]))
    return rows


def outbreak_rows(news):
    out = []
    for ev in news.get("events") or []:
        if ev.get("country") != "United States":
            continue
        f = ev.get("figures") or {}
        out.append({"disease": ev.get("disease"), "states": ev.get("states") or ([ev["state"]] if ev.get("state") else []), "level": ev.get("level"),
                    "trend": ev.get("trend"), "first_seen": ev.get("first_seen"), "cases": f.get("cases"), "cases_source": f.get("source"),
                    "cases_as_of": f.get("as_of"), "cases_url": f.get("url"), "official_reports": sum(1 for x in ev.get("items") or [] if isinstance(x, dict) and x.get("official"))})
    return out


def shortage_rows(news):
    return [{"drug": d.get("name"), "status": d.get("avail"), "since": d.get("since"), "therapeutic_area": d.get("for")}
            for d in ((news.get("shortages") or {}).get("drugs") or []) if d.get("name")]


def build(site, now=None):
    site = Path(site)
    now = now or datetime.now(timezone.utc)
    news = _load(site / "news.json")
    feed = {
        "version": 1, "generated_at": now.isoformat(timespec="seconds"), "data_as_of": news.get("generated_at"),
        "notes": "Sanivius Data. Sources: CDC (wastewater, NSSP ER visits, NHSN hospital admissions), FDA, USDA, NHTSA, CPSC, NWS, state and local health departments, and news. "
                 "confirmation: Official = reported by a government agency; Corroborated = 2+ independent sources; Unconfirmed = 1 source. Not medical advice.",
        "illness": illness_rows(news, _load(site / "outlook.json"), site / "local"),
        "alerts": alert_rows(news), "signals": signal_rows(news, now), "outbreaks": outbreak_rows(news), "shortages": shortage_rows(news),
    }
    return feed


if __name__ == "__main__":
    site = sys.argv[1] if len(sys.argv) > 1 else "site"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/feed/latest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    feed = build(site)
    out.write_text(json.dumps(feed, ensure_ascii=False, separators=(",", ":")))
    print("Feed: " + ", ".join(f"{k} {len(feed[k])}" for k in ("illness", "alerts", "signals", "outbreaks", "shortages")) + f"; {out.stat().st_size // 1024} KB")

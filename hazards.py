"""Natural hazards: winter storms, extreme cold, heat, floods, hurricanes, wildfires, tornadoes, high winds, air quality, drought.

Each alert item gets:
- status: "Confirmed" (an official warning or advisory, or a disaster an agency has declared), "Possible" (an official watch),
  or "Unconfirmed" (news reports only);
- risk: "High" or "Low" (from NWS severity, GDACS alert level, or for news, deaths, evacuations or emergency declarations).

Sources: National Weather Service active alerts (US, by county), GDACS (global), InciWeb (US wildfires), and news searches.
"""
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone

from signals import POSTAL

NWS_URL = "https://api.weather.gov/alerts/active?status=actual"
GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=TC;FL;DR;WF;VO;EQ&alertlevel=Green;Orange;Red&fromdate={start}&todate={end}"
INCIWEB_URL = "https://inciweb.wildfire.gov/incidents/rss.xml"
NWS_PAGE = "https://www.weather.gov/alerts"

# NWS event name -> topic. Marine, fog, surf and general statements are left out.
NWS_TOPICS = [
    ("Hurricanes and tropical storms", re.compile(r"^(Hurricane|Tropical Storm|Typhoon|Storm Surge|Extreme Wind) ", re.I)),
    ("Floods", re.compile(r"^(Flash Flood|Flood|Coastal Flood|Lakeshore Flood) ", re.I)),
    ("Snow and ice storms", re.compile(r"^(Winter Storm|Blizzard|Ice Storm|Winter Weather|Lake Effect Snow|Heavy Snow|Snow Squall) ", re.I)),
    ("Extreme cold", re.compile(r"^(Extreme Cold|Cold Weather|Wind Chill|Hard Freeze|Freeze) ", re.I)),
    ("Heat waves", re.compile(r"^(Excessive Heat|Extreme Heat|Heat) ", re.I)),
    ("Wildfires", re.compile(r"^(Red Flag|Fire Weather|Fire|Extreme Fire Danger) ", re.I)),
    ("Tornadoes", re.compile(r"^Tornado ", re.I)),
    ("High winds", re.compile(r"^High Wind (Warning|Watch)", re.I)),
    ("Air quality", re.compile(r"^(Air Quality|Dense Smoke|Ashfall) ", re.I)),
    ("Dust storms", re.compile(r"^(Dust Storm|Blowing Dust) ", re.I)),
]
GDACS_TOPICS = {"TC": "Hurricanes and tropical storms", "FL": "Floods", "DR": "Drought", "WF": "Wildfires", "VO": "Volcanoes", "EQ": "Earthquakes"}
HEALTH_IMPACT = {
    "Hurricanes and tropical storms": "Injuries, drowning, power and water loss, and disrupted medical care; evacuate if told to.",
    "Floods": "Drowning, injuries and contaminated water; never drive through flooded roads.",
    "Snow and ice storms": "Falls, car crashes, heart strain from shoveling, carbon monoxide from generators and heaters.",
    "Extreme cold": "Hypothermia and frostbite; people who are homeless, older or sick are most at risk.",
    "Heat waves": "Heat stroke and dehydration; older adults, young children and outdoor workers are most at risk.",
    "Wildfires": "Burns, and smoke that harms lungs and hearts; follow evacuation orders and limit time outdoors.",
    "Tornadoes": "Serious injuries from debris; go to a basement or interior room.",
    "High winds": "Injuries from falling trees and debris, and power outages.",
    "Air quality": "Breathing problems, worst for people with asthma, COPD or heart disease; limit time outdoors.",
    "Dust storms": "Breathing problems and dangerous driving conditions.",
    "Drought": "Water shortages, crop losses, wildfires and poorer air quality.",
    "Volcanoes": "Ash harms lungs and eyes; follow evacuation orders.",
    "Earthquakes": "Injuries from collapsing structures, and damage to hospitals, water and power.",
}
HAZARD_NEWS_TOPICS = [
    ("Hurricanes and tropical storms", re.compile(r"\b(hurricanes?|typhoons?|tropical storms?|cyclones?|storm surge)\b", re.I)),
    ("Wildfires", re.compile(r"\b(wildfires?|forest fires?|brush fires?|bushfires?|wildfire smoke)\b", re.I)),
    ("Floods", re.compile(r"\b(floods?|flooding|flash floods?|deluge)\b", re.I)),
    ("Snow and ice storms", re.compile(r"\b(snow ?storms?|blizzards?|ice storms?|winter storms?|heavy snow|snowfall)\b", re.I)),
    ("Extreme cold", re.compile(r"\b(cold snap|deep freeze|arctic blast|extreme cold|polar vortex|frostbite|hypothermia)\b", re.I)),
    ("Heat waves", re.compile(r"\b(heat ?waves?|extreme heat|heat stroke|record heat|heat dome)\b", re.I)),
    ("Drought", re.compile(r"\b(droughts?|water shortages?|water restrictions)\b", re.I)),
    ("Tornadoes", re.compile(r"\b(tornado(?:es)?|twisters?)\b", re.I)),
]
NOT_HAZARD_RE = re.compile(r"\b(anniversary|(?:years|months) (?:since|after|ago)|insurance rates?|stocks?|nfl|nba|mlb|nhl|football|basketball|"
                           r"baseball|game|season|movie|film|album|song|fantasy|recipe|deal|sale|price war|drought of|title drought|"
                           r"scoring drought|win(?:less|ning)? drought|vs\.?|career high|playoffs?|coach|quarterback|touchdown|"
                           r"blizzard entertainment|warcraft|starcraft|diablo|overwatch|games? team|opinion|decades|by 2[01]\d\d|"
                           r"study (?:finds|says|reveals)|stud(?:y|ies)|researchers?|research paper|peer-reviewed|just published|climate models?|"
                           r"courts?|lawsuits?|claims|liabilit\w+|tips|how to|guide|rules mean|who to call|resilien\w+|wines?|recipes?|"
                           r"insurance|mold|landscapes?|memories|podcast|webinar)\b|\b(?:ends?|snaps?|nix(?:es)?|breaks?)\b.{0,40}\bdrought\b", re.I)
HIGH_NEWS_RE = re.compile(r"\b(kill(?:s|ed|ing)?|dead|deaths?|died|evacuat\w+|state of emergency|emergency declaration|destroyed|missing|"
                          r"catastrophic|record-breaking|life-threatening|tornado warning|flash flood (?:warning|emergency)|hurricane warning|"
                          r"blizzard warning|extreme heat warning|excessive heat warning|red flag warning)\b", re.I)


SEV_RANK = {"Unknown": 0, "Minor": 1, "Moderate": 2, "Severe": 3, "Extreme": 4}
URG_RANK = {"Unknown": 0, "Past": 0, "Future": 1, "Expected": 2, "Immediate": 3}
CERT_RANK = {"Unknown": 0, "Unlikely": 1, "Possible": 2, "Likely": 3, "Observed": 4}


def nws_topic(event):
    for name, rx in NWS_TOPICS:
        if rx.search(event + " "):
            return name
    return ""


def nws_status(p):
    ev, cert = p.get("event", ""), p.get("certainty", "")
    if re.search(r"\bWatch\b", ev) or cert in ("Possible", "Unlikely"):
        return "Possible"
    return "Confirmed"


def nws_risk(p):
    return "High" if p.get("severity") in ("Extreme", "Severe") else "Low"


def hazard_news(text):
    """(topic, risk) for a news headline about a natural hazard, or ("", "")."""
    if NOT_HAZARD_RE.search(text):
        return "", ""
    for name, rx in HAZARD_NEWS_TOPICS:
        if rx.search(text):
            return name, ("High" if HIGH_NEWS_RE.search(text) else "Low")
    return "", ""


def _get(url, accept="application/geo+json", limit=12_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)", "Accept": accept})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read(limit)


def _fips_index(local_data):
    """county FIPS (5 digits) -> (state name, county name) from data/us_local.json."""
    out = {}
    for st, rows in (local_data or {}).get("counties", {}).items():
        for name, fips, *_ in rows:
            out[fips] = (POSTAL.get(st, ""), name, st)
    return out


def summarize_nws(features, local_data, now):
    """Group NWS alerts by state and event into one item each, listing the counties."""
    fips = _fips_index(local_data)
    groups = {}
    for f in features:
        p = f.get("properties") or {}
        topic = nws_topic(p.get("event", ""))
        if not topic or p.get("status") != "Actual" or p.get("messageType") == "Cancel":
            continue
        places = [fips.get(code[1:]) for code in (p.get("geocode") or {}).get("SAME", []) if len(code) == 6]
        places = [x for x in places if x]
        for state, county, st in places:
            g = groups.setdefault((state, p["event"]), {"topic": topic, "status": nws_status(p), "risk": nws_risk(p), "counties": set(),
                                                        "st": st, "sent": p.get("sent", ""), "expires": p.get("expires") or p.get("ends") or "",
                                                        "headline": p.get("headline", ""), "instruction": (p.get("instruction") or ""),
                                                        "severity": "", "urgency": "", "certainty": "", "onset": ""})
            g["counties"].add(county)
            if nws_risk(p) == "High":
                g["risk"] = "High"
            if nws_status(p) == "Confirmed":
                g["status"] = "Confirmed"
            g["sent"] = max(g["sent"], p.get("sent", ""))
            # Keep the strongest severity, urgency and certainty, and the earliest onset (CAP fields), for early warnings
            g["severity"] = max(g["severity"], p.get("severity") or "", key=lambda v: SEV_RANK.get(v, 0))
            g["urgency"] = max(g["urgency"], p.get("urgency") or "", key=lambda v: URG_RANK.get(v, 0))
            g["certainty"] = max(g["certainty"], p.get("certainty") or "", key=lambda v: CERT_RANK.get(v, 0))
            on = p.get("onset") or p.get("effective") or ""
            g["onset"] = min(g["onset"], on) if g["onset"] and on else (g["onset"] or on)
            g["expires"] = max(g["expires"], p.get("expires") or p.get("ends") or "")
    items = []
    for (state, event), g in groups.items():
        cs = sorted(g["counties"])
        names = ", ".join(c.replace(" County", "").replace(" Parish", "") for c in cs[:6]) + (f" and {len(cs) - 6} more" if len(cs) > 6 else "")
        until = ""
        if g["expires"]:
            try:
                until = " Until " + datetime.fromisoformat(g["expires"]).strftime("%b %-d, %-I:%M %p").replace(" 0", " ") + " local time."
            except ValueError:
                pass
        instr = re.sub(r"\s+", " ", g["instruction"]).strip()
        items.append({
            "title": f"{event} in {state}: {len(cs)} {'county' if len(cs) == 1 else 'counties'}",
            "summary": f"{names}.{until}" + (f" {instr[:220]}" if instr else ""),
            "url": NWS_PAGE, "source": "National Weather Service", "official": True,
            "published": _iso(g["sent"]) or now.isoformat(), "expires": _iso(g["expires"]),
            "topic": g["topic"], "status": g["status"], "risk": g["risk"], "states": [state],
            "counties": [f"{g['st']}|{c}" for c in cs], "country": "United States", "countries": ["United States"],
            "nws": {"event": event, "severity": g["severity"], "urgency": g["urgency"], "certainty": g["certainty"], "onset": _iso(g["onset"])},
        })
    return items


def _iso(s):
    try:
        return datetime.fromisoformat(s).astimezone(timezone.utc).isoformat() if s else ""
    except ValueError:
        return ""


def _ctry(name):
    """GDACS country names to the names used across the site (Türkiye -> Turkey)."""
    try:
        from signals import ALIASES
    except Exception:  # noqa: BLE001
        return name
    return ALIASES.get(name, name)


def summarize_gdacs(features, now, days=7):
    items = []
    cutoff = now - timedelta(days=days)
    for f in features:
        p = f.get("properties") or {}
        topic = GDACS_TOPICS.get(p.get("eventtype"))
        level = (p.get("alertlevel") or "").title()
        if not topic or level not in ("Green", "Orange", "Red"):
            continue
        if p.get("eventtype") == "EQ" and level == "Green":
            continue  # minor earthquakes are too frequent to list
        when = _iso(p.get("todate") or p.get("fromdate") or "")
        if when and datetime.fromisoformat(when) < cutoff:
            continue
        country = p.get("country") or ""
        url = ((p.get("url") or {}).get("report")) or "https://www.gdacs.org/"
        items.append({
            "title": f"{level} alert: {p.get('name') or topic}",
            "summary": re.sub(r"<[^>]+>", " ", p.get("htmldescription") or p.get("description") or "").strip()[:240],
            "url": url, "source": "GDACS (UN and European Commission)", "official": True,
            "published": when or now.isoformat(), "topic": topic, "status": "Confirmed",
            "risk": "High" if level in ("Orange", "Red") else "Low", "alert_level": level,
            "states": [], "counties": [], "country": _ctry(country.split(",")[0].strip()) if country else "", "countries": [_ctry(c.strip()) for c in country.split(",") if c.strip()],
        })
    return items


def summarize_inciweb(entries, now, days=7):
    items = []
    for e in entries:
        desc = re.sub(r"<[^>]+>", " ", e.get("summary") or "")
        if "type of incident is Wildfire" not in desc:
            continue  # prescribed burns and other incidents
        m = re.search(r"Last updated:\s*(\d{4}-\d{2}-\d{2})", desc)
        if not m or datetime.fromisoformat(m.group(1) + "T12:00:00+00:00") < now - timedelta(days=days):
            continue
        state = next((s for s in POSTAL.values() if re.search(r"\b" + re.escape(s) + r"\b", desc)), "")
        items.append({
            "title": f"Wildfire: {e.get('title', '').strip()}" + (f" ({state})" if state else ""),
            "summary": re.sub(r"\s+", " ", desc).strip()[:240], "url": e.get("link", INCIWEB_URL).replace("http://", "https://"),
            "source": "InciWeb (US wildfire agencies)", "official": True, "published": m.group(1) + "T12:00:00+00:00",
            "topic": "Wildfires", "status": "Confirmed", "risk": "High" if re.search(r"evacuat", desc, re.I) else "Low",
            "states": [state] if state else [], "counties": [], "country": "United States", "countries": ["United States"],
        })
    return items


def fetch(local_data, now=None):
    """All official hazard items. Returns (items, errors)."""
    import feedparser
    now = now or datetime.now(timezone.utc)
    items, errors = [], []
    try:
        items += summarize_nws(json.loads(_get(NWS_URL))["features"], local_data, now)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"NWS: {exc}")
    try:
        start, end = (now - timedelta(days=10)).date().isoformat(), now.date().isoformat()
        items += summarize_gdacs(json.loads(_get(GDACS_URL.format(start=start, end=end), "application/json"))["features"], now)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"GDACS: {exc}")
    try:
        items += summarize_inciweb(feedparser.parse(_get(INCIWEB_URL, "application/rss+xml")).entries, now)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"InciWeb: {exc}")
    for i in items:
        i["impact"] = HEALTH_IMPACT.get(i["topic"], "")
    return items, errors

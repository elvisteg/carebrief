"""Early warnings for family places: the few health and safety threats worth a heads-up, by state, county and city.

Inspired by three proven systems, and stricter than each alone:
  * National Weather Service alerts rate every alert on severity, urgency and certainty (the CAP standard).
    We use all three, not just severity.
  * Event-based outbreak surveillance (WHO, HealthMap, ProMED) trusts a signal only once it is verified or
    reported by several independent sources. We require an official agency, or at least 3 independent outlets.
  * Impact-based warnings (NWS) say what to do, not only what is happening. Every warning carries actions.

Every candidate gets one transparent score from five factors, each between 0 and 1:
    score = 100 x certainty x severity x timing x momentum x proximity
  certainty  how sure: an official warning or confirmation (1.0), an official watch or lab signal (0.8),
             independent outlets (0.7 for 3-4, 0.8 for 5 or more). Single sources and social posts never count.
  severity   NWS Extreme/Severe/Moderate; for outbreaks, how serious the disease is; for forecasts, the level.
  timing     happening now or starting within 48 hours, versus later (watches, 2-week outlooks).
  momentum   rising or new versus steady or easing (outbreak report counts, forecast probability).
  proximity  named counties or cities (1.0) versus a whole state (0.85).
Tiers: "Warning" when the score is at least 65 and certainty is at least 0.8; "Watch" from 45; below that, nothing.
Every warning lists its factors in plain words, so families see why it was raised.

Fast-moving dangers (tornado, flash flood, snow squall, dust storm, extreme wind warnings) are shown, but never
pushed: phones' Wireless Emergency Alerts reach people in minutes, and Sanivius checks every 30 minutes.

Output: site/warnings.json, read by the site (red cards on each family place) and by the Pro worker (pushes).
"""
import hashlib
import re
from datetime import datetime, timedelta, timezone

VERSION = 1
WARNING_AT, WATCH_AT = 65, 45
FAST = re.compile(r"^(Tornado|Flash Flood|Snow Squall|Dust Storm|Extreme Wind) Warning", re.I)
SEASONAL = re.compile(r"\b(covid|sars-cov-2|influenza|flu\b|rsv|respiratory syncytial)", re.I)

# How serious each disease is for a family (severity factor).
SEVERE_DISEASE = re.compile(r"\b(measles|h5n1|h5|bird flu|avian|botulism|listeria|e\. ?coli|hus\b|meningococcal|meningitis|hepatitis a|"
                            r"legionnaires|legionella|polio|anthrax|plague|rabies|ebola|marburg|diphtheria|cholera|typhoid|dengue|"
                            r"melioidosis|tuberculosis|\btb\b|nipah|oropouche)\b", re.I)
MODERATE_DISEASE = re.compile(r"\b(salmonella|pertussis|whooping cough|norovirus|mpox|monkeypox|shigella|cyclospora|campylobacter|vibrio|"
                              r"west nile|mumps|chickenpox|varicella|scabies|lyme|valley fever|cryptosporidium|giardia|hand, foot|"
                              r"strep|candida auris|c\. auris)\b", re.I)

WEATHER_ACT = {
    "Heat waves": ["Check on older relatives at least twice a day.", "Keep them in air conditioning, and make sure they drink fluids."],
    "Extreme cold": ["Check that heating works and there is a backup plan.", "Never use a generator, grill or oven to heat a home."],
    "Snow and ice storms": ["Refill medicines now and keep a week’s supply.", "Never run a generator indoors or in a garage."],
    "Hurricanes and tropical storms": ["Refill medicines and pack a go-bag with the medicine list.", "Know the evacuation zone and follow official orders."],
    "Floods": ["Never drive or walk through flood water.", "Move medicines and documents up high; boil water if told to."],
    "Wildfires": ["Keep windows closed and limit time outdoors.", "Have a go-bag ready and follow evacuation orders."],
    "Air quality": ["Limit time outdoors, especially for anyone with asthma, COPD or heart disease.", "Keep windows closed; use a filter if you have one."],
    "Tornadoes": ["Know the safest room: a basement or an interior room without windows.", "Keep phones charged and emergency alerts on."],
    "High winds": ["Charge phones and medical devices in case the power goes out.", "Stay away from trees and downed lines."],
    "Dust storms": ["Stay indoors, and pull off the road if caught driving.", "Protect lungs: anyone with asthma should keep inhalers close."],
}
OUTBREAK_ACT = ["Check that everyone is up to date on recommended vaccines.", "Call a doctor early if someone gets sick, and mention the outbreak."]
FOOD_OUTBREAK_ACT = ["Check your kitchen against any recall linked to this outbreak.", "Call a doctor for fever, bloody diarrhea or vomiting that won’t stop."]
RESP_ACT = ["Ask about flu, COVID-19 or RSV shots for older adults and babies.", "Keep tests at home, and test before visiting someone at higher risk."]
WW_ACT = ["Check that vaccines are up to date, especially measles for children.", "No cases reported yet: watch for official updates."]
SAFETY_ACT = ["Follow the instructions from local officials.", "Check on older relatives and neighbors nearby."]
MOSQUITO_ACT = ["Use insect repellent and empty standing water around the home.", "Call a doctor for fever with rash, headache or body aches, and mention the outbreak."]
MOSQUITO_RE = re.compile(r"dengue|west nile|zika|chikungunya|malaria|oropouche|eastern equine|yellow fever", re.I)

FOOD_RE = re.compile(r"\b(salmonella|listeria|e\. ?coli|botulism|cyclospora|norovirus|campylobacter|hepatitis a|vibrio|shigella)\b", re.I)


def _iso(s):
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _id(*parts):
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:12]


def tier(score, certainty):
    if score >= WARNING_AT and certainty >= 0.8:
        return "Warning"
    if score >= WATCH_AT:
        return "Watch"
    return ""


def make(kind, subject, state, postal, c, s, t, m, p, factors, **kw):
    score = round(100 * c * s * t * m * p)
    tr = tier(score, c)
    if not tr or not postal:
        return None
    w = {"id": _id(kind, subject, postal, ",".join(kw.get("counties") or [])), "key": f"{kind}|{subject.lower()}|{postal}",
         "tier": tr, "score": score, "kind": kind, "subject": subject, "state": postal, "state_name": state,
         "counties": kw.get("counties") or [], "cities": kw.get("cities") or [],
         "factors": factors, "push": not kw.get("fast"), "fast": bool(kw.get("fast"))}
    for k in ("title", "summary", "url", "source", "onset", "expires", "actions", "confidence"):
        if kw.get(k):
            w[k] = kw[k]
    return w


# ---------------------------------------------------------------------------- weather (NWS) and hazard news
def from_weather(item, postal, now):
    nws = item.get("nws") or {}
    event = nws.get("event") or ""
    if not event and item.get("official"):  # older items: the NWS event name leads the title ("Winter Storm Warning in Oregon: ...")
        m = re.match(r"^(.+?(?:Warning|Watch|Advisory|Statement|Alert)) in ", item.get("title") or "")
        event = m.group(1) if m else ""
    topic = item.get("topic") or ""
    state = (item.get("states") or [""])[0]
    exp = _iso(item.get("expires"))
    if exp and exp < now:
        return None
    if item.get("official"):
        sev = nws.get("severity") or ("Severe" if item.get("risk") == "High" else "Moderate")
        if sev not in ("Extreme", "Severe"):
            return None  # advisories and statements stay in the app, not in early warnings
        watch = item.get("status") == "Possible"
        c = 0.8 if watch else 1.0
        s = {"Extreme": 1.0, "Severe": 0.85}.get(sev, 0.6)
        urg = nws.get("urgency") or ("Future" if watch else "Expected")
        onset = _iso(nws.get("onset"))
        t = {"Immediate": 1.0, "Expected": 0.9}.get(urg, 0.75)
        if onset and onset - now > timedelta(hours=48):
            t = min(t, 0.75)
        p = 1.0 if item.get("counties") else 0.85
        when = "Now" if urg == "Immediate" else ("Expected soon" if urg == "Expected" else "Possible in the coming days")
        if onset and onset > now:
            when = "Starts " + onset.strftime("%a %b %-d, %-I %p").replace(" 0", " ") + " (local time)"
        if exp:
            when += " · until " + exp.strftime("%a %b %-d, %-I %p").replace(" 0", " ")
        conf = ("Official watch" if watch else "Official warning") + " from the National Weather Service"
        factors = [["How sure", conf], ["How severe", sev], ["When", when], ["Where", _where(item)]]
        title = f"{event or topic} in {state}" if event else item.get("title", "")
        return make("weather", event or topic, state, postal.get(state), c, s, t, 1.0, p, factors, counties=item.get("counties"),
                    title=title, summary=item.get("summary", "")[:280], url="https://www.weather.gov/alerts", source="National Weather Service",
                    onset=nws.get("onset"), expires=item.get("expires"), actions=WEATHER_ACT.get(topic, SAFETY_ACT), confidence=conf,
                    fast=bool(FAST.search(event)))
    # News about a hazard: only serious ones (deaths, evacuations, emergencies) reported by several outlets
    n = int(item.get("coverage") or 1)
    if item.get("risk") != "High" or n < 3 or item.get("social") or not item.get("states") or item.get("dup_of"):
        return None
    if not _fresh(item.get("published"), now, 48):
        return None
    c = 0.8 if n >= 5 else 0.7
    conf = f"Reported by {n} independent news outlets"
    out = []
    for st in item["states"][:3]:
        factors = [["How sure", conf], ["How severe", "Serious: deaths, evacuations or an emergency declaration reported"], ["When", "Happening now"], ["Where", st]]
        w = make("hazard", topic or "Disaster", st, postal.get(st), c, 0.9, 1.0, 1.0, 0.85 if not item.get("counties") else 1.0, factors,
                 counties=[x for x in (item.get("counties") or []) if x.startswith(postal.get(st, "?") + "|")], cities=item.get("cities"),
                 title=item.get("title", ""), url="https://sanivius.com/#item=" + item.get("id", ""), source=item.get("source", ""),
                 actions=WEATHER_ACT.get(topic, SAFETY_ACT), confidence=conf)
        if w:
            out.append(w)
    return out


def _where(item):
    cs = [c.split("|", 1)[1] for c in (item.get("counties") or [])]
    if not cs:
        return "Statewide"
    return ", ".join(cs[:4]) + (f" and {len(cs) - 4} more" if len(cs) > 4 else "")


def _fresh(ts, now, hours):
    d = _iso(ts)
    return bool(d and d >= now - timedelta(hours=hours))


# ---------------------------------------------------------------------------- outbreaks (verified events)
def from_event(e, postal, now):
    if e.get("country") != "United States" or e.get("level") not in ("Confirmed", "Corroborated"):
        return []
    dis = e.get("disease") or ""
    if SEASONAL.search(dis):
        return []  # flu, COVID-19 and RSV are covered by the 2-week outlook
    if not _fresh(e.get("last_seen") or e.get("first_seen"), now, 7 * 24):
        return []
    s = 1.0 if SEVERE_DISEASE.search(dis) else (0.8 if MODERATE_DISEASE.search(dis) else 0.6)
    trend = e.get("trend") or ""
    t = 1.0 if trend in ("New", "Rising") else 0.85
    new24 = int(e.get("new_24h") or 0)
    m = 1.0 if trend in ("New", "Rising") or new24 >= 10 else (0.85 if trend == "Ongoing" else 0.6)
    mom = {"New": "Newly reported", "Rising": "Rising"}.get(trend, trend or "Active") + (f": {new24} new reports in 24 hours" if new24 else "")
    fig = e.get("figures") or {}
    sev_txt = "Serious disease" if s == 1.0 else ("Moderate" if s == 0.8 else "Usually mild")
    if fig.get("cases"):
        sev_txt += f" · {fig['cases']:,} cases reported nationally" if isinstance(fig["cases"], int) else ""
    out = []
    states = e.get("states") or ([e["state"]] if e.get("state") else [])
    for st in states[:12]:
        c, conf, travel = state_evidence(e, st, postal.get(st, ""))
        if not c:
            continue  # the outbreak is real, but not shown to be in this state by an agency or 3 outlets
        s_st, sev_st = (min(s, 0.6), "Travel-related case; no local spread reported") if travel else (s, sev_txt)
        factors = [["How sure", conf], ["How severe", sev_st], ["Trend", mom], ["Where", st]]
        w = make("outbreak", dis, st, postal.get(st), c, s_st, t, m, 0.85, factors,
                 title=(f"Travel-related {dis} case in {st}" if travel else f"{dis} outbreak reported in {st}"), summary=(e.get("since_yesterday") or [""])[0] if isinstance(e.get("since_yesterday"), list) else "",
                 url="https://sanivius.com/#event=" + e.get("id", ""), source=e.get("first_official_source") or e.get("first_source") or "",
                 actions=FOOD_OUTBREAK_ACT if FOOD_RE.search(dis) else MOSQUITO_ACT if MOSQUITO_RE.search(dis) else OUTBREAK_ACT, confidence=conf)
        if w:
            out.append(w)
    return out


def state_evidence(e, st, code=""):
    """(certainty, words) that this outbreak is in this state: an official report naming the state (or from that state's own
    agency), or 3+ independent outlets naming it. A national story listing several states is not proof for each of them,
    and an event placed in a state by a report that never names it is not proof either."""
    name = re.compile(r"\b" + re.escape(st) + r"\b" + (r"|\b" + re.escape(code) + r"\b" if code else ""), re.I if not code else 0)
    name_ci = re.compile(r"\b" + re.escape(st) + r"\b", re.I)
    def names(r):
        t = (r.get("title") or "") + " " + (r.get("summary") or "")
        return bool(name_ci.search(t) or (code and re.search(r"\b" + re.escape(code) + r"\b", t)))
    rows = [r for r in (e.get("items") or []) if names(r) or (r.get("official") and name_ci.search(r.get("source") or ""))]
    official = [r for r in rows if r.get("official")]
    travel = rows and all(re.search(r"travel[- ](?:related|associated)|imported", r.get("title") or "", re.I) for r in rows)
    if official:
        return (1.0, f"Confirmed by {official[0].get('source') or 'an official agency'}", travel)
    n = len({(r.get("source") or "").lower() for r in rows if r.get("source")})
    if n >= 5:
        return (0.8, f"Reported by {n} independent news outlets", travel)
    if n >= 3:
        return (0.7, f"Reported by {n} independent news outlets", travel)
    return (0.0, "", travel)


# ---------------------------------------------------------------------------- 2-week outlook (flu, COVID-19, RSV)
def from_outlook(outlook, postal):
    out = []
    lv_name = {0: "Low", 1: "Low", 2: "Moderate", 3: "High", 4: "Very high"}
    for st, s in ((outlook or {}).get("states") or {}).items():
        for r in s.get("resp") or []:
            if r.get("outlook") != "rise" or r.get("confidence") not in ("High", "Medium"):
                continue
            p_rise = (((r.get("model") or {}).get("p") or {}).get("rise")) or 0
            if r.get("confidence") == "Medium" and p_rise < 0.75:
                continue
            c = 0.8 if r.get("confidence") == "High" else 0.7
            now_lv = int(r.get("now") or 0)
            s_ = 0.85 if now_lv >= 3 else 0.75
            m = 0.8 + 0.2 * min(1.0, p_rise)
            factors = [["How sure", f"{r['confidence']} confidence forecast from CDC wastewater, ER and hospital data" + (f" ({round(100 * p_rise)}% chance of a rise)" if p_rise else "")],
                       ["How severe", f"Activity is {lv_name.get(now_lv, 'Low').lower()} now"], ["When", "Next 2 weeks"], ["Where", st]]
            w = make("respiratory", r.get("virus", ""), st, postal.get(st), c, s_, 0.85, m, 0.85, factors,
                     title=f"{r.get('virus', '')} likely to rise in {st}", summary=r.get("why", "")[:200] if isinstance(r.get("why"), str) else "",
                     url="https://sanivius.com/#aware", source="CDC data, Sanivius forecast", actions=RESP_ACT, confidence=factors[0][1])
            if w:
                out.append(w)
    return out


# ---------------------------------------------------------------------------- wastewater detections (lab signal)
def from_wastewater(ww, postal, now, reported):
    out = []
    for st, bugs in ((ww or {}).get("states") or {}).items():
        for bug, v in (bugs or {}).items():
            if (v or {}).get("kind") != "detect" or not re.search(r"measles|h5|avian|mpox", bug, re.I):
                continue
            last = _iso(v.get("last") or v.get("last_detected") or v.get("week_end"))
            if last and last < now - timedelta(days=21):
                continue
            if any(st == rs and (rd in bug.lower() or bug.lower().split()[0] in rd) for rs, rd in reported):
                continue  # cases already reported there: the outbreak warning covers it
            s = 0.85 if re.search(r"measles|h5|avian", bug, re.I) else 0.7
            sites = v.get("detected_sites") or v.get("sites_detected")
            factors = [["How sure", "Lab detection in CDC wastewater testing"], ["How severe", "Serious disease" if s >= 0.85 else "Moderate"],
                       ["When", "Early signal: often before cases are reported"], ["Where", st + (f" ({sites} testing sites)" if sites else "")]]
            w = make("wastewater", bug, st, postal.get(st), 0.8, s, 0.8, 1.0, 0.85, factors,
                     title=f"{bug} found in {st} wastewater", summary="No cases reported in the state yet.", url=v.get("url") or "https://www.cdc.gov/nwss/",
                     source="CDC National Wastewater Surveillance System", actions=WW_ACT, confidence="Lab detection in CDC wastewater testing")
            if w:
                w["push"] = False  # an early signal for the app: no push until cases or an official notice follow
                out.append(w)
    return out


# ---------------------------------------------------------------------------- public safety (boil water, spills, shelter in place)
def from_safety(item, postal, now):
    if item.get("kind") != "Public safety" or item.get("risk") != "High" or item.get("social") or item.get("dup_of"):
        return []
    if not _fresh(item.get("published"), now, 48):
        return []
    n = int(item.get("coverage") or 1)
    if not item.get("official") and n < 3:
        return []
    c = 1.0 if item.get("official") else (0.8 if n >= 5 else 0.7)
    conf = "Official notice" if item.get("official") else f"Reported by {n} independent news outlets"
    out = []
    for st in (item.get("states") or [])[:3]:
        code = postal.get(st)
        cs = [x for x in (item.get("counties") or []) if code and x.startswith(code + "|")]
        ci = [x for x in (item.get("cities") or []) if code and x.startswith(code + "|")]
        factors = [["How sure", conf], ["How severe", "High risk"], ["When", "Happening now"], ["Where", ", ".join(x.split("|", 1)[1] for x in (cs + ci)[:4]) or st]]
        w = make("safety", item.get("topic") or "Public safety", st, code, c, 0.85, 1.0, 1.0, 1.0 if (cs or ci) else 0.85, factors,
                 counties=cs, cities=ci, title=item.get("title", ""), url="https://sanivius.com/#item=" + item.get("id", ""),
                 source=item.get("source", ""), actions=SAFETY_ACT, confidence=conf)
        if w:
            out.append(w)
    return out


def build(news, outlook, now, postal):
    """All current early warnings, strongest first, one per threat and place."""
    cands = []
    for i in news.get("items") or []:
        if i.get("category") != "Alerts" or i.get("status") == "Resolved":
            continue
        if i.get("kind") == "Natural hazard" and i.get("country") in ("United States", "", None):
            w = from_weather(i, postal, now)
            cands += w if isinstance(w, list) else ([w] if w else [])
        elif i.get("kind") == "Public safety":
            cands += from_safety(i, postal, now)
    reported = set()
    for e in news.get("events") or []:
        ws = from_event(e, postal, now)
        cands += ws
        for st in e.get("states") or []:
            reported.add((st, (e.get("disease") or "").lower()))
    cands += from_outlook(outlook, postal)
    cands += from_wastewater(news.get("wastewater"), postal, now, reported)
    best = {}
    for w in cands:  # one per threat and place: keep the strongest
        k = w["id"]
        if k not in best or w["score"] > best[k]["score"]:
            best[k] = w
    out = sorted(best.values(), key=lambda w: (-w["score"], w["state"], w["subject"]))
    return {"generated_at": now.isoformat(), "version": VERSION, "rules": {"warning": WARNING_AT, "watch": WATCH_AT},
            "count": len(out), "warnings": out[:600]}

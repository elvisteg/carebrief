"""Be aware: a two-week outlook built from everything Sanivius collects.

It is a transparent, rule-based forecast, not a black box: each prediction says what is likely, how
confident it is, why (the signals behind it) and what to do. Every day's respiratory outlooks are saved,
and two weeks later they are compared with what happened, so the published track record shows how often
the outlook was right. That history is what a learned model can later be trained on.
"""
import re
import datetime as dt
import json
import math
import os

LV = {"Very Low": 0, "Low": 1, "Moderate": 2, "High": 3, "Very High": 4}
VIRUSES = [("Influenza", "Flu"), ("COVID-19", "COVID-19"), ("RSV", "RSV")]
# Respiratory viruses usually climb from December and peak between December and February.
WINTER = {12: 1, 1: 1, 2: 0, 11: 1, 3: -1, 4: -1}

NEIGHBORS = {
    "Alabama": "Florida Georgia Mississippi Tennessee", "Alaska": "", "Arizona": "California Colorado Nevada New_Mexico Utah",
    "Arkansas": "Louisiana Mississippi Missouri Oklahoma Tennessee Texas", "California": "Arizona Nevada Oregon",
    "Colorado": "Arizona Kansas Nebraska New_Mexico Oklahoma Utah Wyoming", "Connecticut": "Massachusetts New_York Rhode_Island",
    "Delaware": "Maryland New_Jersey Pennsylvania", "District of Columbia": "Maryland Virginia", "Florida": "Alabama Georgia",
    "Georgia": "Alabama Florida North_Carolina South_Carolina Tennessee", "Hawaii": "", "Idaho": "Montana Nevada Oregon Utah Washington Wyoming",
    "Illinois": "Indiana Iowa Kentucky Missouri Wisconsin", "Indiana": "Illinois Kentucky Michigan Ohio",
    "Iowa": "Illinois Minnesota Missouri Nebraska South_Dakota Wisconsin", "Kansas": "Colorado Missouri Nebraska Oklahoma",
    "Kentucky": "Illinois Indiana Missouri Ohio Tennessee Virginia West_Virginia", "Louisiana": "Arkansas Mississippi Texas",
    "Maine": "New_Hampshire", "Maryland": "Delaware District_of_Columbia Pennsylvania Virginia West_Virginia",
    "Massachusetts": "Connecticut New_Hampshire New_York Rhode_Island Vermont", "Michigan": "Indiana Ohio Wisconsin",
    "Minnesota": "Iowa North_Dakota South_Dakota Wisconsin", "Mississippi": "Alabama Arkansas Louisiana Tennessee",
    "Missouri": "Arkansas Illinois Iowa Kansas Kentucky Nebraska Oklahoma Tennessee", "Montana": "Idaho North_Dakota South_Dakota Wyoming",
    "Nebraska": "Colorado Iowa Kansas Missouri South_Dakota Wyoming", "Nevada": "Arizona California Idaho Oregon Utah",
    "New Hampshire": "Maine Massachusetts Vermont", "New Jersey": "Delaware New_York Pennsylvania",
    "New Mexico": "Arizona Colorado Oklahoma Texas Utah", "New York": "Connecticut Massachusetts New_Jersey Pennsylvania Vermont",
    "North Carolina": "Georgia South_Carolina Tennessee Virginia", "North Dakota": "Minnesota Montana South_Dakota",
    "Ohio": "Indiana Kentucky Michigan Pennsylvania West_Virginia", "Oklahoma": "Arkansas Colorado Kansas Missouri New_Mexico Texas",
    "Oregon": "California Idaho Nevada Washington", "Pennsylvania": "Delaware Maryland New_Jersey New_York Ohio West_Virginia",
    "Rhode Island": "Connecticut Massachusetts", "South Carolina": "Georgia North_Carolina",
    "South Dakota": "Iowa Minnesota Montana Nebraska North_Dakota Wyoming", "Tennessee": "Alabama Arkansas Georgia Kentucky Mississippi Missouri North_Carolina Virginia",
    "Texas": "Arkansas Louisiana New_Mexico Oklahoma", "Utah": "Arizona Colorado Idaho Nevada New_Mexico Wyoming",
    "Vermont": "Massachusetts New_Hampshire New_York", "Virginia": "District_of_Columbia Kentucky Maryland North_Carolina Tennessee West_Virginia",
    "Washington": "Idaho Oregon", "West Virginia": "Kentucky Maryland Ohio Pennsylvania Virginia",
    "Wisconsin": "Illinois Iowa Michigan Minnesota", "Wyoming": "Colorado Idaho Montana Nebraska South_Dakota Utah",
    "Puerto Rico": "",
}
NEIGHBORS = {k: [x.replace("_", " ") for x in v.split()] for k, v in NEIGHBORS.items()}

ACTIONS = {
    "Influenza": {"rise": "Get a flu shot now if you have not: it takes about 2 weeks to protect you. Stay home when sick; antiviral medicine works best when started early, so call your doctor quickly if you are at higher risk.",
                  "steady": "A flu shot still helps this season. Wash hands and stay home when sick.", "ease": "Flu is easing, but it can still spread: stay home when sick."},
    "COVID-19": {"rise": "Check that you are up to date on COVID-19 vaccine, keep a few home tests, and test before visiting someone at higher risk.",
                 "steady": "Keep a few home tests; test before visiting someone at higher risk.", "ease": "COVID-19 is easing. Test if you have symptoms."},
    "RSV": {"rise": "RSV is most serious for babies and older adults. Ask your doctor or pharmacist about RSV protection for older adults, people at higher risk and infants. Keep sick people away from babies.",
            "steady": "Keep sick people away from babies and older relatives.", "ease": "RSV is easing; keep washing hands around babies."},
}
SPREAD_ACT = {
    "Measles": "Check that everyone in your family has 2 doses of MMR vaccine (see your vaccination records or ask your doctor). Measles spreads very easily.",
    "Avian influenza": "Avoid contact with sick or dead birds and animals, and do not drink raw milk.",
    "Mpox": "Learn the symptoms (new rash, fever); vaccination is available for people at higher risk.",
    "Salmonella": "Check food recalls in Quick check, and cook and store food safely.", "E. coli": "Check food recalls in Quick check; wash produce and cook meat thoroughly.",
    "Listeria": "Check food recalls in Quick check; people who are pregnant or over 65 should avoid higher-risk foods such as deli meats and soft cheeses.",
}
SEASONAL = {
    1: ["Flu, RSV and COVID-19 usually peak in December to February.", "Carbon monoxide poisoning rises in winter: never run generators, grills or cars indoors or in a garage, and check your CO alarm.", "Norovirus (stomach bug) season: wash hands with soap and water; hand sanitizer does not work well against it."],
    2: ["Flu often stays high through February, with a second wave in some years.", "Carbon monoxide risk stays high during cold snaps and power outages.", "Norovirus season continues: wash hands with soap and water."],
    3: ["Respiratory illness usually starts to ease.", "Spring storms and tornadoes begin in many states: keep a 7-day supply of medicines.", "Allergy season starts in the South."],
    4: ["Tick season begins: check for ticks after time outdoors.", "Tornado and flood season: keep a 7-day supply of medicines and a copy of your prescriptions.", "Allergy season peaks in many areas."],
    5: ["Ticks are very active: use repellent and check for ticks.", "Swimming and boating season: Vibrio infections rise in warm coastal water.", "First heat waves: check on older neighbors."],
    6: ["Heat illness rises: drink water and know the signs of heat stroke.", "Hurricane season starts June 1: keep medicines and records ready.", "Ticks and mosquitoes are active."],
    7: ["Heat is the deadliest weather hazard: check on people who live alone.", "COVID-19 often has a summer wave.", "Mosquito-borne West Nile virus season begins."],
    8: ["Peak hurricane and wildfire season: plan for medicine refills and air quality.", "West Nile virus peaks: use repellent at dusk.", "Back to school: check vaccinations."],
    9: ["Peak hurricane season: keep a 7-day supply of medicines.", "Flu and COVID-19 vaccines become available: fall is a good time to get them.", "Wildfire smoke risk continues in the West."],
    10: ["Get your flu and COVID-19 vaccines before winter.", "RSV season starts: ask about protection for older adults and infants.", "Hurricane season continues to November 30."],
    11: ["Flu, RSV and COVID-19 start rising: vaccines take about 2 weeks to work.", "Holiday travel spreads infections.", "Norovirus season begins."],
    12: ["Flu, RSV and COVID-19 usually climb through December and peak in December to February.", "Holiday gatherings and travel spread infections: stay home when sick and test before visiting someone at higher risk.", "Carbon monoxide poisoning rises in winter: never use generators, grills or cars indoors."],
}


def _iso(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


def _phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def forecast(pts, ww_trend):
    """Two-week forecast of the share of ER visits from the weekly series: a damped trend on the log scale, nudged by the
    wastewater trend (which leads ER visits by 1 to 2 weeks), with an uncertainty band from recent week-to-week swings.
    Returns history, forecast points with an 80% band, and the probabilities of rise / steady / ease over 2 weeks."""
    pts = [(w, v) for w, v in pts if v and v > 0]
    if len(pts) < 6:
        return None
    y = [math.log(v) for _, v in pts]
    last4 = y[-4:]
    n = len(last4)
    xm, ym = (n - 1) / 2, sum(last4) / n
    b = sum((i - xm) * (v - ym) for i, v in enumerate(last4)) / sum((i - xm) ** 2 for i in range(n))
    d = [y[i] - y[i - 1] for i in range(max(1, len(y) - 8), len(y))]
    md = sum(d) / len(d)
    sd = max(0.10, math.sqrt(sum((x - md) ** 2 for x in d) / max(1, len(d) - 1)))  # at least ±10% a week: ER data is noisy and gets revised
    phi, a = 0.85, {"rising": 0.04, "falling": -0.04}.get(ww_trend, 0.0)
    mu1 = b * phi + a
    mu2 = mu1 + b * phi ** 2 + a
    sd1, sd2 = sd, sd * math.sqrt(2) * 1.25 + 0.04  # extra room for trend error and turning points
    last_w = dt.date.fromisoformat(pts[-1][0])
    fc = []
    for h, mu, s_ in ((1, mu1, sd1), (2, mu2, sd2)):
        fc.append([(last_w + dt.timedelta(weeks=h)).isoformat(), round(math.exp(y[-1] + mu), 3),
                   round(math.exp(y[-1] + mu - 1.2816 * s_), 3), round(math.exp(y[-1] + mu + 1.2816 * s_), 3)])
    # A new, simple model should never sound certain: chances are kept between 5% and 90%.
    p_rise = min(0.9, max(0.05, 1 - _phi((math.log(1.1) - mu2) / sd2)))
    p_ease = min(0.9, max(0.05, _phi((math.log(0.9) - mu2) / sd2)))
    if p_rise + p_ease > 0.95:
        p_rise, p_ease = p_rise / (p_rise + p_ease) * 0.95, p_ease / (p_rise + p_ease) * 0.95
    return {"hist": [[w, round(v, 3)] for w, v in pts[-16:]], "fc": fc, "mu2": round(mu2, 4), "sd2": round(sd2, 4),
            "change": round((math.exp(mu2) - 1) * 100, 1), "weekly": round((math.exp(b) - 1) * 100, 1),
            "p": {"rise": round(p_rise, 3), "steady": round(max(0.0, 1 - p_rise - p_ease), 3), "ease": round(p_ease, 3)}}


def respiratory(st, ww, er, hosp, month, series=None):
    """One outlook per virus for a state (or the nation)."""
    out = []
    for key, label in VIRUSES:
        w, e, h = (ww or {}).get(key) or {}, (er or {}).get(key) or {}, (hosp or {}).get(key) or {}
        if not w and not e:
            continue
        score, why, signals = 0, [], 0
        wl, wt = w.get("level"), w.get("trend")
        if w.get("kind") == "level" and wl:
            signals += 1
            score += {"rising": 2, "falling": -2}.get(wt, 0) + (1 if LV.get(wl, 0) >= 3 else 0)
            why.append(f"Wastewater: {wl.lower()} and {wt or 'steady'} ({w.get('sites', 0)} site{'' if w.get('sites') == 1 else 's'}, week of {w.get('week_end', '')}). Wastewater usually changes 1 to 2 weeks before illness does.")
        if e:
            signals += 1
            score += {"rising": 1, "falling": -1}.get(e.get("trend"), 0)
            why.append(f"Emergency room visits: {e.get('level', '').lower()} ({e.get('pct', 0)}% of visits) and {e.get('trend', 'steady')}.")
        cp = h.get("change_pct")
        if isinstance(cp, (int, float)):
            score += 1 if cp >= 20 else -1 if cp <= -20 else 0
            if abs(cp) >= 10:
                why.append(f"Hospital admissions {'up' if cp > 0 else 'down'} {abs(cp)}% in a week.")
        season = WINTER.get(month, 0) if wt != "falling" else 0
        score += season
        if season > 0:
            why.append("Season: these viruses usually climb from December and peak between December and February.")
        lead_up, lead_down = wt == "rising", wt == "falling"
        f = forecast((series or {}).get(key) or [], wt)
        if f:
            p = f["p"]
            why.insert(0, f"Model: ER visits changed {f['weekly']:+.0f}% a week over the last 4 weeks; expected change in 2 weeks {f['change']:+.0f}% (80% range shown on the chart).")
            if p["rise"] >= 0.5:
                outlook = "rise"
            elif p["ease"] >= 0.5:
                outlook = "ease"
            elif f["weekly"] > 0 and lead_down:
                outlook = "peak"
            elif p["steady"] >= 0.5:
                outlook = "steady"
            else:
                outlook = "may_rise" if p["rise"] > p["ease"] else "steady"
            top = max(p.values())
            conf = "High" if top >= 0.7 else "Medium" if top >= 0.5 else "Low"
        elif lead_down and e.get("trend") == "rising":
            outlook = "peak"
        elif score >= 3:
            outlook = "rise"
        elif score >= 1:
            outlook = "may_rise"
        elif score <= -2:
            outlook = "ease"
        else:
            outlook = "steady"
        agree = (lead_up and e.get("trend") == "rising") or (lead_down and e.get("trend") == "falling")
        if not f:
            conf = "High" if signals >= 2 and agree else "Medium" if signals >= 2 or (signals == 1 and abs(score) >= 3) else "Low"
        now = max(LV.get(wl, 0) if wl else 0, LV.get(e.get("level"), 0))
        act = ACTIONS[key]["rise" if outlook in ("rise", "may_rise", "peak") else "ease" if outlook == "ease" else "steady"]
        out.append({"virus": label, "key": key, "outlook": outlook, "confidence": conf, "now": now, "score": score, "model": f,
                    "why": why, "action": act, "er_pct": e.get("pct"), "week_end": w.get("week_end") or e.get("week_end")})
    return out


_STOP = set("the a an and of to in on for at is this will what how here's heres your you near through begin begins with by from".split())


def _words(t):
    return {w for w in re.findall(r"[a-z]{3,}", (t or "").lower()) if w not in _STOP}


def _dedupe_disrupt(rows):
    """Several headlines about one event (four stories on the same marathon) show once."""
    out = []
    for r in rows:
        w = _words(r["title"])
        if any(o["type"] == r["type"] and len(w & _words(o["title"])) >= 2 for o in out):
            continue
        out.append(r)
    return out


def build(news, now, history=None, series=None):
    month = now.month
    wwS = (news.get("wastewater") or {}).get("states") or {}
    clin = news.get("clinical") or {}
    cS, cN = clin.get("states") or {}, clin.get("national") or {}
    states = sorted(set(NEIGHBORS) | set(wwS) | set(cS))
    out = {"generated_at": now.isoformat(), "horizon_days": 14, "national": {}, "states": {},
           "seasonal": SEASONAL.get(month, [])}
    series = series or {}
    out["national"]["resp"] = respiratory("United States", (news.get("wastewater") or {}).get("national"), cN.get("er"), cN.get("hosp"), month, series.get("US"))
    us_events = [e for e in news.get("events", []) if e.get("country") == "United States" and e.get("level") in ("Confirmed", "Corroborated")]
    items = news.get("items", [])
    for st in states:
        c = cS.get(st) or {}
        s = {"resp": respiratory(st, wwS.get(st), c.get("er"), c.get("hosp"), month, series.get(st)), "spread": [], "disrupt": []}
        # Outbreaks that may reach the state: active nearby and growing, or found in the state's wastewater
        nb = set(NEIGHBORS.get(st, []))
        seen = set()
        for e in sorted(us_events, key=lambda x: -(x.get("new_24h") or 0)):
            est = set(e.get("states") or ([e["state"]] if e.get("state") else []))
            dis = e["disease"]
            if (dis, st) in seen or dis in ("COVID-19", "Influenza", "RSV"):  # seasonal viruses are covered by the respiratory outlook
                continue
            if st in est:
                if e.get("trend") in ("Rising", "New"):
                    seen.add((dis, st))
                    s["spread"].append({"disease": dis, "event": e["id"], "chance": "Here now", "why": (f"Newly reported in {st}" if e['trend'] == 'New' else f"Active in {st} and rising") + (f" ({e.get('new_24h')} new reports in 24 hours)." if e.get('new_24h') else "."), "action": SPREAD_ACT.get(dis, "Follow your local health department's advice.")})
                continue
            near = sorted(nb & est)
            if near and e.get("trend") in ("Rising", "New", "Ongoing"):
                seen.add((dis, st))
                chance = "Elevated" if len(near) >= 2 or (e.get("new_24h") or 0) >= 10 else "Possible"
                s["spread"].append({"disease": dis, "event": e["id"], "chance": chance, "why": f"{e['level']} in neighboring {', '.join(near)} and {e['trend'].lower()}.", "action": SPREAD_ACT.get(dis, "Follow your local health department's advice.")})
        for dis, w in ((wwS.get(st) or {}).items()):
            if isinstance(w, dict) and w.get("kind") == "detect" and w.get("detected_sites") and (dis, st) not in seen:
                where = f" ({', '.join(w.get('counties')[:3])} {'County' if len(w.get('counties')) == 1 else 'counties'})" if w.get("counties") else ""
                s["spread"].append({"disease": dis, "event": "", "chance": "Signal", "why": f"Found in wastewater at {w['detected_sites']} of {w.get('sites')} sites in {st}{where}, last on {w.get('last_detect') or 'a recent date'}. Wastewater can show a virus before people get tested.", "action": SPREAD_ACT.get(dis, "Watch for official updates.")})
        s["spread"] = s["spread"][:4]
        # Disruptions ahead: severe weather, care access problems and big events
        for i in items:
            if st not in (i.get("states") or []):
                continue
            pub = _iso(i.get("published"))
            if not pub or (now - pub).days > 4:
                continue
            k = i.get("kind")
            if k == "Natural hazard" and i.get("risk") in ("High", "Moderate") and i.get("official"):
                s["disrupt"].append({"type": "Weather", "title": i["title"], "id": i["id"], "risk": i.get("risk"), "action": "Refill medicines now and keep a 7-day supply; charge phones and medical devices; know where you would go if the power goes out."})
            elif k == "Care access" and (now - pub).days <= 7:
                s["disrupt"].append({"type": "Care access", "title": i["title"], "id": i["id"], "risk": i.get("risk"), "action": "Call ahead before you go, and know your backup pharmacy and ER."})
            elif k == "Major event" and i.get("status") in ("Disruption expected", "Planned"):
                s["disrupt"].append({"type": "Big event", "title": i["title"], "id": i["id"], "risk": i.get("risk"), "action": "Expect road closures: plan extra time to reach hospitals, clinics and pharmacies."})
        s["disrupt"] = _dedupe_disrupt(sorted(s["disrupt"], key=lambda x: {"High": 0, "Moderate": 1}.get(x.get("risk"), 2)))[:4]
        out["states"][st] = s
    out["track"] = track_record(history or [], now)
    return out


def snapshot(outlook, now):
    """Today's respiratory outlooks, kept so they can be checked in two weeks."""
    rows = {}
    for st, s in outlook["states"].items():
        for r in s["resp"]:
            if r.get("er_pct") is not None:
                rows[f"{st}|{r['key']}"] = [r["outlook"], r["er_pct"]]
    return {"date": now.strftime("%Y-%m-%d"), "resp": rows}


def track_record(history, now):
    """Compare outlooks made 14 to 21 days ago with ER visits now: rise = up more than 10%, ease = down more than 10%."""
    if not history:
        return {"checked": 0, "right": 0, "since": None}
    latest = history[-1]["resp"]
    checked = right = 0
    since = None
    for h in history:
        d = dt.date.fromisoformat(h["date"])
        if not 14 <= (now.date() - d).days <= 21:
            continue
        since = since or h["date"]
        for k, (o, pct0) in h["resp"].items():
            if k not in latest or not pct0:
                continue
            change = (latest[k][1] - pct0) / pct0
            happened = "rise" if change > 0.10 else "ease" if change < -0.10 else "steady"
            ok = (o in ("rise", "may_rise") and happened == "rise") or (o == "ease" and happened == "ease") or (o in ("steady", "peak") and happened != "rise") or (o == "may_rise" and happened == "steady")
            checked += 1
            right += ok
    return {"checked": checked, "right": right, "since": since}


def load_history(path):
    rows = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    return rows


def save_snapshot(path, snap):
    rows = load_history(path)
    if any(r["date"] == snap["date"] for r in rows):
        return False
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(snap) + "\n")
    return True

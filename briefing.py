"""Daily email briefing: one email per subscriber, built for their state, county or city, and topics.

Subscribers live in a Brevo list (double opt-in through the sign-up form on the site). Each contact has
the attributes STATE (full name, e.g. "Texas"), AREA (county or city name in that state, optional) and
TOPICS (comma-separated codes, see TOPICS below). Emails go out through Brevo's transactional API, grouped
so that people with the same state, area and topics share one rendered email.

Usage:
  python briefing.py --dry-run --state Texas --area "Harris County" --out /tmp/b.html   # render only
  python briefing.py --test-email you@example.com --state Texas --area Houston            # send one test
  python briefing.py                                                                      # send to the list
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SITE = "https://sanivius.com/"
try:
    from signals import COUNTRIES
except Exception:  # noqa: BLE001
    COUNTRIES = []
COUNTRY_SET = set()  # the site covers the US only
API = "https://api.brevo.com/v3"
LIST_ID = int(os.environ.get("BREVO_LIST_ID", "3"))
SENDER = {"name": "Sanivius", "email": os.environ.get("BRIEFING_SENDER", "alerts@sanivius.com")}
DAILY_LIMIT = int(os.environ.get("BREVO_DAILY_LIMIT", "290"))  # free plan: 300 a day

TOPICS = {
    "threats": "Disease threats",
    "access": "Care access",
    "recalls": "Recalls",
    "drug-device-safety": "Drug and device safety",
    "scams-fraud": "Scams and fraud",
    "hazards": "Weather and natural hazards",
    "safety": "Shootings and security",
    "events": "Major events",
    "social": "Social and environmental risks",
    "providers": "Provider and facility safety",
}
DEFAULT_TOPICS = ["threats", "access", "recalls", "drug-device-safety", "scams-fraud", "hazards"]
# old sign-up values (before December 2026) mapped to the new codes
ALIASES = {"health-alerts": "threats", "outbreaks": "threats", "social-risk": "social"}
FOREIGN_RE = re.compile(r"\b(canad\w+|ontario|quebec|british columbia|fnha|northern health|nhs|uk|britain|british|england|scotland|wales|ireland|"
                        r"telford|london|pakistan\w*|punjab|india\w*|nigeria\w*|ogun|lagos|kenya\w*|australia\w*|philippines|filipino|"
                        r"malaysia\w*|singapore|ghana\w*|south africa\w*|bangladesh\w*|sri lanka\w*|europe\w*)\b", re.I)
FOODDRUG = {"Food", "Drugs and medical devices", "Cosmetics and personal care"}

CODE = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO", "Connecticut": "CT",
        "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
        "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
        "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
        "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
        "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
        "Puerto Rico": "PR", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX",
        "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY"}


# ---------- data ----------

def get_json(src):
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": "Sanivius briefing", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    with open(src, encoding="utf-8") as f:
        return json.load(f)


def is_pro(raw):
    """True if this contact joined the Sanivius Pro waitlist (TOPICS contains 'pro' or 'pro-only')."""
    return any(t.strip().lower() in ("pro", "pro-only") for t in re.split(r"[,;|\s]+", raw or ""))


def wants_no_briefing(raw):
    """True if the contact joined only the Pro waitlist and turned the daily briefing off."""
    return any(t.strip().lower() == "pro-only" for t in re.split(r"[,;|\s]+", raw or ""))


def parse_topics(raw):
    out = []
    for t in re.split(r"[,;|\s]+", raw or ""):
        t = ALIASES.get(t.strip().lower(), t.strip().lower())
        if t in TOPICS and t not in out:
            out.append(t)
    return out or list(DEFAULT_TOPICS)


def resolve_area(state, area, local):
    """(label, county keys like 'TX|Harris County', city keys) for an area name, or ('', [], [])."""
    if not area or not local:
        return "", [], []
    code = CODE.get(state, "")
    a = area.strip()
    counties = local.get("counties", {})
    cities = local.get("cities", {})
    low = {k.lower(): k for k in counties}
    if a.lower() in low:
        k = low[a.lower()]
        return k, [f"{code}|{k}"], []
    lowc = {k.lower(): k for k in cities}
    name = re.sub(r",\s*[A-Z]{2}$", "", a).strip()
    if name.lower() in lowc:  # a city wins over a county of the same name ("Houston" is the city)
        k = lowc[name.lower()]
        return k, [f"{code}|{c}" for c in cities[k]], [f"{code}|{k}"]
    if a.lower() + " county" in low:
        k = low[a.lower() + " county"]
        return k, [f"{code}|{k}"], []
    return "", [], []


def recent(i, now, hours):
    try:
        return datetime.fromisoformat(i["published"]) >= now - timedelta(hours=hours)
    except (KeyError, ValueError):
        return False


def in_state(i, state):
    return state in (i.get("states") or [])


AW_WORDS = {"rise": "likely to rise", "may_rise": "may rise", "peak": "near its peak", "ease": "likely to ease", "steady": "steady"}


def aware_section(outlook, state):
    """Be aware: the 2-week outlook for the subscriber's state (or the nation), as the first section of the email."""
    s = (outlook.get("states") or {}).get(state) if state in CODE else None
    resp = (s or {}).get("resp") or (outlook.get("national") or {}).get("resp") or []
    rows = []
    for r in resp:
        if r.get("outlook") in ("rise", "may_rise", "peak") or r.get("confidence") == "High":
            m = r.get("model") or {}
            p = m.get("p") or {}
            chance = f" · {round(100 * p['rise'])}% chance of rising" if p.get("rise") is not None and r["outlook"] in ("rise", "may_rise") else ""
            rows.append((f"{r['virus']}: {AW_WORDS.get(r['outlook'], r['outlook'])} over the next 2 weeks", SITE + "#aware",
                         f"{r['confidence']} confidence{chance}", r.get("action", "").split(". ")[0].rstrip(".") + "."))
    for x in ((s or {}).get("spread") or [])[:2]:
        if x.get("chance") in ("Here now", "Elevated"):
            rows.append((f"{x['disease']}: {'in your state now' if x['chance'] == 'Here now' else 'elevated chance of reaching you'}", SITE + "#aware", x.get("why", ""), x.get("action", "").split(". ")[0].rstrip(".") + "."))
    if not rows:
        return None
    return ("Next 2 weeks", rows[:4], "Forecasts from CDC wastewater and ER data; estimates, not certainties.")


def build(news, state, area_label, county_keys, city_keys, topics, local, now, hours=26):
    """Sections for one email: list of (heading, [(title, url, meta, note)], footnote)."""
    items = [i for i in news.get("items", []) if i.get("category") == "Alerts"]
    loc = state if state in CODE else "the US"
    us = lambda i: i.get("country") == "United States" or "United States" in (i.get("countries") or [])
    other_states = re.compile(r"\b(" + "|".join(re.escape(x) for x in CODE if x != state and x != "Washington") + r")\b")

    def nearby(i):
        """US items that are not about another state: tagged for this state, or national and not naming elsewhere."""
        if in_state(i, state):
            return True
        if i.get("states") or (i.get("country") not in ("", "United States")) or FOREIGN_RE.search(i["title"]):
            return False
        return not other_states.search(i["title"])
    sections = []
    ago = lambda i: _ago(i.get("published"), now)

    # Your area
    if area_label:
        area_items = [i for i in items if recent(i, now, 48) and (set(i.get("counties") or []) & set(county_keys) or set(i.get("cities") or []) & set(city_keys))]
        area_items.sort(key=lambda i: (i.get("risk") != "High", i.get("published", "")), reverse=False)
        rows = [(i["title"], i["url"], f"{_kind(i)} · {i.get('source', '')} · {ago(i)}", i.get("impact") or "") for i in area_items[:8]]
        c = (local or {}).get("counties", {}).get(county_keys[0].split("|", 1)[1], {}) if county_keys else {}
        er = c.get("er") or {}
        note = ""
        if er:
            note = "ER visits this week: " + ", ".join(f"{k.replace('Influenza', 'flu')} {v.get('level', '').lower()}{' and rising' if v.get('trend') == 'rising' else ''}" for k, v in er.items()) + "."
        if not rows and not note:
            rows = [("No new alerts for your area in the last two days.", "", "", "")]
        sections.append((f"In {area_label}", rows, note))

    # Disease threats
    if "threats" in topics:
        evs = [e for e in news.get("events", []) if e.get("country") == "United States" and (state in (e.get("states") or []) or not e.get("states"))]
        evs = [e for e in evs if e.get("level") in ("Confirmed", "Corroborated") and ((e.get("new_24h") or 0) > 0 or _recent_iso(e.get("first_seen"), now, hours))]
        evs.sort(key=lambda e: ({"Confirmed": 0, "Corroborated": 1}.get(e.get("level"), 2), -(e.get("new_24h") or 0)))
        rows, seen = [], set()
        for e in evs:
            if e["disease"] in seen or len(rows) >= 6:
                continue
            seen.add(e["disease"])
            where = state if state in (e.get("states") or []) else "US"
            meta = f"{e.get('level')} · {e.get('trend', '').lower() or 'steady'} · {e.get('new_24h') or 0} new report{'' if e.get('new_24h') == 1 else 's'} in 24 h"
            fig = e.get("figures") or {}
            note = f"{fig.get('cases'):,} cases reported ({fig.get('source')})" if fig.get("cases") else ""
            rows.append((f"{e['disease']} ({where})", SITE + "#threats", meta, note))
        ch = ((news.get("clinical") or {}).get("states") or {}).get(state, {}).get("er") or {}
        foot = ("ER visits in " + state + ": " + ", ".join(f"{k.replace('Influenza', 'flu')} {v.get('level', '').lower()}{' (rising)' if v.get('trend') == 'rising' else ''}" for k, v in ch.items()) + ".") if ch else ""
        sections.append(("Disease threats", rows or [("No new disease threat reports for " + state + " since yesterday.", "", "", "")], foot))

    def add(code, heading, pick, limit=6, foot=""):
        if code not in topics:
            return
        found = [i for i in items if pick(i)]
        found.sort(key=lambda i: (i.get("risk") != "High", -_ts(i.get("published"))))
        rows = [(i["title"], i["url"], " · ".join(x for x in (_badge(i), i.get("source", ""), ago(i)) if x),
                 i.get("action") or i.get("impact") or "") for i in found[:limit]]
        more = len(found) - limit
        if more > 0:
            foot = (foot + " " if foot else "") + f"{more} more on the site."
        if rows:
            sections.append((heading, rows, foot))

    add("access", "Care access in " + loc, lambda i: i.get("kind") == "Care access" and recent(i, now, 48) and i.get("status") != "Resolved"
        and (in_state(i, state) or (i.get("official") and i.get("risk") == "High") or (nearby(i) and i.get("topic") == "Coverage changes")), 6,
        (f"{news['shortages']['current']} drugs are in shortage now (FDA)." if (news.get("shortages") or {}).get("current") else ""))
    add("recalls", "Recalls", lambda i: i.get("kind") == "Recall" and recent(i, now, hours) and i.get("official")
        and (i.get("topic") in FOODDRUG or i.get("risk") == "High"), 8)
    add("drug-device-safety", "Drug and device safety", lambda i: i.get("kind") == "Drug and device safety" and recent(i, now, hours))
    add("scams-fraud", "Scams and fraud", lambda i: i.get("kind") == "Scam and fraud" and recent(i, now, hours) and nearby(i), 4)
    add("hazards", "Weather and natural hazards in " + loc, lambda i: i.get("kind") == "Natural hazard" and recent(i, now, hours)
        and in_state(i, state) and i.get("risk") == "High" and not i.get("social"))
    add("safety", "Shootings and security in " + loc, lambda i: i.get("kind") == "Public safety" and recent(i, now, hours) and in_state(i, state), 5,
        "News reports. In an emergency call 911; for crisis support call or text 988.")
    add("events", "Major events in " + loc, lambda i: i.get("kind") == "Major event" and recent(i, now, 48) and in_state(i, state), 4,
        "Road closures and crowds can slow ambulances; allow extra time to reach care.")
    add("social", "Social and environmental risks in " + loc, lambda i: i.get("kind") == "Social risk" and recent(i, now, hours) and i.get("health_link")
        and in_state(i, state), 4)
    add("providers", "Provider and facility safety in " + loc, lambda i: i.get("kind") == "Provider safety" and recent(i, now, 72) and in_state(i, state), 5,
        "An allegation is not a finding of wrongdoing.")
    return sections


def build_country(news, country, topics, now, hours=26):
    """Sections for a subscriber outside the US: threats and alerts in their country, then global outbreaks."""
    items = [i for i in news.get("items", []) if i.get("category") == "Alerts" and not i.get("dup_of")]
    here = lambda i: country in (i.get("countries") or []) or i.get("country") == country
    ago = lambda i: _ago(i.get("published"), now)
    sections = []
    if "threats" in topics:
        evs = [e for e in news.get("events", []) if e.get("country") == country
               and ((e.get("new_24h") or 0) > 0 or _recent_iso(e.get("last_seen"), now, 72))]
        evs.sort(key=lambda e: ({"Confirmed": 0, "Corroborated": 1}.get(e.get("level"), 2), -(e.get("new_24h") or 0)))
        rows = [(f"{e['disease']} ({country})", SITE + "#threats", f"{e.get('level')} · {e.get('trend', '').lower() or 'steady'} · {e.get('new_24h') or 0} new report{'' if e.get('new_24h') == 1 else 's'} in 24 h", "") for e in evs[:6]]
        sections.append((f"Disease threats in {country}", rows or [(f"No new disease threat reports for {country} since yesterday.", "", "", "")],
                         "Coverage outside the US is thinner; check your national health ministry too."))
    found = [i for i in items if here(i) and recent(i, now, 48)]
    found.sort(key=lambda i: (i.get("risk") != "High", -_ts(i.get("published"))))
    rows = [(i["title"], i["url"], " · ".join(x for x in (_kind(i), _badge(i), i.get("source", ""), ago(i)) if x), i.get("action") or i.get("impact") or "") for i in found[:8]]
    if rows:
        sections.append((f"Alerts in {country}", rows, f"{len(found) - 8} more on the site." if len(found) > 8 else ""))
    if "threats" in topics:
        glob = [i for i in items if i.get("official") and i.get("kind") == "Outbreak notice" and recent(i, now, 48) and not here(i)]
        glob.sort(key=lambda i: -_ts(i.get("published")))
        rows = [(i["title"], i["url"], " · ".join(x for x in (i.get("country") or "", i.get("source", ""), ago(i)) if x), "") for i in glob[:5]]
        if rows:
            sections.append(("Outbreaks elsewhere (official notices)", rows, ""))
    return sections


def _ts(s):
    try:
        return datetime.fromisoformat(s).timestamp()
    except (TypeError, ValueError):
        return 0


def _recent_iso(s, now, hours):
    try:
        return datetime.fromisoformat(s) >= now - timedelta(hours=hours)
    except (TypeError, ValueError):
        return False


def _ago(s, now):
    try:
        h = (now - datetime.fromisoformat(s)).total_seconds() / 3600
    except (TypeError, ValueError):
        return ""
    return "just now" if h < 1 else f"{int(h)} h ago" if h < 24 else f"{int(h // 24)} d ago"


def _kind(i):
    return {"Public safety": "Shootings and security", "Social risk": "Social risk", "Provider safety": "Provider safety"}.get(i.get("kind"), i.get("kind") or "Alert")


def _badge(i):
    bits = []
    if i.get("advisory"):
        bits.append(i["advisory"].upper())
    elif i.get("risk") == "High":
        bits.append("HIGH RISK")
    if i.get("status") in ("Ongoing", "Official action", "Allegation", "Confirmed", "Incident reported"):
        bits.append(i["status"])
    if i.get("topic") and i.get("kind") == "Recall":
        bits.append(i["topic"])
    return " · ".join(bits)


# ---------- rendering ----------

def subject(state, area_label, sections, now):
    n = sum(len([r for r in rows if r[1]]) for _, rows, _ in sections)
    where = f"{area_label}, {CODE.get(state, state)}" if area_label else state
    day = now.astimezone(timezone(timedelta(hours=-5))).strftime("%a %b %-d")
    high = any("HIGH RISK" in r[2] or "DO NOT DRIVE" in r[2] or "Ongoing" in r[2] for _, rows, _ in sections for r in rows)
    return f"{'⚠ ' if high else ''}Sanivius · {where} · {day}: " + (f"{n} update{'s' if n != 1 else ''}" if n else "no new alerts")


def render_html(state, area_label, sections, topics, now):
    e = html.escape
    day = now.astimezone(timezone(timedelta(hours=-5))).strftime("%A, %B %-d, %Y")
    where = f"{area_label}, {state}" if area_label else state
    out = [f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sanivius briefing</title></head><body style="margin:0;background:#F7F6F2;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1d2129">
<div style="max-width:600px;margin:0 auto;padding:20px 16px">
<div style="font:700 24px Georgia,serif;color:#1d2129"><span style="display:inline-block;width:12px;height:12px;background:#C2410C;border-radius:2px;margin-right:8px"></span>Sanivius</div>
<div style="color:#5b6270;font-size:14px;margin:2px 0 16px">Daily health threat briefing for <b>{e(where)}</b> · {e(day)}</div>"""]
    for heading, rows, foot in sections:
        out.append(f'<div style="background:#fff;border:1px solid #E6E3DA;border-radius:10px;padding:14px 16px;margin:0 0 12px">'
                   f'<div style="font:700 17px Georgia,serif;margin:0 0 8px">{e(heading)}</div>')
        for title, url, meta, note in rows:
            t = f'<a href="{e(url)}" style="color:#1d2129;text-decoration:none;font-weight:600">{e(title)}</a>' if url else f'<span style="color:#5b6270">{e(title)}</span>'
            hot = any(x in meta for x in ("HIGH RISK", "DO NOT DRIVE", "PARK OUTSIDE", "Ongoing"))
            out.append(f'<div style="padding:8px 0;border-top:1px solid #F0EDE5;font-size:15px;line-height:1.4">{t}'
                       + (f'<div style="font-size:13px;color:{"#B4421A" if hot else "#6b7280"};margin-top:2px">{e(meta)}</div>' if meta else "")
                       + (f'<div style="font-size:13px;color:#3b424d;margin-top:2px">{e(note)}</div>' if note else "") + "</div>")
        if foot:
            out.append(f'<div style="font-size:13px;color:#6b7280;margin-top:6px">{e(foot)}</div>')
        out.append("</div>")
    page = SITE + ("states/" + re.sub(r"[^a-z0-9]+", "-", state.lower()).strip("-") + "/" if state in CODE else "")
    emergency = "call your local emergency number" if state in COUNTRY_SET else "call 911"
    out.append(f"""<div style="text-align:center;margin:18px 0"><a href="{page}" style="display:inline-block;background:#C2410C;color:#fff;text-decoration:none;font-weight:600;padding:11px 20px;border-radius:22px">See {e(state)} on Sanivius</a></div>
<div style="background:#fff;border:1px solid #E6E3DA;border-radius:10px;padding:12px 16px;margin:0 0 14px;font-size:14px;line-height:1.5;color:#3b424d">
<b style="color:#1d2129">Caring for family with someone else?</b> Forward this email to your brother, sister or anyone who helps.
Got this from family? <a href="{SITE}#alert-signup" style="color:#C2410C;font-weight:600">Get your own daily email</a>.</div>
<div style="font-size:12px;color:#6b7280;line-height:1.5;border-top:1px solid #E6E3DA;padding-top:12px">
You get this because you signed up at sanivius.com for: {e(", ".join(TOPICS[t] for t in topics))}.
Sanivius collects public reports and official data; it is not medical advice. In an emergency {emergency}.<br>
<a href="{SITE}#alert-signup" style="color:#6b7280">Change your state or country, area or topics</a> · <a href="{{{{ params.UNSUB }}}}" style="color:#6b7280">Unsubscribe</a> · This address does not receive replies.
</div></div></body></html>""")
    return "".join(out)


def render_text(state, area_label, sections, now):
    lines = [f"Sanivius daily briefing for {area_label + ', ' if area_label else ''}{state}", ""]
    for heading, rows, foot in sections:
        lines += [heading.upper()]
        for title, url, meta, note in rows:
            lines.append("- " + title + (f" ({meta})" if meta else ""))
            if note:
                lines.append("  " + note)
            if url:
                lines.append("  " + url)
        if foot:
            lines.append(foot)
        lines.append("")
    lines += ["Caring for family with someone else? Forward this email to anyone who helps.", "Got this from family? Get your own: " + SITE + "#alert-signup", ""]
    lines += ["Not medical advice. In an emergency " + ("call your local emergency number." if state in COUNTRY_SET else "call 911."), "Unsubscribe: {{ params.UNSUB }}"]
    return "\n".join(lines)


# ---------- Brevo ----------

def api_key():
    raw = os.environ.get("BREVO_API_KEY", "")
    m = re.search(r"xkeysib-[A-Za-z0-9-]+", raw)
    return m.group(0) if m else raw.strip()


def brevo(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"api-key": api_key(), "accept": "application/json", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read()
            return r.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read())
        except ValueError:
            return exc.code, {}


def contacts():
    out, offset = [], 0
    while True:
        st, d = brevo("GET", f"/contacts/lists/{LIST_ID}/contacts?limit=500&offset={offset}")
        if st != 200:
            raise RuntimeError(f"Brevo contacts: HTTP {st} {d}")
        batch = d.get("contacts", [])
        out += [c for c in batch if not c.get("emailBlacklisted")]
        if len(batch) < 500:
            return out
        offset += 500


def unsub_url(email):
    return SITE + "unsubscribe.html?e=" + urllib.parse.quote(email)


def send(group_key, recipients, subj, html_body, text_body):
    versions = [{"to": [{"email": r}], "params": {"UNSUB": unsub_url(r)}, "headers": {"List-Unsubscribe": f"<{unsub_url(r)}>"}} for r in recipients]
    for k in range(0, len(versions), 900):
        st, d = brevo("POST", "/smtp/email", {"sender": SENDER, "subject": subj, "htmlContent": html_body, "textContent": text_body,
                                              "messageVersions": versions[k:k + 900], "tags": ["daily-briefing"]})
        print(f"  sent {group_key}: {len(versions[k:k + 900])} recipient(s), HTTP {st}" + ("" if st < 300 else f" {d}"))
        if st >= 300:
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--news", default=SITE + "news.json")
    ap.add_argument("--local", default=SITE + "local/{code}.json", help="path or URL with {code}")
    ap.add_argument("--outlook", default=SITE + "outlook.json")
    ap.add_argument("--state")
    ap.add_argument("--area", default="")
    ap.add_argument("--topics", default="")
    ap.add_argument("--test-email")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sample", action="store_true", help="render the public sample shown on daily-email.html (implies --dry-run)")
    ap.add_argument("--out", default="briefing-preview.html")
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    news = get_json(args.news)
    print(f"news.json from {news.get('generated_at')}: {len(news.get('items', []))} items")
    local_cache = {}
    try:
        outlook = get_json(args.outlook)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] outlook: {exc}")
        outlook = {}

    def local_for(state):
        code = CODE.get(state)
        if code not in local_cache:
            try:
                local_cache[code] = get_json(args.local.format(code=code))
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] local data for {state}: {exc}")
                local_cache[code] = {}
        return local_cache[code]

    def compose(state, area, topics):
        if state in COUNTRY_SET:
            secs = build_country(news, state, topics, now)
            return subject(state, "", secs, now), render_html(state, "", secs, topics, now), render_text(state, "", secs, now)
        local = local_for(state) if area and state in CODE else {}
        label, ck, ci = resolve_area(state, area, local)
        secs = build(news, state, label, ck, ci, topics, local, now)
        aw = aware_section(outlook, state) if "threats" in topics else None
        if aw:
            secs.insert(0, aw)
        return subject(state, label, secs, now), render_html(state, label, secs, topics, now), render_text(state, label, secs, now)

    if args.dry_run or args.sample or args.test_email:
        state = args.state or "Texas"
        subj, h, t = compose(state, args.area, parse_topics(args.topics or ",".join(TOPICS)))
        print("Subject:", subj)
        if args.sample:  # a public page: no one's address, links open outside the frame, kept out of search
            h = h.replace("{{ params.UNSUB }}", SITE + "unsubscribe.html").replace("<head>", '<head><meta name="robots" content="noindex"><base target="_top">', 1)
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(h.replace("{{ params.UNSUB }}", unsub_url(args.test_email or "you@example.com")))
        if args.test_email:
            ok = send("test", [args.test_email], "[Test] " + subj, h, t)
            sys.exit(0 if ok else 1)
        return

    people = contacts()
    print(f"{len(people)} subscriber(s) on list {LIST_ID}")
    groups = {}
    pro_wait = 0
    for c in people:
        a = c.get("attributes") or {}
        if is_pro(a.get("TOPICS")):
            pro_wait += 1
        if wants_no_briefing(a.get("TOPICS")):
            continue  # joined the Pro waitlist only; no daily email
        state = (a.get("STATE") or "").strip()
        if state not in CODE and state not in COUNTRY_SET:
            state = "United States"  # no state chosen (or the form did not pass it): national briefing
        area = (a.get("AREA") or "").strip()
        if area.lower() in ("none", "-", "n/a", "na", "statewide", "no") or state in COUNTRY_SET:
            area = ""
        key = (state, area, ",".join(parse_topics(a.get("TOPICS"))))
        groups.setdefault(key, []).append(c["email"])
    sent = 0
    for (state, area, topics), emails in sorted(groups.items()):
        if sent + len(emails) > DAILY_LIMIT:
            print(f"[warn] daily sending limit reached; {sum(len(v) for v in groups.values()) - sent} not sent")
            break
        subj, h, t = compose(state, area, topics.split(","))
        if send(f"{state}/{area or '-'}", emails, subj, h, t):
            sent += len(emails)
    print(f"BRIEFING sent={sent} groups={len(groups)}")
    print(f"PRO WAITLIST {pro_wait} contact(s)")


if __name__ == "__main__":
    main()

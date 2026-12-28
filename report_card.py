"""Health and safety threat report cards: one letter grade per state, from the data Sanivius already collects.

A grade says how many active health and safety threats a state has right now, A = calm, F = many. It is not a grade of the
state's overall health, its people or its health care. Five subjects, each scored 0 (many threats) to 4 (calm):

  resp       Flu, COVID-19 and RSV: CDC emergency-room level and wastewater level for each virus (+ if ER visits rise)
  outbreaks  Outbreaks reaching the state: confirmed (1) or corroborated (0.6), + 0.4 if rising; unconfirmed and quiet ones ignored
  alerts     Health and safety alerts placed in the state in the last 7 days (same list as Alerts > Top alerts and the state RSS feed)
  weather    Official severe-weather and hazard warnings in the last 3 days (high risk counts 3 times)
  outlook    The 2-week flu, COVID-19 and RSV outlook: rising viruses

Overall = weighted average of the subjects that have data; states without CDC flu/COVID-19/RSV data are not graded.
Report cards only: Sanivius does not rank states against each other.
"""
import html
import json
from datetime import datetime, timedelta, timezone

from signals import US_JURISDICTIONS

LEVEL = {"Very Low": 0, "Minimal": 0, "Low": 1, "Moderate": 2, "High": 3, "Very High": 4}
VIRUSES = (("Influenza", "Flu"), ("COVID-19", "COVID-19"), ("RSV", "RSV"))
WEIGHTS = {"resp": 0.30, "outbreaks": 0.25, "alerts": 0.15, "weather": 0.15, "outlook": 0.15}
NAMES = {"resp": "Flu, COVID-19 and RSV", "outbreaks": "Outbreaks", "alerts": "Health and safety alerts (7 days)",
         "weather": "Severe weather", "outlook": "Next 2 weeks"}
WORD = {"A": "Calm", "B": "Low", "C": "Moderate", "D": "High", "F": "Very high"}
LEVEL_WORD = {0: "very low", 1: "low", 2: "moderate", 3: "high", 4: "very high"}


def letter(score):
    if score is None:
        return ""
    return "A" if score >= 3.5 else "B" if score >= 2.75 else "C" if score >= 2 else "D" if score >= 1.25 else "F"


def _clip(x):
    return round(max(0.0, min(4.0, x)), 2)


def _when(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def _resp(st, news):
    ww = ((news.get("wastewater") or {}).get("states") or {}).get(st) or {}
    er = (((news.get("clinical") or {}).get("states") or {}).get(st) or {}).get("er") or {}
    burdens, parts = [], []
    for key, name in VIRUSES:
        lv = [LEVEL[x["level"]] for x in (er.get(key), ww.get(key)) if x and x.get("level") in LEVEL]
        if not lv:
            continue
        b = sum(lv) / len(lv)
        rising = (er.get(key) or {}).get("trend") == "rising"
        burdens.append(b + (0.4 if rising else 0))
        parts.append(f"{name} {LEVEL_WORD[round(b)]}" + (" and rising" if rising else ""))
    if not burdens:
        return None, "No CDC data for this state"
    ho = (((news.get("clinical") or {}).get("states") or {}).get(st) or {}).get("hosp") or {}
    adm = [f"{name.lower() if name == 'Flu' else name} {ho[key]['admissions']:,}" for key, name in VIRUSES
           if isinstance((ho.get(key) or {}).get("admissions"), int)]
    detail = ", ".join(parts) + (". Hospitalized last week: " + ", ".join(adm) if adm else "")
    return _clip(4 - 1.1 * sum(burdens) / len(burdens)), detail


def _outbreaks(st, news):
    w, names = 0.0, []
    for e in news.get("events") or []:
        if e.get("level") not in ("Confirmed", "Corroborated") or e.get("trend") == "Quiet":
            continue
        if e.get("country") not in ("", "United States", None):
            continue
        if st != e.get("state") and st not in (e.get("states") or []):
            continue
        w += (1 if e["level"] == "Confirmed" else 0.6) + (0.4 if e.get("trend") == "Rising" else 0)
        if e.get("disease") and e["disease"] not in names:
            names.append(e["disease"])
    detail = ("None confirmed" if not names else ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else ""))
    return _clip(4 - 1.2 * w), detail


def _alerts(st, pool, top_list, now):
    since = now - timedelta(days=7)
    mine = [i for i in pool if top_list(i) and i.get("kind") != "Natural hazard" and st in (i.get("states") or [])
            and (_when(i.get("published")) or now) >= since]
    hi = sum(1 for i in mine if i.get("risk") == "High")
    n = len(mine)
    detail = "None in the last 7 days" if not n else f"{n} in the last 7 days" + (f", {hi} high-risk" if hi else "")
    return _clip(4 - (0.5 * n + 0.75 * hi)), detail


def _weather(st, news, now):
    since = now - timedelta(days=3)
    hz = [i for i in news.get("items") or [] if i.get("kind") == "Natural hazard" and i.get("official")
          and i.get("status") != "Unconfirmed" and st in (i.get("states") or []) and (_when(i.get("published")) or now) >= since]
    hi = sum(1 for i in hz if i.get("risk") == "High")
    detail = "No warnings in the last 3 days" if not hz else f"{len(hz)} warning{'s' if len(hz) != 1 else ''}" + (f", {hi} high-risk" if hi else "")
    return _clip(4 - (1.2 * hi + 0.4 * (len(hz) - hi))), detail


def _outlook(st, ol):
    resp = ((ol.get("states") or {}).get(st) or {}).get("resp") or []
    if not resp:
        return None, "No forecast"
    w = {"rise": 1, "may_rise": 0.5, "peak": 0.7}
    up = [r["virus"] for r in resp if r.get("outlook") in w]
    detail = "Steady or easing" if not up else ", ".join(up) + (" may rise" if all(r.get("outlook") == "may_rise" for r in resp if r["virus"] in up) else " rising")
    return _clip(4 - 1.1 * sum(w.get(r.get("outlook"), 0) for r in resp)), detail


def build(news, ol, now=None):
    import rss_feeds
    now = now or datetime.now(timezone.utc)
    pool = rss_feeds.pool(news, now)
    states = {}
    for st in US_JURISDICTIONS:
        subj = {}
        for key, (score, detail) in (("resp", _resp(st, news)), ("outbreaks", _outbreaks(st, news)),
                                     ("alerts", _alerts(st, pool, rss_feeds.in_top_list, now)),
                                     ("weather", _weather(st, news, now)), ("outlook", _outlook(st, ol or {}))):
            subj[key] = {"score": score, "grade": letter(score), "detail": detail}
        have = [(WEIGHTS[k], v["score"]) for k, v in subj.items() if v["score"] is not None]
        # No CDC flu/COVID-19/RSV data means too little to grade fairly (a blank would look "calm")
        score = round(sum(w * s for w, s in have) / sum(w for w, _ in have), 2) if have and subj["resp"]["score"] is not None else None
        states[st] = {"score": score, "grade": letter(score), "subjects": subj}
    return {"updated": now.isoformat(), "states": states}


# ---------- pages ----------

def slug(name):
    import re
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def card_html(st, g, root=""):
    """The report card for one state, crawlable on its state page; same markup as gradeHtml() in the app."""
    e = html.escape
    v = (g.get("states") or {}).get(st)
    rk = f"{root}methodology.html#grades"
    if not v:
        return ""
    if not v.get("grade"):
        return (f'<p class="meta rcnote">{e(st)} isn’t graded: CDC doesn’t publish flu, COVID-19 and RSV data there yet. '
                f'<a href="{rk}">See all states</a></p>')
    rows = "".join(f'<li><b class="rcg rc{s["grade"] or "na"}" aria-hidden="true">{s["grade"] or "–"}</b><span><b>{e(NAMES[k])}'
                   f'<span class="sr">: {"grade " + s["grade"] if s["grade"] else "no data"}</span></b><span class="meta">{e(s["detail"])}</span></span></li>'
                   for k, s in v["subjects"].items())
    return (f'<div class="rcard"><div class="rctop"><b class="rcg rcbig rc{v["grade"]}" aria-hidden="true">{v["grade"]}</b><span>'
            f'<b>{e(st)} health and safety threat grade: {v["grade"]} ({WORD[v["grade"]].lower()})</b><span class="meta">Right now, from CDC, FDA and NWS data · <a href="{rk}">How grades work</a></span></span></div>'
            f'<details class="rcmore"><summary>Why {v["grade"]}?</summary><ul class="rclist">{rows}</ul><p class="meta" style="margin:8px 0 0">'
            f'A means calm, F means many active threats. It is not a grade of the state’s overall health or health care.</p></details></div>')

"""Small summary for the embeddable Sanivius widget (site/widget.json).

For every state: health alerts in the last 24 hours (the same rules as the site's Alerts > Top alerts, and the same
duplicate-story check), how many are high risk, and the 2-week flu / COVID-19 / RSV outlook. Written by fetch_news.py
right after news.json and outlook.json, so the widget loads a few KB instead of the whole news file.
"""
import json
import re
from datetime import datetime, timedelta, timezone

FOODDRUG = {"Food", "Drugs and medical devices", "Cosmetics and personal care"}
DSTOP = set(("about after again against also among amid another around because been before being between both cases "
             "could does down during each every from have health here into just more most much near news only other "
             "over people public report reports said says says since some such than that their them then there these "
             "they this those through under until very warn warns were what when where which while will with would "
             "year years your new state states county city officials official update updates").split())


def _published(i):
    try:
        d = datetime.fromisoformat(i["published"].replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (KeyError, ValueError, AttributeError):
        return None


_US52 = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 'District of Columbia', 'Florida',
         'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine', 'Maryland', 'Massachusetts',
         'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada', 'New Hampshire', 'New Jersey', 'New Mexico',
         'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon', 'Pennsylvania', 'Puerto Rico', 'Rhode Island',
         'South Carolina', 'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']
US_HINT = re.compile(r"\b(?:US|USA|United States|Americans?|Nationwide|nationwide|FDA|CDC|USDA|FSIS|CPSC|NHTSA|FTC|FBI|EPA|Medicare|Medicaid|SNAP|Social Security|"
                     + "|".join(_US52) + r")\b|\bU\.S\.")


US_AGENCY = re.compile(r"\b(FDA|CDC|MMWR|USDA|FSIS|CPSC|NHTSA|FTC|EPA|NIH|HHS|CMS|FEMA|NWS|National Weather Service|U\.S\.|US)\b")


def us_ok(i):
    """Mirror of usOK() on the site: Sanivius covers the US only."""
    c, cs = i.get("country") or "", i.get("countries") or []
    if c and c != "United States" and "United States" not in cs:
        return False
    if (i.get("states") or []) or c == "United States":
        return True
    if i.get("official") and US_AGENCY.search(i.get("source") or ""):  # FDA, CDC, NWS…; WHO and other world bodies are not enough
        return True
    return bool(US_HINT.search(i.get("title") or ""))


def top_alert(i, now, hours=24):
    """Mirror of filtered() for Alerts > Top alerts (no kind chosen), last 24 hours (or the hours given)."""
    if i.get("category") != "Alerts" or not us_ok(i):
        return False
    p = _published(i)
    if not p or p < now - timedelta(hours=hours):
        return False
    k, risk, states = i.get("kind"), i.get("risk"), i.get("states") or []
    if k == "Social risk" and not i.get("health_link"):
        return False
    if k in ("Social risk", "Public safety", "Major event") and not states:
        return False
    if k == "Natural hazard" and (risk != "High" or i.get("social")):
        return False
    if k == "Provider safety" and (i.get("status") != "Official action" or i.get("facility")):
        return False
    if k in ("Major event", "Public safety") and risk != "High":
        return False
    if k == "Recall" and i.get("topic") not in FOODDRUG and risk != "High":
        return False
    if k == "Care access" and (risk != "High" or i.get("status") == "Resolved"):
        return False
    return True


def _words(t):
    return {w for w in re.sub(r"[^a-z0-9\s-]", " ", (t or "").lower()).split() if len(w) >= 4 and w not in DSTOP}


def same_story(a, b):
    if a.get("official") or b.get("official"):
        return False
    sa, sb = a.get("states") or [], b.get("states") or []
    if sa and sb and not set(sa) & set(sb):
        return False
    return len(a["_w"] & b["_w"]) >= 3


def one_each(items):
    kept = []
    for i in items:
        i["_w"] = _words(i.get("title"))
        if any(same_story(i, o) for o in kept):
            continue
        kept.append(i)
    return kept


def build(news, outlook, now=None):
    now = now or datetime.now(timezone.utc)
    items = [dict(i) for i in news.get("items", []) if top_alert(i, now)]
    # Keep the file's order: the site runs its duplicate check in the same order, so both keep the same story.
    alerts = one_each(items)
    states = sorted({s for i in alerts for s in (i.get("states") or [])} | set((outlook or {}).get("states", {}).keys()))

    def resp(o):
        return [{"virus": v.get("virus"), "outlook": v.get("outlook")} for v in (o or {}).get("resp", [])[:3]]

    out = {"updated": news.get("generated_at") or now.isoformat(), "window_hours": 24,
           "us": {"alerts": len(alerts), "high": sum(1 for i in alerts if i.get("risk") == "High"),
                  "resp": resp((outlook or {}).get("national"))},
           "states": {}}
    for st in states:
        mine = [i for i in alerts if st in (i.get("states") or [])]
        out["states"][st] = {"alerts": len(mine), "high": sum(1 for i in mine if i.get("risk") == "High"),
                             "resp": resp((outlook or {}).get("states", {}).get(st)),
                             "top": [{"title": i.get("title"), "risk": i.get("risk")} for i in mine[:3]]}
    return out


if __name__ == "__main__":
    import sys
    news = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "site/news.json"))
    ol = json.load(open(sys.argv[2] if len(sys.argv) > 2 else "site/outlook.json"))
    print(json.dumps(build(news, ol), indent=1)[:1500])

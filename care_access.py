"""Threats to people's access to care and to the healthcare system.

Two sources:
  * FDA drug shortages (openFDA, official): new shortages and resolved shortages.
  * News: hospital cyberattacks and IT outages, ambulance diversions, closures of hospitals, ERs, maternity
    units and pharmacies, strikes by healthcare workers, and coverage changes (Medicaid, Medicare, insurers,
    network disputes). US only: an item must name a US place or a US program.
"""
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SHORTAGE_API = "https://api.fda.gov/drug/shortages.json"
SHORTAGE_PAGE = "https://dps.fda.gov/drugshortages"

ACCESS_TOPICS = [
    ("Drug shortages", re.compile(r"\b(drug|medication|medicine|antibiotic|insulin|chemo\w*|adhd|iv (?:fluid|bag)s?|saline|vaccine|formula|"
                                  r"oxygen|blood)\s+(?:shortages?|supply (?:crunch|problems?|issues?))|\bshortages? of (?:\w+ ){0,3}"
                                  r"(?:drugs?|medications?|medicines?|antibiotics|insulin|iv fluids?|saline|blood|vaccines?)\b", re.I)),
    ("Cyberattacks and outages", re.compile(r"\b(ransomware|cyber ?attack|cyber ?incident|hack(?:ed|ers)?|it outage|network outage|"
                                            r"systems? (?:outage|down|offline)|computer (?:outage|systems? down)|downtime procedures|"
                                            r"epic (?:outage|down)|outage)\b", re.I)),
    ("Diversions and closures", re.compile(r"\b(divert\w*|diversion|(?:hospital|emergency room|emergency department|er|icu|trauma center|"
                                           r"maternity (?:ward|unit)|labor and delivery|birthing (?:center|unit)|obstetrics|pharmac(?:y|ies)|"
                                           r"clinics?|urgent care|nursing home|rural hospital|unit)s? (?:to )?(?:clos\w*|shut\w*)|"
                                           r"(?:clos\w*|shut\w*) (?:\w+ ){0,3}(?:hospital|emergency room|er|emergency department|"
                                           r"maternity|labor and delivery|birthing|obstetric|pharmac\w+|clinics?|icu|trauma)|"
                                           r"stops? (?:delivering babies|admitting|accepting patients)|ends? (?:labor and delivery|obstetric|inpatient))\b", re.I)),
    ("Strikes", re.compile(r"\b(nurses?|doctors?|physicians?|residents|health ?care workers?|hospital workers?|pharmacists?|"
                           r"caregivers|technicians|staff)\b.{0,60}\b(strik\w+|walk ?out|picket\w*|work stoppage)\b|"
                           r"\b(strik\w+|walk ?out)\b.{0,40}\b(hospital|health system|clinic|kaiser|medical center)\b", re.I)),
    ("Coverage changes", re.compile(r"\b(medicaid (?:cuts?|cutbacks|work requirements?|unwinding|disenroll\w*|coverage loss)|(?:lose|losing|lost) (?:their )?"
                                    r"(?:health |medicaid |medicare |insurance )?(?:coverage|insurance|benefits)|uninsured|"
                                    r"(?:aca|obamacare|marketplace) premiums?|premiums? (?:spike|jump|soar|double)|subsid(?:y|ies) expir\w*|"
                                    r"medicare advantage (?:plans? )?(?:exit\w*|leav\w*|cuts?|drop\w*)|insurer (?:exits?|leaves|pulls out)|"
                                    r"(?:out of|leaves?|leaving|drop\w*) (?:the )?network|contract dispute|network dispute|"
                                    r"no longer (?:accept|take)s? (?:medicaid|medicare|insurance)|prior authorization)\b", re.I)),
]
NOT_ACCESS_RE = re.compile(r"\b(opinion|op-ed|editorial|column|podcast|webinar|study|report finds|survey finds|market (?:size|report|share)|"
                           r"stocks?|shares|earnings|investors?|forecast|how to|tips|explained|what to know about investing|"
                           r"settle\w*|lawsuit|class action|anniversary|years? (?:ago|after)|cyber ?security (?:month|training|awareness|firm|startup)|"
                           r"power outage|internet outage|cloud outage|microsoft outage|aws outage|game|gaming|sports?|film|movie|"
                           r"canad\w+|ontario|quebec|alberta|british columbia|nhs|uk|britain|england|scotland|wales|ireland|australia\w*|"
                           r"regrets?|demands?|calls? (?:for|to)|push(?:es)? to|urg\w+|criticiz\w+|blast\w*|slams?|rips|vows?|we'?re all|"
                           r"new zealand|sri lanka\w*|provinces?|india\w*|pakistan\w*|nigeria\w*|kenya\w*|philippines|south africa\w*|europe\w*)\b", re.I)
HIGH_RE = re.compile(r"\b(divert\w*|diversion|ransomware|systems? (?:down|offline)|cancel\w* (?:surgeries|procedures|appointments)|"
                     r"(?:emergency room|er|emergency department|hospital|trauma center|maternity|labor and delivery|icu)s? (?:to )?(?:clos\w*|shut\w*)|"
                     r"clos\w* (?:its |the )?(?:hospital|emergency room|er|emergency department|maternity|labor and delivery)|"
                     r"strike (?:begins|began|starts|started|underway)|on strike|walk(?:ed)? out|"
                     r"lose (?:their )?(?:health |medicaid )?coverage|thousands (?:could |will )?lose)\b", re.I)
ONGOING_RE = re.compile(r"\b(on strike|strike (?:enters|continues|underway)|still (?:down|offline)|remains? (?:down|offline|closed)|"
                        r"diverting|on diversion|downtime procedures|ongoing)\b", re.I)
PLANNED_RE = re.compile(r"\b(will|to|plans? to|set to|announc\w+|notice|vote to|could|may|threaten\w*|proposed?)\b", re.I)

IMPACT = {
    "Drug shortages": "Patients may need a different medicine or dose; ask your pharmacist or doctor before you run out.",
    "Cyberattacks and outages": "Appointments, surgeries, prescriptions and test results can be delayed; ambulances may be sent elsewhere.",
    "Diversions and closures": "People may need to travel farther for emergency, maternity or pharmacy care; know your nearest open ER.",
    "Strikes": "Appointments and non-urgent procedures may be postponed; emergency care usually continues.",
    "Coverage changes": "People may lose or change coverage or doctors; check your plan, network and enrollment deadlines.",
}


def access_news(text):
    """(topic, status, risk) for a headline about a threat to access to care, or ('', '', '')."""
    if NOT_ACCESS_RE.search(text):
        return "", "", ""
    for name, rx in ACCESS_TOPICS:
        if not rx.search(text):
            continue
        if name == "Cyberattacks and outages" and not re.search(r"\b(hospital|health|medical|clinic|pharmac\w*|patients?|ambulance|911|"
                                                                r"change healthcare|epic|kaiser|ascension|hca)\b", text, re.I):
            continue  # outages outside healthcare stay in social risks
        if name == "Diversions and closures" and re.search(r"\b(holiday|thanksgiving|christmas|new year|weather|snow|hours)\b", text, re.I) \
                and not re.search(r"\b(divert|permanent\w*|for good)\b", text, re.I):
            continue  # "pharmacies closed on Thanksgiving" is not a closure
        status = "Ongoing" if ONGOING_RE.search(text) else ("Planned" if name in ("Diversions and closures", "Strikes", "Coverage changes")
                                                             and PLANNED_RE.search(text) else "Reported")
        return name, status, ("High" if HIGH_RE.search(text) else "Low")
    return "", "", ""


# ---------- FDA drug shortages ----------

def _date(s):
    try:
        return datetime.strptime(s, "%m/%d/%Y").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _drug(name):
    """'Methylphenidate Hydrochloride Tablet, Extended Release' -> 'Methylphenidate Hydrochloride'."""
    n = re.split(r",|\s+(?:injection|tablets?|capsules?|oral|solution|suspension|powder|for injection|cream|ointment|"
                 r"inhal\w+|ophthalmic|kit|patch|spray|vial|syrup|extended|delayed)\b", name or "", flags=re.I)[0]
    return n.strip().title()


def summarize_shortages(rows, now, new_days=45, resolved_days=21):
    """Group openFDA package rows by drug. Returns (items, summary)."""
    drugs = {}
    for r in rows:
        name = _drug(r.get("generic_name") or "")
        if not name:
            continue
        d = drugs.setdefault(name, {"status": set(), "first": None, "updated": None, "avail": set(), "cats": set(),
                                    "forms": set(), "companies": set(), "reason": set()})
        d["status"].add(r.get("status") or "")
        for k, v in (("first", _date(r.get("initial_posting_date"))), ("updated", _date(r.get("update_date")))):
            if v and (d[k] is None or (v < d[k] if k == "first" else v > d[k])):
                d[k] = v
        d["avail"].add(r.get("availability") or "")
        d["cats"].update(r.get("therapeutic_category") or [])
        if r.get("dosage_form"):
            d["forms"].add(r["dosage_form"])
        if r.get("company_name"):
            d["companies"].add(r["company_name"])
        if r.get("shortage_reason"):
            d["reason"].add(r["shortage_reason"])
    items, current = [], []
    for name, d in drugs.items():
        is_current = "Current" in d["status"]
        if is_current:
            current.append(name)
        forms = ", ".join(sorted(d["forms"]))[:60]
        cats = ", ".join(sorted(d["cats"]))[:80]
        unavailable = "Unavailable" in d["avail"]
        if is_current and d["first"] and d["first"] >= now - timedelta(days=new_days):
            items.append({
                "title": f"FDA lists a new shortage of {name}" + (f" ({forms.lower()})" if forms else ""),
                "summary": " ".join(x for x in (f"Used for: {cats}." if cats else "", "Some products are unavailable." if unavailable else "Supply is limited.",
                                                f"Reason given: {'; '.join(sorted(d['reason']))[:150]}." if d["reason"] else "") if x),
                "published": d["first"].isoformat(), "topic": "Drug shortages", "status": "Official", "risk": "High" if unavailable else "Low",
            })
        elif not is_current and "Resolved" in d["status"] and d["updated"] and d["updated"] >= now - timedelta(days=resolved_days):
            items.append({
                "title": f"FDA: the shortage of {name} is resolved", "summary": f"Used for: {cats}." if cats else "",
                "published": d["updated"].isoformat(), "topic": "Drug shortages", "status": "Resolved", "risk": "Low",
            })
    for it in items:
        it.update({"url": SHORTAGE_PAGE, "source": "FDA drug shortages", "official": True, "states": [],
                   "country": "United States", "countries": ["United States"], "impact": IMPACT["Drug shortages"],
                   "action": "Ask your pharmacist whether your medicine is affected and what alternatives exist. Do not stop a medicine on your own."})
    summary = {"current": len(current), "new": sum(1 for i in items if i["status"] == "Official"),
               "resolved": sum(1 for i in items if i["status"] == "Resolved"),
               # every drug in shortage now, for the site's "my medicines" check
               "drugs": sorted([{"name": n, "avail": "Unavailable" if "Unavailable" in drugs[n]["avail"] else "Limited",
                                 "since": drugs[n]["first"].strftime("%Y-%m-%d") if drugs[n]["first"] else "",
                                 "for": ", ".join(sorted(drugs[n]["cats"]))[:60]} for n in current], key=lambda x: x["name"])}
    return items, summary


def fetch_shortages(now, get=None):
    """(items, summary) from openFDA. `get(url)` returns parsed JSON; tests pass a fake."""
    def _get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)"})
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read())
    get = get or _get
    rows = []
    for status in ("Current", "Resolved"):
        skip = 0
        while skip < 3000:
            q = urllib.parse.urlencode({"search": f'status:"{status}"', "limit": 1000, "skip": skip})
            try:
                d = get(f"{SHORTAGE_API}?{q}")
            except Exception:  # noqa: BLE001  (openFDA answers 404 when skip passes the end)
                break
            batch = d.get("results", [])
            rows += batch
            if len(batch) < 1000:
                break
            skip += 1000
    try:  # discontinuations are an early sign of future shortages; kept only for the history file
        q = urllib.parse.urlencode({"search": 'status:"To Be Discontinued"', "limit": 1000})
        disc = get(f"{SHORTAGE_API}?{q}").get("results", [])
    except Exception:  # noqa: BLE001
        disc = []
    fetch_shortages.last_rows = rows + disc
    return summarize_shortages(rows, now)


def history_line(rows, now):
    """One compact daily snapshot of the FDA shortage list. Kept every day, these snapshots become
    Sanivius's own record of which warning signs came before real shortages."""
    day = now.strftime("%Y-%m-%d")
    cur, disc, res = {}, set(), set()
    for r in rows:
        name, st = _drug(r.get("generic_name") or "").lower(), r.get("status") or ""
        if not name:
            continue
        if st == "Current":
            a = (r.get("availability") or "unknown").lower()
            key = "unavailable" if a == "unavailable" else "limited" if "limited" in a else "available" if a == "available" else "unknown"
            cur.setdefault(name, {"unavailable": 0, "limited": 0, "available": 0, "unknown": 0})[key] += 1
        elif st == "To Be Discontinued":
            disc.add(name)
        elif st == "Resolved":
            res.add(name)
    return {"date": day, "current": cur, "discontinued": sorted(disc), "resolved": sorted(res)}


def append_history(path, rows, now):
    """Add today's snapshot to the history file once per day. Returns True when a line was added."""
    import os
    day = now.strftime("%Y-%m-%d")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if any(line.startswith('{"date": "' + day + '"') for line in f):
                return False
    if not rows:
        return False
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(history_line(rows, now), ensure_ascii=False) + "\n")
    return True

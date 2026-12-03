"""Provider and facility safety: medical board discipline and license actions, malpractice cases, hospital and nursing home
violations and penalties, patient data breaches, and unsafe or unlicensed practice.

Every item has a status:
- "Official action": a regulator, licensing board, court or government agency acted (fine, citation, suspension,
  revocation, verdict, conviction, settlement, closure order).
- "Allegation": a lawsuit, complaint, accusation or open investigation. Not a finding of wrongdoing.

Official data: CMS nursing home penalties (fines and payment denials) and "immediate jeopardy" health citations
(scope and severity J, K or L: residents at risk of serious harm), from data.cms.gov, updated monthly.
"""
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from signals import POSTAL

CMS = "https://data.cms.gov/provider-data/api/1/datastore/query/{}/0"
PENALTIES, DEFICIENCIES = "g6vv-u9sr", "r5ix-sfxw"
CARE_COMPARE = "https://www.medicare.gov/care-compare/details/nursing-home/{}"
IJ = ("J", "K", "L")
BIG_FINE = 50_000

PROVIDER_TOPICS = [
    ("Patient data breaches", re.compile(r"\b(data breach|breach(?:ed)? .{0,40}patient|patient (?:data|records|information).{0,40}(?:exposed|stolen|leak|breach)|"
                                         r"ransomware|hack(?:ed|ers?)|cyberattack)\b", re.I)),
    ("Discipline and licenses", re.compile(r"\b(medical board|board of (?:medicine|nursing|pharmacy|dentistry|medical)|licen[cs]e (?:suspended|revoked|surrendered|"
                                           r"restricted|suspension|revocation)|(?:suspends?|revokes?|revoked|suspended) .{0,40}licen[cs]e|disciplin\w+|"
                                           r"probation|reprimand\w*|lost (?:his|her|their) licen[cs]e)\b", re.I)),
    ("Malpractice", re.compile(r"\b(malpractice|wrongful death|medical negligence|negligen\w+|botched|surgical error|misdiagnos\w+|birth injur\w+|"
                               r"verdict|jury award\w*|unnecessary (?:surger\w+|procedures?|treatments?))\b", re.I)),
    ("Facility violations", re.compile(r"\b(cited|citations?|violations?|deficienc\w+|immediate jeopardy|fined|penalt\w+|inspection|health code|"
                                       r"shut down|closed by|loses? (?:accreditation|certification|medicare)|accreditation|unsanitary|"
                                       r"infection control|abuse|neglect)\b", re.I)),
    ("Unsafe or unlicensed practice", re.compile(r"\b(unlicensed|practicing without a licen[cs]e|fake (?:doctor|nurse|dentist)|posing as a (?:doctor|nurse)|"
                                                 r"illegal (?:clinic|surgery|injections?)|unsafe (?:injections?|practices?)|med spa)\b", re.I)),
]
PROVIDER_WORDS = re.compile(r"\b(doctors?|physicians?|surgeons?|nurses?|dentists?|pharmac\w+|chiropractors?|anesthesiolog\w+|hospitals?|clinics?|"
                            r"nursing homes?|assisted living|care (?:home|facility|center)|medical (?:center|practice|group|spa)|med spa|"
                            r"surgery center|urgent care|health system|healthcare|health care|dialysis|hospice|home health|psychiatr\w+|"
                            r"behavioral health|rehab\w*|medical board|board of (?:medicine|nursing))\b", re.I)
OFFICIAL_RE = re.compile(r"\b(suspend\w*|revok\w+|revocation|surrender\w*|reprimand\w*|probation|fined|fines?|penalt\w+|cited|citations?|"
                         r"verdict|jury award\w*|awarded|convicted|sentenc\w+|jailed|pleaded guilty|settle\w*|ordered|shut down|closed by|"
                         r"loses? (?:accreditation|certification|licen[cs]e)|disciplined|immediate jeopardy|terminat\w+ from medicare)\b", re.I)
ALLEGATION_RE = re.compile(r"\b(sue[sd]?|suing|lawsuits?|alleg\w+|accus\w+|complaints?|investigat\w+|probe|claims?|charged|arrested|indicted)\b", re.I)
NOT_PROVIDER_RE = re.compile(r"\b(anniversary|(?:years|months) (?:since|after|ago)|opinion|op-ed|podcast|stocks?|shares|earnings|"
                             r"video games?|movie|tv show|season|episode|grey's anatomy|the pitt|tips|how to|rs\.?|lakh|crore|taka|tk\d*|"
                             r"india|indian|pakistan|bangladesh|nigeria|kenya|philippines|uk|nhs|ukraine|telangana|odisha|gujarat|surat|guwahati|"
                             r"chattogram|dhaka|mumbai|delhi|bollywood|hong kong|lawsuit investigation|class action investigation|"
                             r"data breach settlement|(?:injury|malpractice|negligence) (?:lawyers?|attorneys?)|law firm|shields? (?:physicians|doctors|hospitals)|tort reform|claim (?:now|today|form)|eligible for)\b|₹|settlement: \$", re.I)


def provider_news(text):
    """(topic, status) for a news headline about provider or facility safety, or ("", "")."""
    if NOT_PROVIDER_RE.search(text) or not PROVIDER_WORDS.search(text):
        return "", ""
    for name, rx in PROVIDER_TOPICS:
        if rx.search(text):
            status = "Official action" if OFFICIAL_RE.search(text) and not re.search(r"\b(sue[sd]?|suing|lawsuit|alleg\w+)\b", text, re.I) else \
                "Allegation" if ALLEGATION_RE.search(text) else "Official action" if OFFICIAL_RE.search(text) else "Allegation"
            if name == "Patient data breaches" and status == "Allegation" and not re.search(r"\b(sue[sd]?|suing|lawsuit|alleg\w+)\b", text, re.I):
                status = "Reported incident"  # the organization disclosed it; not an accusation
            return name, status
    return "", ""


def _cms(get, ds, conditions, limit=500, max_rows=3000):
    rows, offset = [], 0
    while offset < max_rows:
        q = {"limit": limit, "offset": offset}
        for i, (prop, op, val) in enumerate(conditions):
            q[f"conditions[{i}][property]"], q[f"conditions[{i}][operator]"], q[f"conditions[{i}][value]"] = prop, op, val
        body = get(CMS.format(ds) + "?" + urllib.parse.urlencode(q))
        res = json.loads(body).get("results", [])
        rows += res
        if len(res) < limit:
            break
        offset += limit
    return rows


def _http(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def _title(s):
    s = re.sub(r"[\s,;-]+$", "", s or "")  # some CMS names end in " -" or ","
    return " ".join(w if len(w) <= 3 and w.isupper() and w in ("LLC", "INC", "LP", "II", "III") else w.capitalize() for w in (s or "").split())


def summarize_cms(penalties, deficiencies, local_data, now, alert_days=120):
    """Facility records per state (for My area) and alert items (large fines, immediate jeopardy citations)."""
    cities = (local_data or {}).get("cities", {})
    fac = {}

    def rec(r):
        ccn = r.get("cms_certification_number_ccn", "")
        st = (r.get("state") or "").upper()
        if ccn not in fac:
            city = _title(r.get("citytown"))
            counties = (cities.get(st, {}).get(city) or [[]])[0]
            fac[ccn] = {"ccn": ccn, "name": _title(r.get("provider_name")), "city": city, "st": st, "state": POSTAL.get(st, ""),
                        "counties": counties, "fines": [], "ij": []}
        return fac[ccn]

    for r in penalties:
        f = rec(r)
        amt = int(float(r.get("fine_amount") or 0))
        f["fines"].append({"date": r.get("penalty_date", ""), "type": r.get("penalty_type", ""), "amount": amt,
                           "days": int(r.get("payment_denial_length_in_days") or 0)})
    for r in deficiencies:
        if r.get("scope_severity_code") not in IJ:
            continue
        f = rec(r)
        f["ij"].append({"date": r.get("survey_date", ""), "category": (r.get("deficiency_category") or "").replace(" Deficiencies", ""),
                        "text": (r.get("deficiency_description") or "")[:200], "complaint": r.get("complaint_deficiency") == "Y"})
    cutoff = (now - timedelta(days=alert_days)).date().isoformat()
    items = []
    for f in fac.values():
        url = CARE_COMPARE.format(f["ccn"])
        where = f"{f['name']}, {f['city']}, {f['st']}"
        loc = {"states": [f["state"]] if f["state"] else [], "counties": [f"{f['st']}|{c}" for c in f["counties"]],
               "cities": [f"{f['st']}|{f['city']}"] if f["counties"] else [], "country": "United States", "countries": ["United States"]}
        fines = [x for x in f["fines"] if x["date"] >= cutoff and x["amount"] >= BIG_FINE]
        if fines:
            total = sum(x["amount"] for x in fines)
            items.append({"title": f"Nursing home fined ${total:,}: {where}", "url": url, "source": "CMS (Medicare and Medicaid)",
                          "summary": "Federal fine for failing to meet health and safety requirements. Details, star ratings and inspection reports are on Medicare Care Compare.",
                          "published": max(x["date"] for x in fines) + "T12:00:00+00:00", "topic": "Facility violations",
                          "status": "Official action", "official": True, "facility": "Nursing home", **loc})
        ij = [x for x in f["ij"] if x["date"] >= cutoff]
        if ij:
            cats = sorted({x["category"] for x in ij if x["category"]})
            items.append({"title": f"Serious violation cited (residents at immediate risk): {where}", "url": url, "source": "CMS (Medicare and Medicaid)",
                          "summary": f"Inspectors found a violation that put residents at risk of serious harm or death ({'; '.join(cats[:2]).lower() or 'care'}). "
                                     + ("It has been corrected. " if all("orrected" in str(x) for x in ij) else "") + "Inspection reports are on Medicare Care Compare.",
                          "published": max(x["date"] for x in ij) + "T12:00:00+00:00", "topic": "Facility violations",
                          "status": "Official action", "official": True, "facility": "Nursing home", **loc})
    return fac, items


def fetch_cms(local_data, now=None, days=180):
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=days)).date().isoformat()
    penalties = _cms(_http, PENALTIES, [("penalty_date", ">=", since)])
    deficiencies = []
    for code in IJ:
        deficiencies += _cms(_http, DEFICIENCIES, [("scope_severity_code", "=", code), ("survey_date", ">=", since)])
    return summarize_cms(penalties, deficiencies, local_data, now)


US_HINT_RE = re.compile(r"\b(medicare|medicaid|cms|hhs|fda|attorney general|state (?:health )?department|department of (?:public )?health|"
                        r"county|u\.s\.|united states)\b", re.I)

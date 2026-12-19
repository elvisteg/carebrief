"""Product recalls beyond food and drugs: vehicles, car seats and tires (NHTSA) and consumer products such as
electronics, batteries, appliances, furniture and children's products (CPSC). Both are official US agency data."""
import json
import re
import urllib.parse
import urllib.request
from datetime import timedelta

UA = {"User-Agent": "Sanivius/1.0 (+https://sanivius.com)", "Accept": "application/json"}
NHTSA_URL = "https://datahub.transportation.gov/resource/6axg-epim.json"
CPSC_URL = "https://www.saferproducts.gov/RestWebServices/Recall"

PRODUCT_TOPICS = [
    ("Children's products", re.compile(r"\b(child(?:ren)?'?s?|kids?|baby|babies|infants?|toddlers?|cribs?|bassinets?|strollers?|high chairs?|toys?|"
                                       r"pacifiers?|teethers?|youth|nursery|play ?yards?|playsets?|swings?|slides?|car seats?|booster seats?)\b", re.I)),
    ("Electronics and batteries", re.compile(r"\b(batter(?:y|ies)|lithium|power banks?|chargers?|charging|e-?bikes?|e-?scooters?|scooters?|hoverboards?|"
                                             r"laptops?|phones?|tablets?|headphones?|earbuds?|speakers?|electrical|power strips?|extension cords?|"
                                             r"adapters?|usb|smart watch\w*|cameras?|electronics?|lamps?|lights?|space heaters?|heaters?|electric blankets?)\b", re.I)),
    ("Home and appliances", re.compile(r"\b(dressers?|furniture|chests?|cabinets?|tables?|chairs?|beds?|bed rails?|mattress\w*|ovens?|stoves?|ranges?|"
                                       r"dishwashers?|washers?|dryers?|refrigerators?|freezers?|microwaves?|air fryers?|blenders?|cookers?|kettles?|"
                                       r"coffee makers?|appliances?|dehumidifiers?|humidifiers?|fans?|grills?|candles?|gas|window coverings?|blinds?|"
                                       r"ladders?|tools?|saws?|generators?|pressure cookers?)\b", re.I)),
    ("Outdoor and sports", re.compile(r"\b(atvs?|all-terrain|utvs?|rovs?|off-road|off highway|bikes?|bicycles?|helmets?|boats?|snowmobiles?|golf carts?|mowers?|"
                                      r"trampolines?|exercise|fitness|treadmills?|weights?|kayaks?)\b", re.I)),
]
HIGH_RE = re.compile(r"\b(deaths?|died|killed|fatal\w*|carbon monoxide|fire|burn|explo\w+|electrocution|asphyxia\w*|suffocat\w+|strangulat\w+|"
                     r"entrapment|tip-?over|choking|ingest\w*|button batter\w+|lead)\b", re.I)


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def product_topic(text):
    for name, rx in PRODUCT_TOPICS:
        if rx.search(text):
            return name
    return "Other products"


def food_drug_topic(text):
    """Topic for FDA and CDC recall items."""
    if re.search(r"\b(tablets?|capsules?|injections?|injectables?|infusions?|intravenous|vials?|drug|medication|pharmac\w+|syringes?|devices?|"
                 r"catheters?|implant\w*|pumps?|monitors?|test kits?|ventilators?|insulin|eye drops|ophthalmic|ointment|cream|sanitizer|"
                 r"supplement\w*|vapes?|e-cig\w*|tobacco|inhalers?|nasal spray|oral (?:solution|suspension)|USP|prescription|sterile)\b", text, re.I):
        return "Drugs and medical devices"
    if re.search(r"\b(cosmetic\w*|shampoo|lotion|sunscreen|toothpaste|makeup)\b", text, re.I):
        return "Cosmetics and personal care"
    return "Food"


def _num(s):
    m = re.search(r"[\d,]+", str(s or ""))
    try:
        return int(m.group(0).replace(",", "")) if m else 0
    except ValueError:
        return 0


def summarize_nhtsa(rows, min_units=500):
    """NHTSA rows -> recall items. Small campaigns (a few dozen RVs) are skipped unless they are dangerous."""
    out = []
    for r in rows:
        units = _num(r.get("potentially_affected"))
        dnd, park = r.get("do_not_drive") == "Yes", r.get("fire_risk_when_parked") == "Yes"
        cons = r.get("consequence_summary") or ""
        high = dnd or park or bool(re.search(r"\b(death|fire|carbon monoxide|burn)\b", cons, re.I))
        if units < min_units and not (high and units >= 100) and not dnd:
            continue
        rtype = r.get("recall_type") or "Vehicle"
        what = {"Vehicle": "vehicles", "Tires": "tires", "Child Seat": "child car seats", "Equipment": "units of equipment"}.get(rtype, "units")
        maker = re.sub(r"\s+of (?:North )?America\b|\s+Motor (?:Engineering|North America|Manufacturing).*|\s*\(.*?\)", "", r.get("manufacturer") or "")
        maker = re.sub(r",?\s+(?:LLC|Inc\.?|Co\.?|Ltd\.?|Corporation|Corp\.?|Company|USA|America|North America|Motor Company|Motors)\b\.?", "", maker).strip(" ,") or "Manufacturer"
        title = f"{maker} recalls {units:,} {what}: {r.get('subject') or 'safety defect'}" if units else f"{maker} recall: {r.get('subject') or 'safety defect'}"
        advisory = "Do not drive these vehicles until repaired. " if dnd else "Park outside and away from buildings until repaired. " if park else ""
        if not re.match(r"\d{4}-\d{2}-\d{2}$", (r.get("report_received_date") or "")[:10]):
            continue  # no usable date: skip rather than break the run
        out.append({
            "title": title,
            "url": (r.get("recall_link") or {}).get("url") or f"https://www.nhtsa.gov/recalls?nhtsaId={r.get('nhtsa_id', '')}",
            "source": "NHTSA (US road safety agency)",
            "summary": (advisory + (r.get("defect_summary") or "") + " " + cons).strip()[:600],
            "published": (r.get("report_received_date") or "")[:10] + "T12:00:00+00:00",
            "topic": "Child car seats" if rtype == "Child Seat" else "Vehicles",
            "risk": "High" if high else "Low",
            "advisory": "Do not drive" if dnd else "Park outside" if park else "",
            "units": units,
            "official": True, "states": [], "country": "United States", "countries": ["United States"],
            "action": "Check your vehicle identification number (VIN) at nhtsa.gov/recalls or call the dealer; repairs are free.",
        })
    return out


def summarize_cpsc(rows):
    out = []
    for r in rows:
        title = r.get("Title") or ""
        if not title:
            continue
        prods = r.get("Products") or []
        units = sum(_num(p.get("NumberOfUnits")) for p in prods)
        injuries = " ".join(i.get("Name") or "" for i in r.get("Injuries") or [])
        hazard = " ".join(h.get("Name") or "" for h in r.get("Hazards") or [])
        remedy = " ".join(h.get("Name") or "" for h in r.get("Remedies") or [])
        deaths = re.search(r"\b(deaths?|died|fatal)\b", injuries, re.I)
        high = bool(deaths) or units >= 100000 or bool(re.search(r"\b(deaths?|died)\b", title, re.I) and units >= 10000)
        text = title + " " + " ".join((p.get("Type") or "") + " " + (p.get("Name") or "") for p in prods)
        if not re.match(r"\d{4}-\d{2}-\d{2}$", (r.get("RecallDate") or "")[:10]):
            continue  # no usable date: skip rather than break the run
        out.append({
            "title": title,
            "url": r.get("URL") or "https://www.cpsc.gov/Recalls",
            "source": "CPSC (US Consumer Product Safety Commission)",
            "summary": (hazard[:300] + (" Injuries: " + injuries[:150] if injuries and "none" not in injuries.lower() else "")).strip(),
            "published": (r.get("RecallDate") or "")[:10] + "T12:00:00+00:00",
            "topic": product_topic(text),
            "risk": "High" if high else "Low",
            "units": units,
            "image": ((r.get("Images") or [{}])[0].get("URL") or ""),
            "official": True, "states": [], "country": "United States", "countries": ["United States"],
            "action": remedy[:300],
        })
    return out


def fetch(now, days=30):
    """(items, errors) for vehicle and consumer product recalls in the last `days`."""
    since = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    items, errs = [], []
    try:
        q = urllib.parse.urlencode({"$query": f"SELECT * WHERE report_received_date >= '{since}T00:00:00' ORDER BY report_received_date DESC LIMIT 400"})
        items += summarize_nhtsa(_get(f"{NHTSA_URL}?{q}"))
    except Exception as e:  # noqa: BLE001
        errs.append(f"NHTSA: {e}")
    try:
        items += summarize_cpsc(_get(f"{CPSC_URL}?format=json&RecallDateStart={since}"))
    except Exception as e:  # noqa: BLE001
        errs.append(f"CPSC: {e}")
    return items, errs

"""Big product-injury lawsuits in federal court, for an "In court" line on medicine, recall and product cards.

Source: the official list of pending multidistrict litigation (MDL) that the U.S. Judicial Panel on Multidistrict
Litigation (JPML) posts as a PDF on the first business day of each month. When thousands of people sue over the
same product, federal courts group the cases into one MDL, so the list is a reliable record of the large product
cases without following single lawsuits or law-firm advertising.

Only product cases a family can act on are kept: medicines, medical devices, baby and children's products, cars
and household products. Vaccines are left out on purpose. Every line the site shows says these are claims a court
has not decided. Matching against a family's medicines happens on the phone; this file only builds site/court.json.
"""
import datetime as dt
import io
import json
import os
import re
import urllib.request

INDEX_URL = "https://www.jpml.uscourts.gov/node/375"
PDF_BASE = "https://www.jpml.uscourts.gov/sites/jpml/files/"
PDF_RE = re.compile(r"Pending_MDL_Dockets_By_Actions_Pending-([A-Za-z]+)-(\d{1,2})-(\d{4})\.pdf")
MIN_PENDING = 10        # smaller cases are mostly winding down
MIN_CASES = 12          # fewer product cases than this means the PDF did not parse; keep the last good list
REFRESH_HOURS = 20      # the list changes once a month, so look about once a day
NUM = r"\d{1,3}(?:,\d{3})*"
ROW_RE = re.compile(r"MDL\s*-\s*(\d{3,4})\s+IN\s+RE:\s*(.+?)\s+(" + NUM + r")\s+(" + NUM + r")[ \t]*(?=\r?\n|$)", re.S)
DISTRICTS = {"NJ": "the District of New Jersey", "OHS": "the Southern District of Ohio", "OHN": "the Northern District of Ohio", "SC": "the District of South Carolina",
             "ILN": "the Northern District of Illinois", "ILS": "the Southern District of Illinois", "MN": "the District of Minnesota",
             "INS": "the Southern District of Indiana", "FLN": "the Northern District of Florida", "FLS": "the Southern District of Florida",
             "FLM": "the Middle District of Florida", "GAN": "the Northern District of Georgia", "CAN": "the Northern District of California",
             "CAC": "the Central District of California", "CAS": "the Southern District of California", "PAE": "the Eastern District of Pennsylvania",
             "PAW": "the Western District of Pennsylvania", "AZ": "the District of Arizona", "MA": "the District of Massachusetts", "NYE": "the Eastern District of New York",
             "NYS": "the Southern District of New York", "LAE": "the Eastern District of Louisiana", "NH": "the District of New Hampshire",
             "NCW": "the Western District of North Carolina", "ARE": "the Eastern District of Arkansas", "MIE": "the Eastern District of Michigan",
             "MD": "the District of Maryland", "WIE": "the Eastern District of Wisconsin"}

# Plain-language descriptions. terms are matched as whole words on the phone; "not" stops a match (Zantac 360 is famotidine).
# note says what the lawsuits claim, in the panel's own terms, never that the claims are true.
GLP1 = ["ozempic", "wegovy", "rybelsus", "semaglutide", "mounjaro", "zepbound", "tirzepatide", "saxenda", "victoza",
        "liraglutide", "trulicity", "dulaglutide", "byetta", "bydureon", "exenatide", "glp 1"]
PPI = ["omeprazole", "esomeprazole", "lansoprazole", "dexlansoprazole", "pantoprazole", "rabeprazole", "prilosec", "nexium",
       "prevacid", "dexilant", "protonix", "aciphex", "zegerid", "proton pump inhibitor", "proton pump inhibitors"]
CASES = {
    2924: ("Zantac (ranitidine)", "med", ["zantac", "ranitidine"], ["zantac 360", "famotidine"], "The claims are about cancer. Zantac was taken off the US market in 2020; today’s Zantac 360 is a different medicine (famotidine)."),
    2789: ("heartburn medicines called proton pump inhibitors (PPIs)", "med", PPI, [], "The claims are about kidney problems after long-term use."),
    3094: ("GLP-1 medicines such as Ozempic, Wegovy and Mounjaro", "med", GLP1, [], "The claims are about stomach and bowel problems, such as gastroparesis and blockages."),
    3163: ("GLP-1 medicines such as Ozempic and Wegovy", "med", GLP1, [], "The claims are about a rare eye condition (NAION) that can cause vision loss."),
    3140: ("the Depo-Provera birth control shot", "med", ["depo provera", "depo subq provera", "depoprovera"], [], "The claims are about brain tumors called meningiomas."),
    2875: ("valsartan, losartan and irbesartan blood pressure medicines", "med", ["valsartan", "losartan", "irbesartan", "diovan", "cozaar", "avapro", "hyzaar", "exforge", "avalide"], [], "The claims are about lots recalled from 2018 on for an impurity called NDMA, not every pill."),
    2243: ("Fosamax (alendronate)", "med", ["fosamax", "alendronate"], [], "The claims are about thigh bone fractures."),
    2973: ("Elmiron (pentosan polysulfate)", "med", ["elmiron", "pentosan"], [], "The claims are about eye damage."),
    2740: ("Taxotere (docetaxel)", "med", ["taxotere", "docetaxel"], [], "The claims are about permanent hair loss."),
    3023: ("Taxotere (docetaxel)", "med", ["taxotere", "docetaxel"], [], "The claims are about eye injuries (blocked tear ducts)."),
    3092: ("Suboxone film", "med", ["suboxone"], [], "The claims are about tooth decay from the film that dissolves in the mouth."),
    3043: ("acetaminophen (Tylenol)", "med", ["acetaminophen", "tylenol", "paracetamol"], [], "The claims are about use during pregnancy."),
    3050: ("Chantix (varenicline)", "med", ["chantix", "varenicline"], [], "The claims are about recalled lots with an impurity (a nitrosamine)."),
    3006: ("Tasigna (nilotinib)", "med", ["tasigna", "nilotinib"], [], "The claims are about narrowing of the arteries."),
    2974: ("the Paragard IUD", "device", ["paragard"], [], "The claims are about the IUD breaking during removal."),
    3014: ("recalled Philips CPAP and BiPAP machines", "device", ["dreamstation", "philips respironics", "philips cpap", "philips bipap", "philips ventilator"], [], "The claims are about sound-dampening foam inside recalled machines breaking down."),
    3081: ("Bard implanted ports", "device", ["bard port", "bard implanted port", "powerport"], [], "The claims are about ports breaking, moving or causing infections."),
    3125: ("AngioDynamics implanted ports", "device", ["angiodynamics", "navilyst", "smartport", "bioflo port"], [], "The claims are about ports breaking, moving or causing infections."),
    2846: ("Bard hernia mesh", "device", ["bard hernia mesh", "ventralex", "perfix", "3dmax", "kugel"], [], "The claims are about mesh failing after hernia repair."),
    3029: ("Covidien hernia mesh", "device", ["covidien hernia mesh", "parietex", "symbotex"], [], "The claims are about mesh failing after hernia repair."),
    2753: ("Atrium C-Qur hernia mesh", "device", ["c qur"], [], "The claims are about mesh failing after hernia repair."),
    2570: ("Cook IVC filters", "device", ["cook ivc filter", "cook celect", "gunther tulip"], [], "The claims are about blood clot filters breaking or moving."),
    2666: ("Bair Hugger warming blankets", "device", ["bair hugger"], [], "The claims are about infections after joint replacement surgery."),
    3044: ("Exactech knee, hip and ankle implants", "device", ["exactech"], [], "The claims are about implant plastic wearing out early."),
    2921: ("Allergan Biocell textured breast implants", "device", ["biocell", "allergan breast implant", "textured breast implant", "textured breast implants"], [], "The claims are about a rare lymphoma (BIA-ALCL)."),
    3181: ("Boston Scientific spinal cord stimulators", "device", ["boston scientific spinal cord stimulator", "boston scientific spinal cord stimulators", "wavewriter"], [], "The claims are about injuries linked to these devices."),
    3079: ("Tepezza (teprotumumab)", "med", ["tepezza", "teprotumumab"], [], "The claims are about hearing loss and ringing in the ears."),
    3180: ("Dupixent (dupilumab)", "med", ["dupixent", "dupilumab"], [], "The claims are about a rare lymphoma that affects the skin (CTCL)."),
    3172: ("the Cartiva toe implant", "device", ["cartiva"], [], "The claims are about the implant failing."),
    2768: ("Stryker LFIT V40 hip parts", "device", ["lfit", "v40"], [], "The claims are about hip implant parts corroding."),
    2197: ("DePuy ASR hip implants", "device", ["depuy asr", "asr hip"], [], "The claims are about metal hip implants failing."),
    3026: ("Abbott formula for premature babies", "baby", ["similac", "neosure", "preterm formula", "preemie formula"], [], "The claims are about formula given to premature babies and a bowel disease called NEC."),
    3037: ("recalled Abbott infant formula", "baby", ["similac", "alimentum", "elecare"], [], "The claims are about formula from the Sturgis, Michigan plant recalled in 2022."),
    3101: ("baby food brands", "baby", ["baby food", "beech nut", "gerber", "earth s best", "happy baby", "sprout organic", "parent s choice"], [], "The claims are about heavy metals in baby food."),
    2938: ("Evenflo booster seats", "baby", ["evenflo"], [], "The claims are about how the Big Kid booster seat was marketed."),
    3087: ("Onewheel boards", "home", ["onewheel", "future motion"], [], "The claims are about boards stopping suddenly and throwing riders."),
    2738: ("Johnson & Johnson talc baby powder", "home", ["johnson s baby powder", "johnson johnson baby powder", "j j baby powder", "j j talc", "shower to shower"], [], "The claims are about talc powder and cancer."),
    3060: ("hair relaxers", "home", ["hair relaxer", "hair relaxers", "relaxer", "chemical straightener"], [], "The claims are about cancers after long-term use."),
    2741: ("Roundup weed killer", "home", ["roundup weed", "roundup weedkiller", "roundup weed killer", "roundup herbicide", "roundup glyphosate"], [], "The claims are about a blood cancer (non-Hodgkin lymphoma)."),
    2599: ("Takata airbags", "car", ["takata"], [], "The claims are about airbag inflators that can explode."),
    3051: ("ARC airbag inflators", "car", ["arc automotive", "arc airbag", "arc inflator", "arc inflators"], [], "The claims are about airbag inflators that can explode."),
    2905: ("ZF-TRW airbag control units", "car", ["zf trw", "zf-trw", "airbag control unit"], [], "The claims are about airbags that may not open in a crash."),
    3040: ("Chrysler Pacifica plug-in hybrids", "car", ["pacifica hybrid", "pacifica plug in"], [], "The claims are about a battery fire recall."),
}
# New cases are often matched by name before their number is known here.
NAME_CASES = [
    (r"\bByHeart\b", ("ByHeart infant formula", "baby", ["byheart"], [], "The claims are about infant botulism linked to ByHeart formula, which was recalled in November 2025.")),
    (r"\bTepezza\b", CASES[3079]),
    (r"\bDupixent\b", CASES[3180]),
    (r"\bAbbott\b.*Spinal Cord Stimulator", ("Abbott spinal cord stimulators", "device", ["abbott spinal cord stimulator", "abbott spinal cord stimulators"], [], "The claims are about injuries linked to these devices.")),
    (r"\bNevro\b", ("Nevro spinal cord stimulators", "device", ["nevro", "senza"], [], "The claims are about injuries linked to these devices.")),
    (r"\bAirtag\b", ("Apple AirTags", "home", ["airtag", "airtags"], [], "The claims are about AirTags being used to track people without their consent.")),
    (r"\bMONAT\b", ("MONAT hair care products", "home", ["monat"], [], "The claims are about hair loss and scalp problems.")),
]
SKIP_NAME = re.compile(r"Turnout Gear|Firefighting Foam|AFFF|Paraquat|Earplug|Vaccine|Gardasil|Social Media", re.I)
# Product cases that are outside the family core (farm chemicals, military gear, emissions, theft) or vaccines,
# where a lawsuit line could mislead more than it helps.
SKIP = {2873, 3004, 2885, 1358, 3078, 2672, 3052, 2814, 3047, 3036, 2848, 2913, 2151, 3015}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def short_name(full):
    """'Hair Relaxer Marketing, Sales Practices, and Products Liability Litigation' -> 'Hair Relaxer'."""
    s = re.split(r",?\s*(?:Marketing|Sales Practices|Products Liability|Product Liability)\b", full, maxsplit=1)[0]
    return re.sub(r"\s+", " ", s).strip(" ,-")


def parse_text(text):
    """Rows from the text of 'Pending MDL Dockets By Actions Pending'. Names can wrap onto the next line."""
    rows = []
    for m in ROW_RE.finditer(text):
        name = re.sub(r"\s+", " ", m.group(2)).strip()
        if len(name) > 220:  # ran across a page header; skip rather than guess
            continue
        pre = text[max(0, m.start() - 120):m.start()].splitlines()
        lead = pre[-1].strip() if pre else ""
        dist = lead.split(" ", 1)[0] if lead[:1].isupper() and lead.split(" ", 1)[0].isupper() and 1 < len(lead.split(" ", 1)[0]) <= 3 else ""
        rows.append({"n": int(m.group(1)), "name": name, "pend": int(m.group(3).replace(",", "")),
                     "total": int(m.group(4).replace(",", "")), "dist": dist})
    return rows


def pick(rows):
    """Keep family product cases, add the plain-language description."""
    out, new = [], []
    for r in rows:
        if r["n"] in SKIP or SKIP_NAME.search(r["name"]) or r["pend"] < MIN_PENDING or not re.search(r"products? liability", r["name"], re.I):
            continue
        c = CASES.get(r["n"]) or next((v for rx, v in NAME_CASES if re.search(rx, r["name"], re.I)), None)
        if c:
            label, kind, terms, nots, note = c
        else:  # a new case nobody has described yet: match only on its own short name, and log it for a look
            label, kind, nots, note = short_name(r["name"]), "other", [], ""
            terms = [_norm(label)] if 0 < len(label.split()) <= 3 else []
            new.append(r["name"])
            if not terms:
                continue
        out.append({"n": r["n"], "label": label, "kind": kind, "terms": [_norm(t) for t in terms], "not": [_norm(t) for t in nots],
                    "note": note, "pend": r["pend"], "total": r["total"], "court": DISTRICTS.get(r.get("dist", ""), ""), "name": r["name"]})
    out.sort(key=lambda x: -x["pend"])
    return out, new


def pdf_text(data):
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Sanivius/1.0; +https://sanivius.com)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def candidates(now, index_html=""):
    """Report URLs to try, newest first: the ones the panel's page links to, then the first days of recent months."""
    seen, out = set(), []
    for m in PDF_RE.finditer(index_html or ""):
        out.append(PDF_BASE + m.group(0))
    d = now.date()
    for back in range(3):
        y, mo = d.year, d.month - back
        while mo < 1:
            y, mo = y - 1, mo + 12
        for day in range(1, 6):
            if dt.date(y, mo, day) <= d:
                out.append(PDF_BASE + f"Pending_MDL_Dockets_By_Actions_Pending-{MONTHS[mo - 1]}-{day}-{y}.pdf")
    return [u for u in out if not (u in seen or seen.add(u))]


def report_date(url):
    m = PDF_RE.search(url)
    if not m:
        return ""
    try:
        return dt.date(int(m.group(3)), MONTHS.index(m.group(1).capitalize()) + 1, int(m.group(2))).isoformat()
    except ValueError:
        return ""


def fetch(now, cache_path=".cache/court.json", seed_path="data/court_seed.json", get=None):
    """The current list, refreshed about once a day. Falls back to the last good list, then to the seed."""
    get = get or _get
    have = None
    for p in (cache_path, seed_path):
        if os.path.exists(p):
            try:
                have = json.load(open(p, encoding="utf-8"))
                break
            except Exception:  # noqa: BLE001
                pass
    if have and have.get("rows"):  # descriptions change more often than the list, so apply the current ones
        have["cases"] = pick(have["rows"])[0]
    if have and have.get("checked") and cache_path and os.path.exists(cache_path):
        try:
            if now - dt.datetime.fromisoformat(have["checked"]) < dt.timedelta(hours=REFRESH_HOURS):
                return have
        except ValueError:
            pass
    try:
        index_html = get(INDEX_URL).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        index_html = ""
    result = None
    for url in candidates(now, index_html):
        rd = report_date(url)
        if have and rd and rd < have.get("report_date", ""):
            break  # older than what we already have
        try:
            data = get(url)
        except Exception:  # noqa: BLE001
            continue
        if not data[:5] == b"%PDF-":
            continue
        try:
            rows = parse_text(pdf_text(data))
            cases, new = pick(rows)
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] court cases: could not read {url}: {exc}")
            break
        if len(cases) < MIN_CASES:
            print(f"[warn] court cases: only {len(cases)} product cases parsed from {url}; keeping the last list")
            break
        for n in new:
            print(f"[court] new product case without a plain description yet: {n}")
        result = {"report_date": rd, "source": url, "cases": cases, "rows": rows}
        break
    out = result or have or {"report_date": "", "source": "", "cases": []}
    out["checked"] = now.isoformat()
    if cache_path:
        os.makedirs(os.path.dirname(cache_path) or ".", exist_ok=True)
        json.dump(out, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)
    return out


def site_json(data, now):
    """Compact file for the site: c = cases with label, kind, terms, not, note, pending, total, court."""
    return {"updated": now.isoformat(), "report_date": data.get("report_date", ""), "source": data.get("source", ""),
            "c": [{"n": c["n"], "l": c["label"], "k": c["kind"], "t": c["terms"], "x": c.get("not", []), "m": c.get("note", ""),
                   "p": c["pend"], "a": c["total"], "ct": c.get("court", "")} for c in data.get("cases", []) if c.get("terms")]}

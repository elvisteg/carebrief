"""Fetch the agency pages the guidance cites, report HTTP status, and print the text around key phrases so each claim
can be checked against the page. Also checks the state health department addresses. Run from the "Probe feeds" workflow."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed  # noqa: E402

B = "https://www.cdc.gov/"
PAGES = {
    B + "measles/vaccines/index.html": ["12 through 15 months", "4 through 6 years", "6 through 11 months", "adults"],
    B + "measles/signs-symptoms/index.html": ["rash", "4 days", "high fever"],
    B + "measles/hcp/clinical-overview/index.html": ["72 hours", "6 days", "airborne", "immediately", "negative pressure", "vitamin A"],
    B + "bird-flu/prevention/index.html": ["raw", "165", "sick or dead", "unpasteurized"],
    B + "bird-flu/signs-symptoms/index.html": ["conjunctivitis", "eye", "fever"],
    B + "bird-flu/hcp/clinicians-evaluating-patients/index.html": ["oseltamivir", "N95", "conjunctival", "health department"],
    B + "covid/prevention/index.html": ["vaccin", "stay home"],
    B + "covid/treatment/index.html": ["Paxlovid", "5 days", "high risk"],
    B + "flu/treatment/index.html": ["48 hours", "oseltamivir", "high risk"],
    B + "flu/prevention/index.html": ["vaccine", "6 months"],
    B + "mpox/prevention/index.html": ["JYNNEOS", "skin-to-skin", "rash"],
    B + "mpox/signs-symptoms/index.html": ["rash", "fever"],
    B + "salmonella/prevention/index.html": ["recall", "165", "wash"],
    B + "salmonella/signs-symptoms/index.html": ["102", "diarrhea", "dehydrat"],
    B + "ecoli/prevention/index.html": ["160", "wash", "recall"],
    B + "ecoli/signs-symptoms/index.html": ["bloody", "antibiotic", "kidney"],
    B + "listeria/prevention/index.html": ["pregnan", "deli", "recall"],
    B + "listeria/symptoms/index.html": ["pregnan", "fever", "stiff neck"],
    B + "pertussis/prevention/index.html": ["Tdap", "27", "36", "pregnan"],
    B + "pertussis/hcp/clinical-care/index.html": ["macrolide", "azithromycin", "prophylaxis", "5 days"],
    B + "dengue/prevention/index.html": ["repellent", "standing water", "screens"],
    B + "dengue/signs-symptoms/index.html": ["warning", "abdominal", "vomit", "bleeding"],
    B + "dengue/hcp/clinical-presentation/index.html": ["acetaminophen", "NSAID", "aspirin"],
    B + "publichealthgateway/healthdirectories/healthdepartments.html": ["State", "Territor"],
}
for url, words in PAGES.items():
    try:
        status, ctype, body = fetch_feed(url)
    except Exception as exc:  # noqa: BLE001
        print(f"\n## ERROR {str(exc)[:90]}  {url}")
        continue
    print(f"\n## HTTP {status}  {url}")
    if status != 200:
        continue
    text = re.sub(r"\s+", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", body.decode("utf-8", "replace"), flags=re.S))
    for w in words:
        hits = [m.start() for m in re.finditer(re.escape(w), text, re.I)][:2]
        if not hits:
            print(f"   [{w}] NOT FOUND")
        for i in hits[:1]:
            print(f"   [{w}] ...{text[max(0, i - 110): i + 150]}...")

STATE = {
 "Alabama": "https://www.alabamapublichealth.gov/", "Alaska": "https://health.alaska.gov/dph/", "Arizona": "https://www.azdhs.gov/",
 "Arkansas": "https://healthy.arkansas.gov/", "California": "https://www.cdph.ca.gov/", "Colorado": "https://cdphe.colorado.gov/",
 "Connecticut": "https://portal.ct.gov/dph", "Delaware": "https://dhss.delaware.gov/dph/", "District of Columbia": "https://dchealth.dc.gov/",
 "Florida": "https://www.floridahealth.gov/", "Georgia": "https://dph.georgia.gov/", "Hawaii": "https://health.hawaii.gov/",
 "Idaho": "https://healthandwelfare.idaho.gov/", "Illinois": "https://dph.illinois.gov/", "Indiana": "https://www.in.gov/health/",
 "Iowa": "https://hhs.iowa.gov/", "Kansas": "https://www.kdhe.ks.gov/", "Kentucky": "https://www.chfs.ky.gov/agencies/dph/Pages/default.aspx",
 "Louisiana": "https://ldh.la.gov/", "Maine": "https://www.maine.gov/dhhs/mecdc/", "Maryland": "https://health.maryland.gov/",
 "Massachusetts": "https://www.mass.gov/orgs/department-of-public-health", "Michigan": "https://www.michigan.gov/mdhhs",
 "Minnesota": "https://www.health.state.mn.us/", "Mississippi": "https://msdh.ms.gov/", "Missouri": "https://health.mo.gov/",
 "Montana": "https://dphhs.mt.gov/", "Nebraska": "https://dhhs.ne.gov/", "Nevada": "https://dpbh.nv.gov/", "New Hampshire": "https://www.dhhs.nh.gov/",
 "New Jersey": "https://www.nj.gov/health/", "New Mexico": "https://www.nmhealth.org/", "New York": "https://health.ny.gov/",
 "North Carolina": "https://www.dph.ncdhhs.gov/", "North Dakota": "https://www.hhs.nd.gov/health", "Ohio": "https://odh.ohio.gov/",
 "Oklahoma": "https://oklahoma.gov/health.html", "Oregon": "https://www.oregon.gov/oha/", "Pennsylvania": "https://www.pa.gov/agencies/health",
 "Puerto Rico": "https://www.salud.pr.gov/", "Rhode Island": "https://health.ri.gov/", "South Carolina": "https://dph.sc.gov/",
 "South Dakota": "https://doh.sd.gov/", "Tennessee": "https://www.tn.gov/health.html", "Texas": "https://www.dshs.texas.gov/",
 "Utah": "https://dhhs.utah.gov/", "Vermont": "https://www.healthvermont.gov/", "Virginia": "https://www.vdh.virginia.gov/",
 "Washington": "https://doh.wa.gov/", "West Virginia": "https://dh.wv.gov/", "Wisconsin": "https://www.dhs.wisconsin.gov/", "Wyoming": "https://health.wyo.gov/",
}
print("\n\n== STATE HEALTH DEPARTMENTS", len(STATE))
for name, url in STATE.items():
    try:
        status, _, body = fetch_feed(url)
    except Exception as exc:  # noqa: BLE001
        print(f"STATE FAIL {name}: {str(exc)[:70]}  {url}")
        continue
    print(f"STATE {'OK' if status == 200 else 'HTTP ' + str(status)} {name} {url}")

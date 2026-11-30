"""Fetch the agency pages the guidance cites, report HTTP status, and print the text around key phrases so each claim
can be checked against the page. Also checks the state health department addresses. Run from the "Probe feeds" workflow."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_news import fetch_feed  # noqa: E402

B = "https://www.cdc.gov/"
PAGES = {
    B + "monkeypox/prevention/index.html": ["vaccin", "skin", "rash", "JYNNEOS"],
    B + "monkeypox/signs-symptoms/index.html": ["rash", "fever", "lesion", "days"],
    B + "monkeypox/hcp/vaccine-considerations/index.html": ["high risk", "JYNNEOS"],
    B + "monkeypox/hcp/clinical-care/index.html": ["tecovirimat", "report", "isolat"],
    B + "monkeypox/hcp/index.html": ["report", "health department"],
    B + "listeria/signs-symptoms/index.html": ["pregnan", "stiff neck", "fever"],
    B + "listeria/hcp/clinical-care/index.html": ["antibiotic", "ampicillin", "recalled"],
    B + "pertussis/vaccines/tdap-vaccination-during-pregnancy.html": ["27", "36", "78"],
    B + "pertussis/hcp/vaccine-recommendations/index.html": ["Tdap", "27", "DTaP"],
    B + "dengue/treatment/index.html": ["acetaminophen", "aspirin", "24", "warning"],
    B + "dengue/hcp/clinical-care/index.html": ["antiviral", "warning signs", "hospital"],
    B + "measles/hcp/index.html": ["report", "health department"],
    B + "bird-flu/index.html": ["bird flu", "H5N1"],
    B + "flu/hcp/antivirals/index.html": ["antiviral", "oseltamivir"],
    B + "covid/vaccines/index.html": ["vaccin"],
    B + "salmonella/index.html": ["Salmonella"],
    B + "ecoli/index.html": ["E. coli"],
    B + "listeria/index.html": ["Listeria"],
    B + "dengue/index.html": ["dengue"],
    B + "mpox/index.html": ["mpox"],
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


import json
from datetime import datetime, timezone

import item_pages

NOW = datetime(2026, 12, 11, 15, 0, tzinfo=timezone.utc)


def _site(tmp_path, items, drugs=(), events=()):
    (tmp_path / "news.json").write_text(json.dumps({"items": items, "shortages": {"drugs": list(drugs)}, "events": list(events)}))
    (tmp_path / "sitemap.xml").write_text('<?xml version="1.0"?>\n<urlset>\n</urlset>\n')
    return tmp_path


def _alert(**kw):
    base = {"id": "abc123456", "category": "Alerts", "kind": "Recall", "official": True, "country": "United States",
            "title": "Acme recalls peanut butter over Salmonella", "summary": "Jars with lot 2417 may contain Salmonella.",
            "source": "FDA", "url": "https://www.fda.gov/x", "published": "2026-12-11T14:45:00+00:00", "states": ["Ohio"]}
    base.update(kw)
    return base


def test_alert_page_is_crawlable_and_official_only(tmp_path):
    site = _site(tmp_path, [_alert(), _alert(id="news999999", official=False, title="Blog says recall"),
                            _alert(id="who0000000", country="", title="WHO global notice", kind="Outbreak notice")])
    urls, fresh = item_pages.write_all(site, now=NOW)
    pages = [u for u in urls if "/alerts/" in u]
    assert len(pages) == 1 and pages[0].endswith("acme-recalls-peanut-butter-over-salmonella-abc123/")
    html = (site / "alerts" / "acme-recalls-peanut-butter-over-salmonella-abc123" / "index.html").read_text()
    assert '<link rel="canonical" href="https://sanivius.com/alerts/acme-recalls-peanut-butter-over-salmonella-abc123/">' in html
    assert "<h1>Acme recalls peanut butter over Salmonella</h1>" in html and "What to do" in html and "Read the full notice from FDA" in html
    assert 'href="../../states/ohio/"' in html and "BreadcrumbList" in html
    assert pages[0] in fresh  # published 15 minutes ago -> sent to IndexNow


def test_shortage_outbreak_and_hub_pages(tmp_path):
    drugs = [{"name": "Amoxicillin", "avail": "Limited", "since": "2026-12-01", "for": "Infectious disease"},
             {"name": "Cefdinir", "avail": "Unavailable", "since": "2026-11-01", "for": "Infectious disease"}]
    events = [{"disease": "Measles", "country": "United States", "states": ["Texas", "Ohio"], "level": "Confirmed", "trend": "Rising",
               "figures": {"cases": 120, "source": "CDC", "as_of": "2026-12-03", "url": "https://www.cdc.gov/measles"},
               "items": [{"title": "Texas measles update", "url": "https://dshs.texas.gov/m", "official": True, "source": "Texas DSHS", "published": "2026-12-10T00:00:00+00:00"}]},
              {"disease": "Ebola", "country": "Uganda", "states": []}]
    site = _site(tmp_path, [_alert()], drugs, events)
    urls, _ = item_pages.write_all(site, now=NOW)
    assert "https://sanivius.com/shortages/amoxicillin/" in urls and "https://sanivius.com/outbreaks/measles/" in urls
    assert not any("ebola" in u for u in urls)  # only outbreaks in the US
    sh = (site / "shortages" / "amoxicillin" / "index.html").read_text()
    assert "Amoxicillin shortage" in sh and "Cefdinir" in sh and "Don’t stop or change a medicine" in sh
    ob = (site / "outbreaks" / "measles" / "index.html").read_text()
    assert "120 cases" in ob and "Texas measles update" in ob and 'href="../../states/texas/"' in ob
    for hub in ("recalls", "shortages", "outbreaks"):
        assert (site / hub / "index.html").exists() and f"https://sanivius.com/{hub}/" in urls
    sm = (site / "sitemap.xml").read_text()
    assert sm.count("<url>") == len(urls) and "shortages/amoxicillin/" in sm


def test_daily_ping_includes_hubs_once(tmp_path):
    site = _site(tmp_path, [_alert(published="2026-12-01T00:00:00+00:00")], [{"name": "Amoxicillin", "avail": "Limited"}])
    _, fresh = item_pages.write_all(site, now=NOW)
    assert fresh == []  # nothing new, not the daily run
    _, fresh = item_pages.write_all(site, now=datetime(2026, 12, 11, 11, 5, tzinfo=timezone.utc))
    assert "https://sanivius.com/recalls/" in fresh and "https://sanivius.com/shortages/amoxicillin/" in fresh
    assert json.loads((site / "indexnow.json").read_text())["urls"] == fresh

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import rss_feeds

NOW = datetime(2026, 12, 11, 17, 0, tzinfo=timezone.utc)


def item(id, title, kind, hours=2, **kw):
    d = {"id": id, "title": title, "url": f"https://example.gov/{id}", "source": "FDA", "category": "Alerts", "kind": kind,
         "topic": "", "risk": "", "status": "", "official": True, "country": "", "states": [], "summary": "s",
         "published": (NOW - timedelta(hours=hours)).isoformat()}
    d.update(kw)
    return d


NEWS = {"items": [
    item("a1", "Company recalls cookie mix", "Recall", topic="Food"),
    item("a2", "Flood Warning in Texas: 4 counties", "Natural hazard", risk="High", states=["Texas"], country="United States", source="National Weather Service"),
    item("a3", "Measles outbreak grows in Texas", "Outbreak notice", states=["Texas"], country="United States", source="Texas DSHS"),
    item("a4", "Flu outbreak in Scotland", "Outbreak notice", country="United Kingdom", source="UKHSA"),
    item("a5", "Global health financing report", "Outbreak notice", source="World Health Organization"),
    item("a6", "Old recall", "Recall", topic="Food", hours=24 * 9),
]}


def titles(path):
    return [i.find("title").text for i in ET.parse(path).getroot()[0].findall("item")]


def test_feeds(tmp_path):
    rss_feeds.write_feeds(NEWS, tmp_path, NOW)
    f = tmp_path / "feeds"
    us, tx, wy = titles(f / "us.xml"), titles(f / "texas.xml"), titles(f / "wyoming.xml")
    assert "Flood Warning in Texas: 4 counties" in us and "Company recalls cookie mix" in us
    assert not any("outbreak" in t.lower() or "report" in t.lower() for t in us)  # outbreaks live in Be aware, like the site
    assert "Old recall" not in us  # 7-day window
    assert set(tx) == {"Flood Warning in Texas: 4 counties", "Measles outbreak grows in Texas", "Company recalls cookie mix"}
    assert wy == ["Company recalls cookie mix"]  # nationwide recall reaches every state
    assert titles(f / "outbreaks.xml") == ["Measles outbreak grows in Texas"]  # US only
    assert titles(f / "food-recalls.xml") == ["Company recalls cookie mix"]
    link = ET.parse(f / "us.xml").getroot()[0].find("item/link").text
    assert link.startswith("https://sanivius.com/?src=rss#item=")
    opml = ET.parse(f / "sanivius.opml").getroot()
    assert len(opml.findall(".//outline[@type='rss']")) == 1 + 5 + 52


def test_state_page_section():
    import pages
    wd = {"updated": "2026-12-11T17:00:00+00:00", "us": {"alerts": 5, "high": 1, "resp": [{"virus": "Flu", "outlook": "rise"}]},
          "states": {"Texas": {"alerts": 2, "high": 0, "resp": [{"virus": "RSV", "outlook": "may_rise"}]}}}
    tpl = ('<html><head><title>Sanivius – X</title><link rel="canonical" href="https://sanivius.com/"><script type="application/ld+json">{}</script></head><body>'
           '<h1 class="sr">Sanivius: health threats near you</h1><section id="seo"><!--SEO--><a href="states/texas/">Texas</a><!--/SEO--></section></body></html>')
    sec = pages.seo_section("Texas", wd, [dict(NEWS["items"][1], published="2026-12-11T15:00:00+00:00")], "../../")
    out = pages.state_page(tpl, "Texas", seo=sec)
    assert '<h1 class="sr">Texas health threats today</h1>' in out
    assert "2 health alerts in Texas in the last 24 hours. Next 2 weeks, from CDC data: RSV may rise." in out
    assert 'href="#item=a2"' in out and 'href="../../states/ohio/"' in out and 'states/texas/">Texas<' not in out
    assert out.count('rel="canonical"') == 1 and 'href="https://sanivius.com/states/texas/"' in out
    assert "BreadcrumbList" in out

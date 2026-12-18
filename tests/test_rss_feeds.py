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

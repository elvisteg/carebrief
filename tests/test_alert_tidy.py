import fetch_news as f


def item(title, kind, source="WFAA", states=None, **kw):
    d = {"title": title, "kind": kind, "source": source, "category": "Alerts", "summary": "", "states": states or []}
    d.update(kw)
    return d


def test_foreign_outlets():
    assert f.foreign_outlet("www.hindustantimes.com", "Hindustan Times")
    assert f.foreign_outlet("beritajejaring.co.id", "BeritaJejaring.co.id")
    assert f.foreign_outlet("www.yorkpress.co.uk", "The York Press")
    assert f.foreign_outlet("", "懂球帝")
    assert not f.foreign_outlet("www.khou.com", "KHOU")
    assert not f.foreign_outlet("wyomingnewsnow.tv", "wyomingnewsnow.tv")


def test_policy_and_opinion_move_to_news():
    rows = [item("Pediatricians recommend early measles vaccine for infants", "Outbreak notice"),
            item("Republicans delay SNAP and Medicaid cuts", "Care access"),
            item("Florida woman sentenced to prison in $11 million Medicare fraud scheme", "Scam and fraud")]
    f.tidy_alerts(rows)
    assert [r["category"] for r in rows] == ["Policy", "Insurance", "Insurance"]


def test_real_alerts_stay():
    rows = [item("Minnesota measles cases surge to 310 as governor signs executive order", "Outbreak notice"),
            item("So far in 2026, 54 people in Michigan have had measles", "Outbreak notice"),
            item("Massachusetts hospital declares Code Black after IT outage, diverts ambulances", "Care access"),
            item("Police investigating overnight shooting", "Public safety", source="WSAZ"),
            item("Man shot during carjacking", "Public safety", source="Atlanta News First")]
    f.tidy_alerts(rows)
    assert all(r["category"] == "Alerts" and not r.get("drop") for r in rows), [(r["title"], r["category"], r.get("drop")) for r in rows]


def test_world_news_dropped():
    rows = [item("Car bombing in central Kyiv kills four", "Public safety", source="Stourbridge News"),
            item("Hepatitis B", "Outbreak notice", source="World Health Organization"),
            item("Blizzard nerfs all enemies in WoW raids", "Natural hazard", source="GamesRadar+")]
    f.tidy_alerts(rows)
    assert all(r.get("drop") for r in rows)

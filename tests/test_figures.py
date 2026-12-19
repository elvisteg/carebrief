import signals


def test_nationwide_text():
    assert signals.NATIONWIDE_RE.search("Measles cases climb to 1,864 nationwide")
    assert signals.NATIONWIDE_RE.search("cases across the U.S. this year")
    assert not signals.NATIONWIDE_RE.search("Kentucky reports 12 measles cases in Louisville")


def test_state_news_count_that_is_a_national_total_is_dropped():
    counts = {"Measles": {"cases": 6943, "source": "CDC", "as_of": "2026-12-03", "url": "u"}}
    ev = [{"scope": "state", "country": "United States", "disease": "Measles", "figures": {"cases": 1864, "source": "X", "official": False}},
          {"scope": "state", "country": "United States", "disease": "Measles", "figures": {"cases": 58, "source": "Y", "official": False}},
          {"scope": "state", "country": "United States", "disease": "Measles", "figures": {"cases": 1666, "source": "WI DHS", "official": True}},
          {"scope": "national", "country": "United States", "disease": "Measles", "figures": {"cases": 9, "source": "Z", "official": False}}]
    signals.apply_official_counts(ev, counts)
    assert ev[0]["figures"] is None
    assert ev[1]["figures"]["cases"] == 58
    assert ev[2]["figures"]["cases"] == 1666
    assert ev[3]["figures"] == {"cases": 6943, "source": "CDC", "official": True, "as_of": "2026-12-03", "url": "u"}

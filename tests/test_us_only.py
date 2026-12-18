import widget_data as w


def test_us_only_rule():
    assert not w.us_ok({"title": "Singapore flash flood warning", "country": "Singapore"})
    assert not w.us_ok({"title": "Health warning in Montreal about fake Ecstasy pills"})
    assert not w.us_ok({"title": "Civic body cracks down on fake doctors"})
    assert w.us_ok({"title": "Anything", "states": ["Texas"]})
    assert w.us_ok({"title": "Anything", "official": True, "source": "FDA Recalls and Safety Alerts"})
    assert not w.us_ok({"title": "High-income countries spend more on health", "official": True, "source": "World Health Organization (WHO)"})
    assert w.us_ok({"title": "Republicans agree to delay SNAP and Medicaid cuts"})
    assert w.us_ok({"title": "U.S. lawmaker says"})
    assert w.us_ok({"title": "Storm hits Ohio", "country": "", "countries": None})
    assert not w.us_ok({"title": "Statue of us"})  # lower-case "us" is not the country

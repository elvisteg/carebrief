from datetime import datetime, timezone
import report_card as rc

NOW = datetime(2026, 12, 11, 21, tzinfo=timezone.utc)


def news(**kw):
    base = {"items": [], "events": [], "wastewater": {"states": {}}, "clinical": {"states": {}}}
    base.update(kw)
    return base


def er(level, trend="steady"):
    return {"er": {v: {"level": level, "trend": trend} for v in ("Influenza", "COVID-19", "RSV")}}


def test_letters():
    assert [rc.letter(x) for x in (4, 3.5, 3, 2.2, 1.5, 0.3)] == ["A", "A", "B", "C", "D", "F"]
    assert rc.letter(None) == ""


def test_calm_state_gets_A_and_busy_state_lower():
    n = news(clinical={"states": {"Ohio": er("Very Low"), "Texas": er("High", "rising")}},
             events=[{"level": "Confirmed", "trend": "Rising", "country": "United States", "state": "", "states": ["Texas"], "disease": "Measles"}])
    g = rc.build(n, {}, NOW)["states"]
    assert g["Ohio"]["grade"] == "A"
    assert g["Texas"]["grade"] in ("C", "D", "F") and g["Texas"]["subjects"]["resp"]["grade"] == "F"
    assert g["Texas"]["subjects"]["outbreaks"]["detail"] == "Measles"
    assert "rank" not in g["Texas"]


def test_unconfirmed_outbreaks_ignored_and_no_cdc_data_not_graded():
    n = news(clinical={"states": {"Ohio": er("Low")}},
             events=[{"level": "Unconfirmed", "trend": "New", "country": "United States", "states": ["Ohio"], "disease": "X"}])
    g = rc.build(n, {}, NOW)["states"]
    assert g["Ohio"]["subjects"]["outbreaks"]["grade"] == "A"
    assert g["Puerto Rico"]["grade"] == ""


def test_card_html():
    g = rc.build(news(clinical={"states": {"Ohio": er("Low")}}), {}, NOW)
    h = rc.card_html("Ohio", g, "../../")
    assert "Ohio health and safety threat grade" in h and "../../methodology.html#grades" in h and "Rank" not in h
    assert "isn’t graded" in rc.card_html("Puerto Rico", g)

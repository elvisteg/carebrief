import json, re
import pages

WD = {"updated": "2026-12-11T21:34:00+00:00",
      "us": {"alerts": 12, "high": 3, "resp": [{"virus": "Flu", "outlook": "rise"}, {"virus": "COVID-19", "outlook": "steady"}, {"virus": "RSV", "outlook": "ease"}]},
      "states": {"Ohio": {"alerts": 0, "high": 0, "resp": [{"virus": "Flu", "outlook": "peak"}]}}}
GR = {"states": {"Ohio": {"grade": "B", "subjects": {"resp": {"detail": "Flu low and rising"}, "outbreaks": {"detail": "Measles"},
                                                     "alerts": {"detail": "None in the last 7 days"}, "weather": {"detail": "No warnings in the last 3 days"},
                                                     "outlook": {"detail": "Flu rising"}}}}}


def test_today_card_has_real_numbers():
    h = pages.today_html(None, WD)
    assert "Health alerts for where you live" in h and "US alerts today" in h and "Rising" in h and "Easing" in h and "Loading" not in h and "…" not in h
    o = pages.today_html("Ohio", WD, GR)
    assert "No new health alerts in Ohio" in o and "Peaking" in o and "Health grade" in o and 'id="today-h"' in o


def test_state_summary_is_specific():
    s = pages.summary_html("Ohio", GR)
    assert s.startswith('<p class="seosum">') and "Ohio right now" in s and "Measles" in s and "grade B" in s
    assert pages.summary_html("Texas", GR) == ""


def test_structured_data():
    ld = json.loads(re.search(r">(.*)</script>", pages.page_ld("Ohio", "https://sanivius.com/states/ohio/", WD["updated"])).group(1))
    types = [g["@type"] for g in ld["@graph"]]
    assert types == ["Organization", "WebSite", "WebPage", "BreadcrumbList"]
    assert ld["@graph"][2]["about"]["name"] == "Ohio" and ld["@graph"][2]["dateModified"] == WD["updated"]


def test_header_stamp():
    assert "Updated Dec 11, 2026" in pages.stamp('<span id="updated">Loading…</span>', WD["updated"])

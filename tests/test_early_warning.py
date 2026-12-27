"""Early-warning rules: only confirmed or well-corroborated, serious threats; each state needs its own evidence;
fast-moving dangers are never pushed; wastewater signals stay in the app."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import early_warning as ew  # noqa: E402

NOW = datetime(2026, 12, 26, 18, 0, tzinfo=timezone.utc)
POSTAL = {"Florida": "FL", "Texas": "TX", "Ohio": "OH", "Hawaii": "HI"}
ISO = lambda h: (NOW + timedelta(hours=h)).isoformat()  # noqa: E731


def nws(event, severity="Severe", urgency="Expected", status="Confirmed", counties=("FL|Miami-Dade County",), expires=24, topic="Heat waves"):
    return {"category": "Alerts", "kind": "Natural hazard", "official": True, "topic": topic, "status": status, "risk": "High" if severity in ("Severe", "Extreme") else "Low",
            "states": ["Florida"], "counties": list(counties), "country": "United States", "expires": ISO(expires), "published": ISO(-1),
            "title": f"{event} in Florida", "summary": "", "nws": {"event": event, "severity": severity, "urgency": urgency, "certainty": "Likely", "onset": ISO(2)}}


def run(items=(), events=(), outlook=None, ww=None):
    return ew.build({"items": list(items), "events": list(events), "wastewater": ww or {}}, outlook or {}, NOW, POSTAL)["warnings"]


class WeatherTest(unittest.TestCase):
    def test_extreme_heat_warning_is_a_pushed_warning(self):
        w = run([nws("Extreme Heat Warning", severity="Extreme", urgency="Immediate")])[0]
        self.assertEqual(w["tier"], "Warning")
        self.assertTrue(w["push"])
        self.assertEqual(w["counties"], ["FL|Miami-Dade County"])
        self.assertTrue(w["actions"])
        self.assertIn("National Weather Service", w["factors"][0][1])

    def test_advisories_are_left_out(self):
        self.assertEqual(run([nws("Heat Advisory", severity="Moderate")]), [])

    def test_watch_is_a_watch(self):
        w = run([nws("Hurricane Watch", status="Possible", urgency="Future", topic="Hurricanes and tropical storms")])[0]
        self.assertEqual(w["tier"], "Watch")

    def test_tornado_warning_shown_but_never_pushed(self):
        w = run([nws("Tornado Warning", severity="Extreme", urgency="Immediate", topic="Tornadoes")])[0]
        self.assertFalse(w["push"])
        self.assertTrue(w["fast"])

    def test_expired_alerts_are_dropped(self):
        self.assertEqual(run([nws("Extreme Heat Warning", severity="Extreme", expires=-2)]), [])

    def test_single_news_report_never_counts(self):
        item = {"category": "Alerts", "kind": "Natural hazard", "official": False, "risk": "High", "coverage": 1, "states": ["Texas"],
                "published": ISO(-2), "title": "Wildfire forces evacuations", "topic": "Wildfires"}
        self.assertEqual(run([item]), [])
        item["coverage"] = 4
        self.assertEqual(run([item])[0]["tier"], "Watch")


class OutbreakTest(unittest.TestCase):
    def event(self, items, states=("Ohio", "Texas"), level="Confirmed", disease="Measles"):
        return {"id": "e1", "disease": disease, "country": "United States", "level": level, "trend": "Rising", "states": list(states),
                "sources": len(items), "new_24h": 20, "last_seen": ISO(-3), "items": items, "first_official_source": "Ohio Department of Health"}

    def test_each_state_needs_its_own_evidence(self):
        items = [{"title": "Measles cases rise in Ohio", "source": "Ohio Department of Health", "official": True}]
        ws = run(events=[self.event(items)])
        self.assertEqual([w["state"] for w in ws], ["OH"])  # Texas is listed, but nothing shows it is there
        self.assertEqual(ws[0]["tier"], "Warning")

    def test_three_outlets_make_a_watch_two_do_not(self):
        items = [{"title": f"Measles in Texas school {i}", "source": f"Outlet {i}", "official": False} for i in range(2)]
        self.assertEqual(run(events=[self.event(items, states=("Texas",), level="Corroborated")]), [])
        items.append({"title": "Texas measles count grows", "source": "Outlet 3", "official": False})
        self.assertEqual(run(events=[self.event(items, states=("Texas",), level="Corroborated")])[0]["tier"], "Watch")

    def test_travel_case_is_not_called_an_outbreak(self):
        items = [{"title": "Travel-associated dengue case confirmed", "source": "Hawaii Department of Health", "official": True}]
        w = run(events=[self.event(items, states=("Hawaii",), disease="Dengue")])[0]
        self.assertIn("Travel-related", w["title"])
        self.assertNotEqual(w["tier"], "Warning")

    def test_seasonal_viruses_use_the_outlook_instead(self):
        items = [{"title": "Flu rising in Ohio", "source": "Ohio Department of Health", "official": True}]
        self.assertEqual(run(events=[self.event(items, disease="Influenza")]), [])


class SignalsTest(unittest.TestCase):
    def test_high_confidence_rise_is_a_watch(self):
        ol = {"states": {"Florida": {"resp": [{"virus": "Flu", "key": "flu", "outlook": "rise", "confidence": "High", "now": 3, "model": {"p": {"rise": 0.9}}}]}}}
        w = run(outlook=ol)[0]
        self.assertEqual(w["kind"], "respiratory")
        self.assertIn(w["tier"], ("Watch", "Warning"))

    def test_wastewater_detection_stays_in_the_app(self):
        ww = {"states": {"Florida": {"Measles": {"kind": "detect", "week_end": ISO(-72)}}}}
        w = run(ww=ww)[0]
        self.assertFalse(w["push"])
        self.assertEqual(w["tier"], "Watch")


if __name__ == "__main__":
    unittest.main()

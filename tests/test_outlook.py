import datetime as dt
import unittest

import outlook

NOW = dt.datetime(2026, 12, 11, 15, tzinfo=dt.timezone.utc)


def news(ww_trend="rising", er_trend="rising"):
    return {
        "wastewater": {"states": {"Michigan": {"Influenza": {"kind": "level", "level": "High", "trend": ww_trend, "sites": 10, "week_end": "2026-12-05"},
                                               "Measles": {"kind": "detect", "detected_sites": 1, "sites": 9, "counties": ["Wayne"], "last_detect": "2026-12-01"}}}},
        "clinical": {"states": {"Michigan": {"er": {"Influenza": {"level": "Moderate", "trend": er_trend, "pct": 3.0}}, "hosp": {"Influenza": {"change_pct": 40}}}}},
        "events": [{"id": "m1", "disease": "Measles", "country": "United States", "level": "Confirmed", "trend": "Rising", "states": ["Ohio", "Indiana"], "new_24h": 12},
                   {"id": "c1", "disease": "COVID-19", "country": "United States", "level": "Confirmed", "trend": "Rising", "states": ["Ohio"], "new_24h": 3}],
        "items": [{"id": "w1", "kind": "Natural hazard", "risk": "High", "official": True, "states": ["Michigan"], "title": "Winter Storm Warning", "published": "2026-12-11T10:00:00+00:00"}],
    }


class OutlookTest(unittest.TestCase):
    def test_rising_flu_with_agreeing_signals(self):
        mi = outlook.build(news(), NOW)["states"]["Michigan"]
        flu = mi["resp"][0]
        self.assertEqual((flu["virus"], flu["outlook"], flu["confidence"]), ("Flu", "rise", "High"))
        self.assertTrue(any("Wastewater" in w for w in flu["why"]))

    def test_peak_when_wastewater_falls_but_er_rises(self):
        flu = outlook.build(news("falling", "rising"), NOW)["states"]["Michigan"]["resp"][0]
        self.assertEqual(flu["outlook"], "peak")

    def test_spread_and_disruption(self):
        mi = outlook.build(news(), NOW)["states"]["Michigan"]
        diseases = [(s["disease"], s["chance"]) for s in mi["spread"]]
        self.assertIn(("Measles", "Elevated"), diseases)  # two neighbouring states and 12 new reports
        self.assertNotIn("COVID-19", [d for d, _ in diseases])  # covered by the respiratory outlook
        self.assertEqual(mi["disrupt"][0]["type"], "Weather")

    def test_track_record(self):
        o = outlook.build(news(), NOW)
        snap = outlook.snapshot(o, NOW)
        old = {"date": "2026-11-26", "resp": {k: ["rise", v[1] / 1.5] for k, v in snap["resp"].items()}}
        tr = outlook.track_record([old, snap], NOW)
        self.assertEqual((tr["checked"], tr["right"]), (1, 1))


if __name__ == "__main__":
    unittest.main()

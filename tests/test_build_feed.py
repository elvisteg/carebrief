import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_feed  # noqa: E402

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)


def test_feed_tables(tmp_path):
    news = {"generated_at": "2026-12-23T11:50:00+00:00",
            "wastewater": {"states": {"Ohio": {"Influenza": {"level": "High", "trend": "rising", "sites": 9, "week_end": "2026-12-13"}}}, "national": {}},
            "clinical": {"states": {"Ohio": {"er": {"Influenza": {"level": "Moderate", "trend": "rising", "pct": 3.1}}, "hosp": {"Influenza": {"admissions": 410, "change_pct": 51}}}}, "national": {}},
            "items": [
                {"id": "a", "category": "Alerts", "kind": "Recall", "country": "United States", "official": True, "title": "Recall", "summary": "Agency text", "states": ["Ohio"], "published": "2026-12-23T10:00:00+00:00", "topic": "Food"},
                {"id": "b", "category": "Alerts", "kind": "Outbreak notice", "country": "United States", "official": False, "also": [{}], "title": "News", "summary": "Publisher text", "states": ["Ohio"], "published": "2026-12-20T10:00:00+00:00", "topic": "Norovirus"},
                {"id": "c", "category": "Alerts", "kind": "Recall", "country": "Canada", "title": "Not US", "published": "2026-12-23T10:00:00+00:00"},
                {"id": "d", "category": "News", "country": "United States", "states": ["Ohio"], "topic": "Norovirus", "published": "2026-12-14T10:00:00+00:00"}],
            "events": [{"disease": "Measles", "country": "United States", "states": ["Ohio"], "figures": {"cases": 80, "source": "CDC"}}, {"disease": "Ebola", "country": "Uganda"}],
            "shortages": {"drugs": [{"name": "Amoxicillin", "avail": "Limited", "for": "Infectious disease"}]}}
    (tmp_path / "news.json").write_text(json.dumps(news))
    (tmp_path / "outlook.json").write_text(json.dumps({"states": {"Ohio": {"resp": [{"key": "Influenza", "outlook": "rise", "confidence": "High"}]}}}))
    (tmp_path / "local").mkdir()
    (tmp_path / "local" / "OH.json").write_text(json.dumps({"state": "Ohio", "counties": {"Franklin County": {"fips": "39049", "er": {"Influenza": {"level": "High", "trend": "rising"}}}, "Adams County": {"fips": "39001"}}}))
    f = build_feed.build(tmp_path, NOW)
    ohio = next(r for r in f["illness"] if r["state"] == "Ohio" and r["geo"] == "state")
    assert ohio["wastewater_level"] == "High" and ohio["er_pct_visits"] == 3.1 and ohio["hosp_change_pct"] == 51 and ohio["outlook_2wk"] == "rising"
    assert [r["county"] for r in f["illness"] if r["geo"] == "county"] == ["Franklin County"]
    assert [a["id"] for a in f["alerts"]] == ["a", "b"]  # US only, newest first
    assert f["alerts"][0]["confirmation"] == "Official" and f["alerts"][0]["summary"] == "Agency text"
    assert f["alerts"][1]["confirmation"] == "Corroborated" and f["alerts"][1]["summary"] is None  # no publisher text
    sig = {(x["category"], x["topic"]): x for x in f["signals"] if x["state"] == "Ohio"}
    assert sig[("Alerts", "Norovirus")]["reports_7d"] == 1 and sig[("Alerts", "Norovirus")]["trend"] == "new"
    assert sig[("News", "Norovirus")]["reports_prev_7d"] == 1 and sig[("News", "Norovirus")]["reports_7d"] == 0
    assert [o["disease"] for o in f["outbreaks"]] == ["Measles"] and f["shortages"][0]["drug"] == "Amoxicillin"

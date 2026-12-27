from datetime import datetime, timedelta, timezone

import ewtrack

T0 = datetime(2027, 1, 5, 12, 0, tzinfo=timezone.utc)


def w(key, tier="Watch", score=50, conf="Reported by 4 independent news outlets", **kw):
    kind, subject, state = key.split("|")
    return {"key": key, "kind": kind, "subject": subject, "state": state, "tier": tier, "score": score, "confidence": conf, **kw}


def run(ledger, ws, t):
    ewtrack.update(ledger, ws, t)


def test_lead_time_and_confirmation():
    L = {}
    a = "outbreak|measles|TX"
    run(L, [w(a)], T0)                                                       # news first
    run(L, [w(a, score=60)], T0 + timedelta(hours=10))
    run(L, [w(a, "Warning", 85, "Confirmed by Texas DSHS", source="Texas DSHS")], T0 + timedelta(hours=30))
    e = L["entries"][a]
    assert e["first_official"] and e["official_source"] == "Texas DSHS" and e["peak"] == 85 and e["first_warning"]
    s = ewtrack.summary(L, T0 + timedelta(hours=31))
    assert s["early_signals"]["confirmed_later"] == 1
    assert s["early_signals"]["median_lead_hours"] == 30.0
    assert s["watch_to_warning_median_hours"] == 30.0


def test_unconfirmed_signal_counts_after_it_ends():
    L = {}
    b = "hazard|chemical spill|OH"
    run(L, [w(b)], T0)
    s = ewtrack.summary(L, T0 + timedelta(hours=2))
    assert s["early_signals"]["still_open"] == 1 and s["early_signals"]["confirmed_rate"] is None
    s = ewtrack.summary(L, T0 + timedelta(hours=30))
    assert s["early_signals"]["not_confirmed"] == 1 and s["early_signals"]["confirmed_rate"] == 0.0


def test_official_from_start_is_not_an_early_signal_and_weather_onset():
    L = {}
    c = "weather|winter storm|MN"
    on = (T0 + timedelta(hours=18)).isoformat()
    run(L, [w(c, conf="Official watch from NWS", onset=on)], T0)
    s = ewtrack.summary(L, T0 + timedelta(hours=1))
    assert s["early_signals"] == {"confirmed_later": 0, "not_confirmed": 0, "still_open": 0, "confirmed_rate": None,
                                  "median_lead_hours": None, "lead_hours_p25_p75": None}
    assert s["weather_median_hours_before_onset"] == 18.0


def test_signal_that_returns_starts_a_new_episode():
    L = {}
    d = "outbreak|norovirus|WA"
    run(L, [w(d)], T0)
    run(L, [w(d)], T0 + timedelta(days=3))
    assert len(L["entries"]) == 2 and d in L["entries"]


def test_record_writes_file(tmp_path):
    p = str(tmp_path / "ledger.json")
    ch, s = ewtrack.record(p, [w("outbreak|e. coli|CA")], T0)
    assert ch and s["signals"] == 1
    assert ewtrack.load(p)["entries"]["outbreak|e. coli|CA"]["runs"] == 1

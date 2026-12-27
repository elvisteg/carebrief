"""Early-warning track record: when Sanivius warned, and what happened next.

Every update run (every 30 minutes) records each early warning in a ledger keyed by kind|subject|state:
when it was first seen, when it first reached Watch and Warning, its peak score, and when it first had
official confirmation (an agency warning or confirmation, not news reports or lab signals).

From that ledger, summary() works out the numbers we can honestly publish later:
  * lead time: how long before official confirmation Sanivius first flagged a signal that started from news
    or lab data (median, in days and hours), and how many such signals were later confirmed;
  * weather: how many hours before onset the warning first appeared;
  * escalation: how long Watches took to become Warnings.
A signal that disappears for more than 24 hours without official confirmation counts as not confirmed.

The ledger lives in .cache/warning_ledger.json and is saved to the repo's `history` branch with the other
history files, so it survives between runs. Nothing about users is in it: only public warnings.
"""
import json
import os
import statistics
from datetime import datetime, timedelta, timezone

ENDED_AFTER = timedelta(hours=24)
KEEP = timedelta(days=400)


def _official(w):
    c = (w.get("confidence") or "")
    return c.startswith("Official") or c.startswith("Confirmed by")


def _t(s):
    return datetime.fromisoformat(s) if s else None


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"since": None, "entries": {}}


def update(ledger, warnings, now):
    """Fold this run's warnings into the ledger. Returns True if anything changed."""
    iso = now.isoformat(timespec="minutes")
    if not ledger.get("since"):
        ledger["since"] = iso
    E = ledger.setdefault("entries", {})
    changed = False
    for w in warnings:
        k = w.get("key")
        if not k:
            continue
        e = E.get(k)
        ended = e and _t(e["last_seen"]) and now - _t(e["last_seen"]) > ENDED_AFTER
        if not e or ended:  # new signal (an old one that ended starts a fresh episode under a dated key)
            if ended:
                E[k + "@" + e["first_seen"][:10]] = E.pop(k)
            e = E[k] = {"kind": w.get("kind"), "subject": w.get("subject"), "state": w.get("state"), "title": w.get("title", ""),
                        "first_seen": iso, "first_tier": w.get("tier"), "first_confidence": w.get("confidence", ""),
                        "peak": 0, "runs": 0}
            changed = True
        e["last_seen"] = iso
        e["runs"] += 1
        if w.get("score", 0) > e["peak"]:
            e["peak"] = w["score"]
        if w.get("tier") == "Warning" and not e.get("first_warning"):
            e["first_warning"] = iso
            changed = True
        if _official(w) and not e.get("first_official"):
            e["first_official"] = iso
            e["official_source"] = w.get("source") or w.get("confidence", "")
            changed = True
        if w.get("onset") and not e.get("onset"):
            e["onset"] = w["onset"]
    for k in [k for k, e in E.items() if now - _t(e["last_seen"]) > KEEP]:
        del E[k]
        changed = True
    return changed or bool(warnings)


def _early(E, now):
    """Signals that started from news or lab data: how many officials later confirmed, and how far ahead we were."""
    lead, confirmed, unconfirmed, open_ = [], 0, 0, 0
    for e in E:
        if e["first_confidence"].startswith(("Official", "Confirmed")):
            continue
        if e.get("first_official"):
            confirmed += 1
            lead.append((_t(e["first_official"]) - _t(e["first_seen"])).total_seconds() / 3600)
        elif now - _t(e["last_seen"]) > ENDED_AFTER:
            unconfirmed += 1
        else:
            open_ += 1
    decided = confirmed + unconfirmed
    return {"confirmed_later": confirmed, "not_confirmed": unconfirmed, "still_open": open_,
            "confirmed_rate": round(confirmed / decided, 2) if decided else None, "median_lead_hours": _med(lead),
            "lead_hours_p25_p75": [round(x, 1) for x in statistics.quantiles(lead, n=4)[::2]] if len(lead) >= 4 else None}


def _med(xs):
    return round(statistics.median(xs), 1) if xs else None


def summary(ledger, now):
    E = list((ledger.get("entries") or {}).values())
    onset_h, escal_h = [], []
    for e in E:
        fs = _t(e["first_seen"])
        if e.get("onset"):
            try:
                on = datetime.fromisoformat(e["onset"].replace("Z", "+00:00"))
                if on.tzinfo is None:
                    on = on.replace(tzinfo=timezone.utc)
                if on > fs:
                    onset_h.append((on - fs).total_seconds() / 3600)
            except ValueError:
                pass
        if e["first_tier"] == "Watch" and e.get("first_warning"):
            escal_h.append((_t(e["first_warning"]) - fs).total_seconds() / 3600)
    return {"updated": now.isoformat(timespec="minutes"), "since": ledger.get("since"), "signals": len(E),
            "by_kind": {k: sum(1 for e in E if e["kind"] == k) for k in sorted({e["kind"] for e in E})},
            "early_signals": _early([e for e in E if e["kind"] != "wastewater"], now),   # news-based: the number to publish
            "wastewater_signals": _early([e for e in E if e["kind"] == "wastewater"], now),  # lab signals, never pushed
            "weather_median_hours_before_onset": _med(onset_h), "watch_to_warning_median_hours": _med(escal_h)}


def record(path, warnings, now):
    ledger = load(path)
    changed = update(ledger, warnings, now)
    if changed:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(ledger, f, separators=(",", ":"))
        os.replace(tmp, path)
    return changed, summary(ledger, now)


if __name__ == "__main__":  # python ewtrack.py  → print the track record so far
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else ".cache/warning_ledger.json"
    print(json.dumps(summary(load(p), datetime.now(timezone.utc)), indent=2))

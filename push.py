"""Send phone notifications (OneSignal web push) for the few alerts worth interrupting someone for.

Run after each update. Phones are tagged with state (postal code), area (county key "TX|Harris County")
and city ("TX|Houston") by the site. What gets sent:
  * area:     any alert that names the subscriber's county or city (high or low risk)
  * state:    high-risk alerts in the subscriber's state, and threats newly Confirmed or Corroborated there
  * national: official high-risk recalls and FDA shortages that leave products unavailable (everyone)
Caps keep it to "a few a week": at most 3 per state and 2 national per day, and only items from the
last 3 hours, so a restart never floods phones with old news.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.onesignal.com/notifications"
SITE = "https://sanivius.com/"
STATE_CAP, NATIONAL_CAP, AREA_CAP = 3, 2, 4
FRESH_HOURS = 3
FOODDRUG = {"Food", "Drugs and medical devices", "Cosmetics and personal care"}
STATE_KINDS = {"Public safety", "Care access", "Natural hazard", "Major event", "Provider safety", "Social risk"}


def fresh(ts, now, hours=FRESH_HOURS):
    try:
        return datetime.fromisoformat(ts) >= now - timedelta(hours=hours)
    except (TypeError, ValueError):
        return False


def short(t, n=110):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + "…"


def place(i):
    """Plain place name for a title: the one county or city named, else the one state, else blank."""
    names = [c.split("|")[1] for c in (i.get("counties") or []) + (i.get("cities") or []) if "|" in c]
    if len(names) == 1:
        return names[0]
    st = i.get("states") or []
    return st[0] if len(st) == 1 else ""


def body(i):
    """What happened, then who reported it, so the lock screen says how sure it is."""
    who = "Official notice" if i.get("official") else ("Reported by %d news outlets" % i["coverage"] if (i.get("coverage") or 1) > 1 else "")
    return short(i["title"] + (". " + who if who else ""), 150)


def plan(news, now, postal):
    """List of notifications to send: dicts with key, scope ('area'|'state'|'national'), target, title, body, url."""
    out = []
    for i in news.get("items", []):
        if i.get("category") != "Alerts" or not fresh(i.get("published"), now) or i.get("status") == "Resolved":
            continue
        kind, high = i.get("kind"), i.get("risk") == "High"
        url = SITE + "#item=" + i["id"]
        head = {"Public safety": "Safety alert", "Care access": "Care access alert", "Natural hazard": "Weather and hazards", "Major event": "Major event",
                "Provider safety": "Care provider alert", "Recall": "Recall", "Social risk": "Community risk alert"}.get(kind, "Health alert")
        if (i.get("counties") or i.get("cities")) and kind in STATE_KINDS and not i.get("social") and (high or kind in ("Care access", "Major event")):
            out.append({"key": "a:" + i["id"], "scope": "area", "target": {"counties": i.get("counties") or [], "cities": i.get("cities") or []},
                        "title": ("⚠ " if high else "") + head + (" in " + place(i) if place(i) else " near your family"), "body": body(i), "url": url, "high": high})
        elif high and kind in STATE_KINDS - {"Natural hazard"} and i.get("states") and not i.get("social"):  # weather goes by county only
            for st in i["states"][:3]:
                code = postal.get(st)
                if code:
                    out.append({"key": f"s:{code}:{i['id']}", "scope": "state", "target": {"state": code}, "title": f"⚠ {head} in {st}",
                                "body": body(i), "url": url, "high": True})
        elif kind == "Recall" and i.get("official") and high and (i.get("topic") not in FOODDRUG or i.get("advisory")):
            out.append({"key": "n:" + i["id"], "scope": "national", "target": {}, "title": "⚠ Recall: " + (i.get("advisory") or "serious risk"),
                        "body": body(i), "url": url, "high": True})
        elif kind == "Recall" and i.get("official") and i.get("topic") in FOODDRUG and re.search(r"\b(death|died|salmonella|listeria|e\. ?coli|botulism)\b", i["title"], re.I):
            out.append({"key": "n:" + i["id"], "scope": "national", "target": {}, "title": "⚠ Food or drug recall", "body": body(i), "url": url, "high": True})
        elif kind == "Care access" and i.get("official") and high:
            out.append({"key": "n:" + i["id"], "scope": "national", "target": {}, "title": "Drug shortage", "body": body(i), "url": url, "high": True})
        # Outside the US: high-risk alerts and official outbreak notices go to phones set to that country.
        abroad = [c for c in (i.get("countries") or [i.get("country")]) if c and c not in ("United States", "Global")]
        if abroad and not i.get("social") and (high or (i.get("official") and kind == "Outbreak notice")):
            for c in abroad[:2]:
                out.append({"key": f"c:{c}:{i['id']}", "scope": "country", "target": {"country": c}, "title": ("⚠ " if high else "") + f"{head} in {c}",
                            "body": body(i), "url": url, "high": high})
    for e in news.get("events", []):
        c = e.get("country")
        if c and c not in ("United States", "Global") and e.get("level") in ("Confirmed", "Corroborated") and fresh(e.get("first_seen"), now):
            out.append({"key": f"ce:{c}:{e['id']}", "scope": "country", "target": {"country": c}, "title": f"⚠ {e['disease']} in {c}",
                        "body": short(("Confirmed by health officials. " if e['level'] == "Confirmed" else "Reported by several sources. ") + e.get('why', '')), "url": SITE + "?from=push#event=" + e["id"], "high": True})
            continue
        if e.get("country") != "United States" or e.get("level") not in ("Confirmed", "Corroborated") or not fresh(e.get("first_seen"), now):
            continue
        for st in (e.get("states") or [])[:3]:
            code = postal.get(st)
            if code:
                out.append({"key": f"e:{code}:{e['id']}", "scope": "state", "target": {"state": code}, "title": f"⚠ {e['disease']} in {st}",
                            "body": short(("Confirmed by health officials. " if e['level'] == "Confirmed" else "Reported by several sources. ") + e.get('why', '')), "url": SITE + "?from=push#event=" + e["id"], "high": True})
    return out


def filters(n):
    t = n["target"]
    if n["scope"] == "national":
        return [{"field": "tag", "key": "country", "relation": "not_exists"}]  # everyone in the US (phones set to another country have a country tag)
    if n["scope"] == "country":
        return [{"field": "tag", "key": "country", "relation": "=", "value": t["country"]}]
    if n["scope"] == "state":
        return [{"field": "tag", "key": "state", "relation": "=", "value": t["state"]}]
    f = []
    for c in t.get("counties", [])[:4]:
        f += ([{"operator": "OR"}] if f else []) + [{"field": "tag", "key": "area", "relation": "=", "value": c}]
    for c in t.get("cities", [])[:3]:
        f += ([{"operator": "OR"}] if f else []) + [{"field": "tag", "key": "city", "relation": "=", "value": c}]
    return f


def send(app_id, key, n):
    body = {"app_id": app_id, "target_channel": "push", "headings": {"en": n["title"]}, "contents": {"en": n["body"]},
            "web_url": n["url"], "chrome_web_icon": SITE + "icons/icon-192.png", "web_push_topic": n["key"][:60],
            "ttl": 6 * 3600, "idempotency_key": str(__import__("uuid").uuid5(__import__("uuid").NAMESPACE_URL, n["key"]))}
    f = filters(n)
    if f is None:
        body["included_segments"] = ["Total Subscriptions"]
    else:
        body["filters"] = f
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Key " + key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read() or b"{}")
            return r.status, d
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:300]


def plan_outlook(path, now, postal, log):
    """Be aware: one notification a week per state and virus when a rise is predicted with high confidence."""
    try:
        o = json.loads(Path(path).read_text())
    except Exception:  # noqa: BLE001
        return []
    week = now.strftime("%G-W%V")
    weekly = log.setdefault("weekly", {})
    out = []
    for st, s in (o.get("states") or {}).items():
        if st not in postal:
            continue
        for r in s.get("resp") or []:
            if r.get("outlook") == "rise" and r.get("confidence") == "High":
                key = f"aw:{st}:{r['key']}:{week}"
                if key in weekly:
                    continue
                p = ((r.get("model") or {}).get("p") or {}).get("rise")
                out.append({"key": key, "scope": "state", "target": {"state": postal[st]}, "title": f"Heads-up: {r['virus']} likely rising in {st}",
                            "body": short("Next 2 weeks" + (f" · {round(100 * p)}% chance" if p else "") + ". " + r.get("action", "").split(". ")[0].rstrip(".") + "."),
                            "url": SITE + "?from=push#aware", "high": False, "weekly": True})
    return out


def main():
    app_id, key = os.environ.get("ONESIGNAL_APP_ID", "").strip(), os.environ.get("ONESIGNAL_API_KEY", "").strip()
    if not (app_id and key):
        print("PUSH: not configured (ONESIGNAL_APP_ID / ONESIGNAL_API_KEY missing); skipping")
        return
    try:  # subscriber count, for the log
        req = urllib.request.Request(f"https://api.onesignal.com/apps/{app_id}", headers={"Authorization": "Key " + key, "Accept": "application/json"})
        info = json.loads(urllib.request.urlopen(req, timeout=20).read())
        print(f"PUSH subscribers: {info.get('messageable_players', info.get('players'))} reachable of {info.get('players')} total")
    except Exception as exc:  # noqa: BLE001
        print(f"PUSH subscribers: unknown ({str(exc)[:60]})")
    here = Path(__file__).parent
    news = json.loads((here / "site" / "news.json").read_text())
    import local  # state name -> postal code
    postal = dict(local.CODE)
    now = datetime.now(timezone.utc)
    log_path = here / ".cache" / "push_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else {"sent": {}, "days": {}}
    day = now.strftime("%Y-%m-%d")
    counts = log["days"].setdefault(day, {})
    log["days"] = {d: v for d, v in log["days"].items() if d >= (now - timedelta(days=3)).strftime("%Y-%m-%d")}
    log["sent"] = {k: v for k, v in log["sent"].items() if v >= (now - timedelta(days=4)).isoformat()}
    log["weekly"] = {k: v for k, v in log.get("weekly", {}).items() if v >= (now - timedelta(days=10)).isoformat()}
    todo = sorted(plan(news, now, postal) + plan_outlook(here / "site" / "outlook.json", now, postal, log),
                  key=lambda n: (not n["high"], {"area": 0, "state": 1, "country": 1, "national": 2}[n["scope"]]))
    sent, said = 0, []

    def words(t):
        return {w for w in re.findall(r"[a-z]{4,}", t.lower())}
    for n in todo:
        w = words(n["body"])
        if any(json.dumps(n["target"]) == tgt and len(w & ow) >= 3 for tgt, ow in said):
            continue  # the same story from another outlet
        base = n["key"].split(":")[-1]
        if n["key"] in log["sent"] or base in log["sent"]:
            continue
        bucket = "national" if n["scope"] == "national" else ("country:" + n["target"]["country"]) if n["scope"] == "country" else (n["target"].get("state") or "area:" + ",".join(n["target"].get("counties", [])[:1]))
        cap = NATIONAL_CAP if n["scope"] == "national" else STATE_CAP if n["scope"] in ("state", "country") else AREA_CAP
        if counts.get(bucket, 0) >= cap:
            continue
        st, d = send(app_id, key, n)
        print(f"PUSH {n['scope']:8} {bucket:22} HTTP {st}: {n['title']} | {n['body'][:80]}" + ("" if st < 300 else f" | {d}"))
        if st < 300:
            log["sent"][n["key"]] = now.isoformat()
            if n.get("weekly"):
                log.setdefault("weekly", {})[n["key"]] = now.isoformat()
            counts[bucket] = counts.get(bucket, 0) + 1
            sent += 1
            said.append((json.dumps(n["target"]), w))
    log_path.parent.mkdir(exist_ok=True)
    log_path.write_text(json.dumps(log))
    print(f"PUSH: {sent} sent, {len(todo)} candidates")


if __name__ == "__main__":
    sys.exit(main())

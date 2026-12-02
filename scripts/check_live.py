"""Check the live site: is news.json fresh, and did most feeds work? Prints PROBLEM lines; exit 0 always."""
import json
import sys
import urllib.request
from datetime import datetime, timezone

URL = "https://sanivius.com/news.json"
MAX_AGE_HOURS = 2.5
MAX_FAILED_SHARE = 0.4


def main():
    problems = []
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "Sanivius health check", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read())
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(d["generated_at"])).total_seconds() / 3600
        h = d.get("health") or {}
        print(f"age {age:.1f} h, feeds {h.get('feeds')}, failed {h.get('failed')}, run {h.get('seconds')} s, items {len(d.get('items', []))}")
        if age > MAX_AGE_HOURS:
            problems.append(f"The data is {age:.1f} hours old (last update {d['generated_at']}). Updates may be failing.")
        if h.get("feeds") and h.get("failed", 0) / h["feeds"] > MAX_FAILED_SHARE:
            problems.append(f"{h['failed']} of {h['feeds']} sources failed in the last update.")
        if h.get("seconds", 0) > 15 * 60:
            problems.append(f"The last update took {h['seconds'] // 60} minutes (limit 25).")
        if len(d.get("items", [])) < 50:
            problems.append(f"Only {len(d.get('items', []))} stories are on the site.")
    except Exception as e:  # noqa: BLE001
        problems.append(f"Could not load {URL}: {e}")
    for p in problems:
        print("PROBLEM " + p)
    with open(sys.argv[1] if len(sys.argv) > 1 else "/dev/null", "w") as f:
        f.write("\n".join(problems))


if __name__ == "__main__":
    main()

"""Check that every link in data/guidance.json and data/state_health.json still opens. Run from the "Probe feeds" workflow.
A 403 or reset from a state site usually means it blocks automated requests, not that the page is gone."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from fetch_news import fetch_feed  # noqa: E402

guidance = json.loads((root / "data" / "guidance.json").read_text())
urls = sorted({l["url"] for g in guidance["diseases"].values() for l in g.get("links", [])})
urls += sorted(json.loads((root / "data" / "state_health.json").read_text()).values())
bad = 0
for u in urls:
    try:
        status = fetch_feed(u)[0]
    except Exception as exc:  # noqa: BLE001
        status = f"ERR {str(exc)[:60]}"
    ok = status == 200
    bad += not ok
    print(f"{'OK  ' if ok else 'CHECK'} {status}  {u}")
print(f"\n{len(urls) - bad} of {len(urls)} links open")

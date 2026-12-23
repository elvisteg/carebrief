"""Uploads the feed built by build_feed.py to the private store behind the Sanivius Data server:
"latest" every run, and "day:YYYY-MM-DD" (the history, kept for good). Uses the Cloudflare API directly;
the token comes from the environment and is never printed."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://api.cloudflare.com/client/v4/accounts/{acct}/storage/kv/namespaces"
TITLE = "sanivius-data-feed"


def _call(url, token, data=None, method="GET", ctype="application/json"):
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": "Bearer " + token, "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def main(path):
    token, acct = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not acct:
        print("Feed upload: Cloudflare secrets missing, skipped"); return 0
    base = API.format(acct=acct)
    try:
        ns = _call(base + "?per_page=100", token).get("result") or []
        nid = next((n["id"] for n in ns if n.get("title") == TITLE), None)
        if not nid:
            print("Feed upload: storage not created yet (run the 'Deploy Sanivius Data' workflow once)"); return 0
        body = open(path, "rb").read()
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for key in ("latest", "day:" + day):
            _call(f"{base}/{nid}/values/{key}", token, data=body, method="PUT", ctype="text/plain")
        print(f"Feed upload: latest and day:{day} saved ({len(body) // 1024} KB)")
    except Exception as exc:  # noqa: BLE001
        print(f"Feed upload: failed ({type(exc).__name__})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/feed/latest.json"))

"""Check every official link in site/guidance.json. Prints broken ones; exit 1 if any fail.
Run in CI (the sandbox can't reach these sites): python3 scripts/check_guidance_links.py site/guidance.json"""
import json, sys, urllib.request
items = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "site/guidance.json"))["items"]
bad = 0
for g in items:
    req = urllib.request.Request(g["url"], headers={"User-Agent": "Mozilla/5.0 (Sanivius link check)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            code, final = r.status, r.geturl()
    except urllib.error.HTTPError as e:
        code, final = e.code, g["url"]
    except Exception as e:
        code, final = type(e).__name__, g["url"]
    ok = code == 200
    bad += not ok
    print(("ok  " if ok else "BAD ") + f"{g['id']:14} {code} {g['url']}" + (f" -> {final}" if final != g["url"] else ""))
print(f"{len(items) - bad}/{len(items)} links ok")
sys.exit(1 if bad else 0)

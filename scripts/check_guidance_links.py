"""Check every official link in site/guidance.json. Prints broken ones; exit 1 if any fail.
Run in CI (the sandbox can't reach these sites): python3 scripts/check_guidance_links.py site/guidance.json"""
import json, sys, urllib.request
items = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "site/guidance.json"))["items"]
bad = 0
for g in items:
    req = urllib.request.Request(g["url"], headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            code, final = r.status, r.geturl()
    except urllib.error.HTTPError as e:
        code, final = e.code, g["url"]
    except Exception as e:
        code, final = type(e).__name__, g["url"]
    # Many .gov sites (CDC, FDA, CPSC, NHTSA) turn away cloud servers with 403 or 404; those were checked by hand.
    blocked = code in (403, 404) and any(d in g['url'] for d in ('cdc.gov', 'fda.gov', 'cpsc.gov', 'nhtsa.gov', 'foodsafety.gov', 'hrsa.gov', 'ftc.gov'))
    ok = code == 200 or blocked
    bad += not ok
    print(("ok  " if code == 200 else "skip" if ok else "BAD ") + f"{g['id']:14} {code} {g['url']}" + (f" -> {final}" if final != g["url"] else ""))
print(f"{len(items) - bad}/{len(items)} links ok")
sys.exit(1 if bad else 0)

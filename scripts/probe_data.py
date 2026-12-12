"""Confirm no OneSignal REST key is published in the live pages (prints only what kind of value is there)."""
import re, urllib.request
for path in ("", "states/texas/"):
    req = urllib.request.Request("https://sanivius.com/" + path + "?nocache=1", headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    h = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"pushAppId: '([^']*)'", h)
    v = m.group(1) if m else None
    kind = "empty" if v == "" else "uuid app id" if v and re.fullmatch(r"[0-9a-f-]{36}", v, re.I) else f"OTHER ({len(v)} chars)" if v else "not found"
    print(f"## /{path}: pushAppId is {kind}; contains os_v2: {'os_v2' in h}")

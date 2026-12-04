"""Probe the Brevo sign-up form: which fields does it have?"""
import re, urllib.request
URL = "https://1455584c.sibforms.com/serve/MUIFACVxjXG45_91WR2JXLPOoMBMpkuaxxsrr41_E27s9yA_nkxA2EJNw4brin33v4hQFt7XimU8eZ9drN3M3Mvh0BB3QYdFZcFbgZcL-UglYnAA-NY-jZV9aM6psmX15AhFrMXmkZ2AXD8NLri-EGJxeHG9P737vXpuzy1mIIPoWrIegdl1n193u0ZHnFopnvQkcSEn9W5ipFSxTw=="
req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=40) as r:
    h = r.read().decode("utf-8", "replace")
print("## status", r.status, len(h))
print("## names", sorted(set(re.findall(r'name="([^"]+)"', h))))
print("## title", re.findall(r"<title>(.*?)</title>", h)[:1])
print("## captcha", "recaptcha" in h.lower() or "g-recaptcha" in h.lower(), "hcaptcha" in h.lower())
print("## unsubscribe-ish", bool(re.search(r"unsubscri", h, re.I)))
for m in re.findall(r'<label[^>]*>(.*?)</label>', h, re.S)[:12]:
    print("## label", re.sub(r"<[^>]+>|\s+", " ", m).strip()[:80])
print("## action", re.findall(r'action="([^"]+)"', h)[:2])

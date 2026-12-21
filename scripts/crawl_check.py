"""How a search engine sees sanivius.com: robots.txt, sitemap, status codes, redirects, noindex, canonicals,
titles, and how much text is in the HTML before any JavaScript runs."""
import re, urllib.request, urllib.error, urllib.parse, json
from html.parser import HTMLParser

BASE = "https://sanivius.com/"
GOOGLEBOT = "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
issues, ok = [], []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


def fetch(url, follow=True, ua=GOOGLEBOT):
    op = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        r = op.open(req, timeout=30)
        return r.status, r.headers, r.read(), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read() if e.fp else b"", url
    except Exception as e:  # TLS or connection failure
        return 0, None, str(getattr(e, "reason", e)).encode(), url


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta = {}; self.canon = ""; self.title = ""; self.h1 = []; self._in = None; self.text = []; self.links = []; self.skip = 0
    def handle_starttag(self, t, a):
        a = dict(a)
        if t in ("script", "style", "noscript", "template"): self.skip += 1
        if t == "meta" and a.get("name"): self.meta[a["name"].lower()] = a.get("content", "")
        if t == "link" and a.get("rel") == "canonical": self.canon = a.get("href", "")
        if t in ("title", "h1"): self._in = t
        if t == "a" and a.get("href"): self.links.append(a["href"])
    def handle_endtag(self, t):
        if t in ("script", "style", "noscript", "template"): self.skip = max(0, self.skip - 1)
        if t == self._in: self._in = None
    def handle_data(self, d):
        if self._in == "title": self.title += d
        if self._in == "h1": self.h1.append(d.strip())
        if not self.skip and d.strip(): self.text.append(d.strip())


# robots.txt
s, h, body, _ = fetch(BASE + "robots.txt")
rob = body.decode("utf-8", "replace")
print("---- robots.txt ----\n" + rob.strip() + "\n--------------------")
if s != 200: issues.append(f"robots.txt returns {s}")
blocked = [l for l in rob.splitlines() if re.match(r"(?i)disallow:\s*/\s*$", l.strip())]
(issues.append if blocked else ok.append)("robots.txt blocks the whole site" if blocked else "robots.txt allows crawling")
sm = re.findall(r"(?im)^sitemap:\s*(\S+)", rob)
(ok.append if sm else issues.append)(f"robots.txt points to {sm}" if sm else "robots.txt has no Sitemap line")

# sitemap
s, h, body, _ = fetch(BASE + "sitemap.xml")
urls = re.findall(r"<loc>([^<]+)</loc>", body.decode())
lastmods = re.findall(r"<lastmod>([^<]+)</lastmod>", body.decode())
ok.append(f"sitemap.xml: HTTP {s}, {len(urls)} pages, content type {h.get('Content-Type')}, newest lastmod {max(lastmods) if lastmods else 'none'}")

# redirects and duplicates
for u in ("http://sanivius.com/", "https://www.sanivius.com/", "http://www.sanivius.com/", BASE + "index.html"):
    s, h, rb, _ = fetch(u, follow=False)
    loc = h.get("Location", "") if h else ""
    print(f"redirect check {u} -> {s} {loc}")
    if s == 0:
        issues.append(f"{u} fails to connect: {rb.decode('utf-8', 'replace')[:140]}"); continue
    if u.endswith("index.html"):
        continue
    if s in (301, 308) and loc.rstrip("/").replace("www.", "") in ("https://sanivius.com",): ok.append(f"{u} permanently redirects to {loc}")
    elif s in (301, 302, 307, 308): (ok if loc.startswith("https://sanivius.com") else issues).append(f"{u} redirects ({s}) to {loc}")
    else: issues.append(f"{u} answers {s} instead of redirecting to https://sanivius.com/")

# 404 page
s, _, _, _ = fetch(BASE + "this-page-does-not-exist-123")
(ok.append if s == 404 else issues.append)(f"a missing page returns HTTP {s}" + ("" if s == 404 else " (should be 404)"))

# every sitemap page as Googlebot, no JavaScript
titles, thin = {}, []
for u in urls:
    s, h, body, final = fetch(u)
    p = Page(); p.feed(body.decode("utf-8", "replace"))
    words = len(" ".join(p.text).split())
    xr = (h.get("X-Robots-Tag") or "") if h else ""
    rob_meta = p.meta.get("robots", "")
    t = re.sub(r"\s+", " ", p.title).strip()
    titles.setdefault(t, []).append(u)
    probs = []
    if s != 200: probs.append(f"HTTP {s}")
    if final.rstrip("/") != u.rstrip("/"): probs.append(f"redirects to {final}")
    if "noindex" in (xr + rob_meta).lower(): probs.append("noindex")
    if p.canon and p.canon.rstrip("/") != u.rstrip("/"): probs.append(f"canonical points elsewhere: {p.canon}")
    if not p.canon: probs.append("no canonical")
    if not t: probs.append("no title")
    if not p.meta.get("description"): probs.append("no description")
    if len([x for x in p.h1 if x]) != 1: probs.append(f"{len([x for x in p.h1 if x])} h1")
    if words < 150: thin.append(f"{u.replace(BASE, '/')} ({words} words)")
    if probs: issues.append(f"{u}: " + "; ".join(probs))
    if u == BASE:
        print(f"HOME as Googlebot sees it (no JavaScript): {words} words, title '{t}', h1 {p.h1[:1]}, {len(p.links)} links")
        print("   first text:", " ".join(p.text)[:400])
dups = {t: us for t, us in titles.items() if len(us) > 1}
(issues.append if dups else ok.append)(f"duplicate titles: {list(dups.items())[:3]}" if dups else f"all {len(titles)} titles unique")
(issues.append if thin else ok.append)(f"thin pages before JavaScript: {thin}" if thin else "every page has real text in its HTML (no JavaScript needed)")

# AI and other crawlers named in robots.txt
for bot in ("Googlebot", "Bingbot", "GPTBot", "ClaudeBot", "PerplexityBot", "CCBot"):
    rule = re.search(rf"(?is)user-agent:\s*{bot}\s*\n((?:(?!user-agent).)*)", rob)
    print(f"robots rule for {bot}: {rule.group(1).strip().replace(chr(10), ' ') if rule else 'none (follows the * rules)'}")

print("\n==== SUMMARY ====")
print(f"{len(issues)} issues"); [print(" -", i) for i in issues]
print(f"{len(ok)} fine"); [print(" +", o) for o in ok]

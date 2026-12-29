"""Prelaunch audit of the live site: every sitemap page and its links, accessibility (axe) on phone and desktop in light
and dark mode, SEO basics, data freshness and page weight. Prints a report; exits 0 (findings are for people to read)."""
import json, re, sys, time, urllib.request, urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright

BASE = "https://sanivius.com/"
UA = {"User-Agent": "Mozilla/5.0 (Sanivius prelaunch check)"}
AXE = open(sys.argv[1]).read() if len(sys.argv) > 1 else ""
problems, notes = [], []


def P(msg): problems.append(msg); print("PROBLEM", msg)
def N(msg): notes.append(msg); print("ok     ", msg)


def get(url, method="GET", timeout=25):
    req = urllib.request.Request(url, headers=UA, method=method)
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read() if method == "GET" else b""
        return r.status, body, time.time() - t, r.headers


class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.meta = {}; self.title = ""; self._t = False; self.h1 = 0; self.lang = ""
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "html": self.lang = a.get("lang", "")
        if tag == "title": self._t = True
        if tag == "h1": self.h1 += 1
        if tag == "meta" and a.get("name"): self.meta[a["name"]] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical": self.meta["canonical"] = a.get("href", "")
        for k in ("href", "src"):
            v = a.get(k)
            if v and not v.startswith(("mailto:", "tel:", "javascript:", "data:", "#", "sms:")) and tag in ("a", "link", "script", "img", "iframe", "source"):
                self.links.append((tag, v))
    def handle_endtag(self, tag):
        if tag == "title": self._t = False
    def handle_data(self, d):
        if self._t: self.title += d


# ---------- 1. sitemap, pages, links, SEO ----------
st, sm, _, _ = get(BASE + "sitemap.xml")
pages = re.findall(r"<loc>([^<]+)</loc>", sm.decode())
N(f"sitemap.xml lists {len(pages)} pages")
rob = get(BASE + "robots.txt")[1].decode()
if "Disallow: /\n" in rob + "\n" or "sitemap" not in rob.lower(): P("robots.txt blocks crawling or lacks the sitemap line")
else: N("robots.txt allows crawling and points to the sitemap")
internal, external, titles = set(), defaultdict(set), Counter()
slow = []
for url in pages:
    try:
        s, body, dt, h = get(url)
    except Exception as e:
        P(f"page {url}: {e}"); continue
    if dt > 2.5: slow.append(f"{url} {dt:.1f}s")
    p = Links(); p.feed(body.decode("utf-8", "replace"))
    t = re.sub(r"\s+", " ", p.title).strip(); titles[t] += 1
    if not t: P(f"{url}: no <title>")
    if not p.meta.get("description"): P(f"{url}: no meta description")
    elif not (50 <= len(p.meta["description"]) <= 170): notes.append(f"{url}: description is {len(p.meta['description'])} characters")
    if not p.meta.get("canonical"): P(f"{url}: no canonical link")
    if p.h1 != 1: P(f"{url}: {p.h1} <h1> headings (want 1)")
    if not p.lang: P(f"{url}: <html> has no lang")
    for tag, v in p.links:
        full = urllib.parse.urljoin(url, v).split("#")[0]
        if full.startswith(BASE): internal.add(full)
        elif full.startswith("http"): external[full].add(url)
dup = [t for t, n in titles.items() if n > 1]
if dup: P(f"{len(dup)} page titles are used on more than one page, e.g. {dup[:2]}")
else: N(f"all {len(titles)} page titles are unique")
if slow: P(f"slow pages (>2.5s from GitHub): {slow[:5]}")
broken = []
for u in sorted(internal):
    try:
        s = get(u, timeout=20)[0]
        if s >= 400: broken.append(f"{s} {u}")
    except Exception as e:
        broken.append(f"{getattr(e, 'code', 'ERR')} {u}")
if broken: P(f"{len(broken)} broken links on the site: {broken[:10]}")
else: N(f"all {len(internal)} internal links and files load")
ext_bad, ext_unsure = [], []
ROBOT_404 = ('fda.gov', 'ftc.gov')
for u, where in sorted(external.items()):
    try:
        s = get(u, method="HEAD", timeout=15)[0]
    except urllib.error.HTTPError as e:
        s = e.code
        if s in (403, 404, 405, 429, 999):  # many sites refuse robots or HEAD (some answer HEAD with 404); try GET once
            try: s = get(u, timeout=15)[0]
            except urllib.error.HTTPError as e2: s = e2.code
            except Exception: s = 0
    except Exception:
        s = 0
    if s == 404 and any(urllib.parse.urlparse(u).netloc.endswith(d) for d in ROBOT_404):
        ext_unsure.append(u); continue  # these sites answer 404 to robots on cloud servers; the pages load for people
    if s == 404 or s == 410 or (s >= 500) or s == 0: ext_bad.append(f"{s or 'no answer'} {u} (on {sorted(where)[0].replace(BASE, '/')})")
if ext_bad: P(f"{len(ext_bad)} outside links look broken: {ext_bad[:12]}")
for x in ext_bad: print('  outside link:', x)
if ext_unsure: N(f"{len(ext_unsure)} FDA/FTC links couldn’t be checked from GitHub (those sites turn robots away); check a few by hand")
else: N(f"all {len(external)} outside links answer")

# ---------- 2. data freshness ----------
now = datetime.now(timezone.utc)
for f, key in (("news.json", "generated_at"), ("widget.json", "generated_at"), ("grades.json", "updated"), ("outlook.json", "generated_at")):
    try:
        d = json.loads(get(BASE + f)[1])
        ts = d.get(key) or d.get("updated") or d.get("generated")
        age = (now - datetime.fromisoformat(str(ts).replace("Z", "+00:00"))).total_seconds() / 3600
        (P if age > 2 else N)(f"{f} updated {age:.1f} hours ago")
    except Exception as e:
        P(f"{f}: could not read freshness ({e})")

# ---------- 3. in a browser: accessibility, layout, weight ----------
ROOT = ["", "about.html", "methodology.html", "privacy.html", "terms.html", "partners.html", "pro.html", "feeds.html", "unsubscribe.html", "states/texas/", "states/california/"]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name, vp, mobile in (("phone", {"width": 390, "height": 844}, True), ("small phone", {"width": 320, "height": 640}, True), ("desktop", {"width": 1366, "height": 900}, False)):
        for theme in (("light", "dark") if name != "small phone" else ("light",)):
            ctx = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, color_scheme=theme)
            ctx.add_init_script(f"try{{localStorage.setItem('sanivius.theme',JSON.stringify('{theme}'));localStorage.setItem('sanivius.sizeasked','1');localStorage.setItem('sanivius.installhint',JSON.stringify('installed'))}}catch(e){{}}")
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            for path in ROOT:
                kb = [0]
                pg.on("response", lambda r, kb=kb: kb.__setitem__(0, kb[0] + int(r.headers.get("content-length") or 0)))
                t = time.time()
                try:
                    pg.goto(BASE + path, wait_until="load", timeout=45000)
                except Exception as e:
                    P(f"[{name} {theme}] /{path} did not load: {str(e)[:100]}"); continue
                load = time.time() - t
                pg.wait_for_timeout(1500 if path == "" else 500)
                if path == "" and name == "phone" and theme == "light":
                    N(f"home on a phone: loaded in {load:.1f}s, about {kb[0] // 1024} KB before data")
                ov = pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1&&getComputedStyle(e).position!=='fixed'&&!e.closest('[style*=overflow],.jump,.tblw,.chips,.scroller,.hscroll')}).map(e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.split(' ')[0]:'')).slice(0,4)")
                if ov: P(f"[{name} {theme}] /{path}: wider than the screen: {ov}")
                if AXE:
                    pg.add_script_tag(content=AXE)
                    v = pg.evaluate("axe.run(document,{runOnly:['wcag2a','wcag2aa']}).then(r=>r.violations.map(v=>v.id+' x'+v.nodes.length+' '+String(v.nodes[0].target)))")
                    if v: P(f"[{name} {theme}] /{path}: accessibility: {v[:4]}")
                small = pg.evaluate("[...document.querySelectorAll('a,button,input,select,summary')].filter(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&r.height<24&&s.display!=='inline'&&!e.closest('p,li,td,.meta,footer')}).length") if mobile else 0
                if small: notes.append(f"[{name} {theme}] /{path}: {small} tap targets under 24px tall")
            if errs: P(f"[{name} {theme}] script errors: {sorted(set(errs))[:3]}")
            ctx.close()
    b.close()

print("\n==== SUMMARY ====")
print(f"{len(problems)} problems")
for p in problems: print(" -", p)
print(f"{len(notes)} notes")
for n in notes: print(" *", n)

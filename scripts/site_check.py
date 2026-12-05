"""Load the live site in Chromium and check it: errors, sections, links, speed. Saves screenshots to shots/."""
import json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://sanivius.com/"
os.makedirs("shots", exist_ok=True)
report = []
def log(*a):
    line = " ".join(str(x) for x in a); print(line); report.append(line)

def check_links():
    for path in ["", "about.html", "methodology.html", "privacy.html", "news.json", "sitemap.xml", "manifest.webmanifest", "sw.js",
                 "states/texas/", "states/new-york/", "local/TX.json", "icons/icon-192.png", "us-states.js", "robots.txt"]:
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0 site check"}), timeout=30) as r:
                b = r.read(); log(f"LINK {r.status} {len(b)//1024:>5} KB {time.time()-t:.2f}s /{path}")
        except Exception as e:
            log(f"LINK FAIL /{path}: {e}")

def run(pw, name, vp, mobile):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1,
                        user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1" if mobile else None))
    pg = ctx.new_page(); errs = []; bad = []
    pg.on("pageerror", lambda e: errs.append("JS: " + str(e)[:200]))
    pg.on("console", lambda m: m.type == "error" and "api.fda.gov" not in str((m.location or {}).get("url", "")) and errs.append("console: " + m.text[:200]))
    pg.on("response", lambda r: r.status >= 400 and not (r.status == 404 and "api.fda.gov" in r.url) and bad.append(f"{r.status} {r.url[:120]}"))
    t = time.time(); pg.goto(BASE, wait_until="networkidle", timeout=60000)
    log(f"[{name}] loaded in {time.time()-t:.1f}s; updated line: {pg.locator('#updated').inner_text()!r}")
    pg.wait_for_timeout(1500)
    log(f"[{name}] horizontal overflow: {pg.evaluate('document.documentElement.scrollWidth > innerWidth')}")
    pg.screenshot(path=f"shots/{name}-1-home.png", full_page=False)
    pg.screenshot(path=f"shots/{name}-1-home-full.png", full_page=True)
    # state + area
    try:
        sel = pg.locator("select").first
        log(f"[{name}] selects: {pg.locator('select').count()}")
    except Exception: pass
    # map layers
    layers = pg.locator("[data-maplayer]")
    log(f"[{name}] map layers: {layers.all_inner_texts()}; real map shapes: {pg.locator('.usvg path').count()}")
    for i in range(layers.count()):
        try:
            layers.nth(i).click(timeout=3000); pg.wait_for_timeout(150)
        except Exception as e: log(f"[{name}] map layer {i} click failed: {str(e)[:80]}")
    # categories
    cats = pg.locator("[data-cat]")
    log(f"[{name}] categories: {cats.all_inner_texts()}")
    try:
        pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(400)
        kinds = pg.locator(".gbar button[data-kind]")
        log(f"[{name}] alert chips: {kinds.all_inner_texts()}")
        pg.screenshot(path=f"shots/{name}-2-alerts.png")
        for i in range(kinds.count()):
            k = kinds.nth(i); label = k.inner_text().strip()
            try:
                k.evaluate("el => el.click()"); pg.wait_for_timeout(300)
                rows = pg.locator(".arow").count()
                subs = pg.locator("[data-hz]").all_inner_texts()
                log(f"[{name}]   {label!r}: {rows} rows" + (f"; filters {subs}" if subs else ""))
                if label in ("Recalls and safety", "Community safety", "Care providers", "Weather and hazards"):
                    pg.screenshot(path=f"shots/{name}-3-{label[:12].replace(' ','_')}.png")
            except Exception as e:
                log(f"[{name}]   {label!r} click failed: {str(e)[:80]}")
    except Exception as e:
        log(f"[{name}] alerts failed: {str(e)[:120]}")
    # area
    try:
        pg.goto(BASE, wait_until="networkidle")
        pg.evaluate("localStorage.setItem('sanivius.state', JSON.stringify('Texas'))"); pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1200)
        if pg.locator("#area-in").count():
            pg.locator("#area-in").fill("Houston, TX"); pg.dispatch_event("#area-in", "change"); pg.wait_for_timeout(4000)
            t2 = pg.locator(".areabox").inner_text() if pg.locator(".areabox").count() else ""
            log(f"[{name}] My area Houston: {len(t2)} chars; sections: " + ", ".join(l for l in t2.split("\n") if l and len(l) < 60 and l[0].isupper())[:400])
            pg.locator(".areabox").screenshot(path=f"shots/{name}-4-area.png")
        else:
            log(f"[{name}] no #area-in on page")
    except Exception as e:
        log(f"[{name}] area failed: {str(e)[:120]}")
    # bell
    try:
        pg.click("#bell", timeout=3000); pg.wait_for_timeout(400)
        pg.screenshot(path=f"shots/{name}-5-bell.png")
        log(f"[{name}] bell panel items: {pg.locator('#npanel li, #npanel .nitem').count()}")
        pg.keyboard.press("Escape")
    except Exception as e:
        log(f"[{name}] bell failed: {str(e)[:100]}")
    # quick checks against live FDA data
    for tool, box, value in (("med", "#tmedin", "Ozempic"), ("med", "#tmedin", "Advil"), ("med", "#tmedin", "amoxicillin"), ("device", "#tdevin", "insulin pump"), ("device", "#tdevin", "CPAP")):
        try:
            pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
            pg.evaluate(f"document.querySelector('[data-detail=\"t:{tool}\"]').click()"); pg.wait_for_timeout(400)
            pg.fill(box, value); pg.keyboard.press("Enter")
            pg.wait_for_function("() => { const t = document.getElementById('tres'); return t && t.innerText.length > 40 && !/^Checking/.test(t.innerText); }", timeout=20000)
            txt = pg.locator("#tres").inner_text()
            log(f"[{name}] quick check {value!r}: " + " | ".join(l.strip() for l in txt.split("\n") if l.strip())[:600])
            if name == "phone":
                pg.locator(".dbody").screenshot(path=f"shots/{name}-7-check-{value.replace(' ', '_')}.png")
        except Exception as e:
            log(f"[{name}] quick check {value!r} failed: {str(e)[:120]}")
    # translated site through Google's translation proxy
    if name == "phone":
        cons = []
        pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:160]))
        try:
            pg.goto("https://sanivius-com.translate.goog/?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp#sv=%7B%22sanivius.state%22%3A%22Texas%22%7D", wait_until="networkidle", timeout=60000)
            for k in range(6):
                pg.wait_for_timeout(3000)
                tabs = pg.locator('#mnav').inner_text()[:40].replace("\n", "/")
                log(f"[{name}] Spanish t+{3*(k+1)}s: tabs {tabs!r}")
                if "Hoy" in tabs: break
            log(f"[{name}] Spanish: summary {(pg.locator('.tsum').first.inner_text() if pg.locator('.tsum').count() else '')[:120]!r}; cards {pg.locator('.tnrow,.card,.evmini').count()}")
            pg.screenshot(path=f"shots/{name}-8-spanish.png")
            tests = {
                "created": "var i=document.createElement('input'); i.id='zt1'; i.style.cssText='position:fixed;top:200px;left:10px;z-index:9999'; document.body.appendChild(i);",
                "created-list": "var i=document.createElement('input'); i.id='zt2'; i.setAttribute('list','medopts2'); i.className='nl-input'; i.autocomplete='off'; i.style.cssText='position:fixed;top:250px;left:10px;z-index:9999'; document.body.appendChild(i);",
                "created-search": "var i=document.createElement('input'); i.id='zt3'; i.type='search'; i.style.cssText='position:fixed;top:300px;left:10px;z-index:9999'; document.body.appendChild(i);",
                "innerhtml": "var d=document.createElement('div'); d.style.cssText='position:fixed;top:350px;left:10px;z-index:9999'; d.innerHTML='<input id=zt4>'; document.body.appendChild(d);",
                "in-dataform": "var d=document.createElement('div'); d.setAttribute('data-form','1'); d.style.cssText='position:fixed;top:400px;left:10px;z-index:9999'; d.innerHTML='<input id=zt5>'; document.body.appendChild(d);",
                "moved-static": "var i=document.getElementById('wi')||document.getElementById('al-email'); i.id='zt6'; i.style.cssText='position:fixed;top:450px;left:10px;z-index:9999;display:block'; document.body.appendChild(i);",
            }
            for k, (label, js) in enumerate(tests.items()):
                try:
                    pg.evaluate("document.querySelectorAll('md-dialog,[role=dialog]').forEach(function(x){})"); pg.keyboard.press("Escape")
                    pg.evaluate(js); pg.wait_for_timeout(300)
                    pg.click(f"#zt{k+1}", timeout=4000, force=True); pg.wait_for_timeout(700)
                    pg.keyboard.type("ab", delay=40); pg.wait_for_timeout(200)
                    log(f"[{name}] Spanish input test {label}: value {pg.evaluate(f'document.getElementById(\"zt{k+1}\").value')!r}; active {pg.evaluate('document.activeElement && (document.activeElement.id + \"/\" + document.activeElement.tagName)')!r}")
                    pg.goto(pg.url, wait_until="networkidle"); pg.wait_for_timeout(2500)
                except Exception as e:
                    log(f"[{name}] Spanish input test {label} failed: {str(e)[:100]}")
            for sel, opener in (("#q", "#sbtn"), ("#tprodin", "[data-detail='t:product']"), ("#tdevin", "[data-detail='t:device']")):
                try:
                    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
                    pg.click(opener, timeout=5000); pg.wait_for_timeout(1200)
                    pg.click(sel, timeout=5000); pg.wait_for_timeout(800)
                    pg.screenshot(path=f"shots/{name}-8-focus-{sel[1:]}.png")
                    pg.keyboard.type("pump", delay=50); pg.wait_for_timeout(300)
                    log(f"[{name}] Spanish focus {sel}: value {pg.input_value(sel)!r}; active {pg.evaluate('document.activeElement && (document.activeElement.id + \"/\" + document.activeElement.tagName)')!r}")
                except Exception as e:
                    log(f"[{name}] Spanish focus {sel} failed: {str(e)[:100]}")
            pg.goto("https://sanivius-com.translate.goog/?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp", wait_until="networkidle", timeout=60000); pg.wait_for_timeout(4000)
            pg.click("[data-detail='t:med']", timeout=5000); pg.wait_for_timeout(1500)
            pg.click("#tmedin"); pg.keyboard.type("Advil", delay=60); pg.wait_for_timeout(500)
            log(f"[{name}] Spanish typed value: {pg.input_value('#tmedin')!r}; inputs {pg.locator('#tmedin').count()}; active {pg.evaluate('document.activeElement && (document.activeElement.id + \"/\" + document.activeElement.tagName + \"/\" + (document.activeElement.value||\"\"))')!r}; dsheet count {pg.locator('#dsheet').count()}; tres count {pg.locator('#tres').count()}")
            pg.evaluate("document.querySelectorAll('#tmedin').forEach(function(i){i.value='Advil'})")
            pg.keyboard.press("Enter"); pg.wait_for_timeout(8000)
            log(f"[{name}] Spanish medicine check (Enter): {pg.locator('#tres').inner_text()[:300]!r}")
            if not pg.locator('#tres').inner_text().strip():
                pg.click("#dsheet [data-submit]"); pg.wait_for_timeout(8000)
                log(f"[{name}] Spanish medicine check (button): {pg.locator('#tres').inner_text()[:300]!r}")
            pg.screenshot(path=f"shots/{name}-8-spanish-med.png")
        except Exception as e:
            log(f"[{name}] Spanish failed: {str(e)[:150]}")
            try: pg.screenshot(path=f"shots/{name}-8-spanish-fail.png")
            except Exception: pass
        log(f"[{name}] Spanish console: {[c for c in cons if not c.startswith('log')][:12]}")
    for p in ["states/texas/", "about.html", "methodology.html"]:
        pg.goto(BASE + p, wait_until="networkidle"); pg.wait_for_timeout(600)
        pg.screenshot(path=f"shots/{name}-6-{p.strip('/').split('/')[-1].split('.')[0]}.png")
    log(f"[{name}] errors: {errs[:10] or 'none'}")
    log(f"[{name}] failed requests: {sorted(set(bad))[:10] or 'none'}")
    b.close()

check_links()
with urllib.request.urlopen(BASE + "news.json", timeout=30) as r:
    raw = r.read(); d = json.loads(raw)
open("shots/news.json", "wb").write(raw)
for st in ("TX", "WI"):
    with urllib.request.urlopen(BASE + f"local/{st}.json", timeout=30) as r:
        open(f"shots/local-{st}.json", "wb").write(r.read())
if os.environ.get("QUICK"):
    sys.exit(0)
from collections import Counter
log("news.json:", d["generated_at"], "items", len(d["items"]), "health", d.get("health"))
log("by kind:", dict(Counter(i.get("kind") or i.get("category") for i in d["items"])))
with sync_playwright() as pw:
    run(pw, "phone", {"width": 390, "height": 844}, True)
    run(pw, "desktop", {"width": 1366, "height": 900}, False)
open("shots/report.txt", "w").write("\n".join(report))

"""Load the live site in Chromium and check it: errors, sections, links, speed. Saves screenshots to shots/."""
import json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://sanivius.com/"
os.makedirs("shots", exist_ok=True)
report = []
def log(*a):
    line = " ".join(str(x) for x in a); print(line); report.append(line)

def check_links():
    for path in ["", "about.html", "methodology.html", "privacy.html", "terms.html", "partners.html", "pro.html", "grades.json", "feeds.html", "feeds/us.xml", "feeds/texas.xml", "feeds/sanivius.opml", "widget.html", "widget.json", "news.json", "sitemap.xml", "manifest.webmanifest", "sw.js",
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
        pg.evaluate("document.querySelector('[data-cat=Aware]').click()"); pg.wait_for_timeout(2500)  # the county/city box is on Be aware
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
    for tool, box, value in (("med", "#tmedin", "Ozempic"), ("med", "#tmedin", "Advil"), ("med", "#tmedin", "amoxicillin"), ("med", "#tmedin", "metformin"), ("med", "#tmedin", "Adderall"), ("device", "#tdevin", "insulin pump"), ("food", "#tfoodin", "cucumbers"), ("food", "#tfoodin", "peanut butter"), ("device", "#tdevin", "CPAP")):
        try:
            pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
            # Medicines and devices open from My feed now, so open any check the same way a link would.
            pg.evaluate(f"(function(){{var b=document.createElement('button');b.dataset.detail='t:{tool}';document.body.appendChild(b);b.click();b.remove();}})()"); pg.wait_for_timeout(400)
            pg.fill(box, value); pg.keyboard.press("Enter")
            pg.wait_for_function("() => { const t = document.getElementById('tres'); return t && t.innerText.length > 40 && !/^Checking/.test(t.innerText); }", timeout=20000)
            if tool == "med":
                try:
                    pg.wait_for_function("() => { const b = document.getElementById('riskbox'); return b && !/Checking the supply/.test(b.innerText); }", timeout=20000)
                    log(f"[{name}] supply risk {value!r}: " + pg.locator('#riskbox').inner_text().split("\n")[0:2].__str__())
                except Exception as e:
                    log(f"[{name}] supply risk {value!r} failed: {str(e)[:80]}")
            txt = pg.locator("#tres").inner_text()
            log(f"[{name}] quick check {value!r}: " + " | ".join(l.strip() for l in txt.split("\n") if l.strip())[:600])
            if name == "phone":
                pg.locator(".dbody").screenshot(path=f"shots/{name}-7-check-{value.replace(' ', '_')}.png")
        except Exception as e:
            log(f"[{name}] quick check {value!r} failed: {str(e)[:120]}")
    # translated site through Google's translation proxy
    if name == "phone":
        cons = []; bad = []
        pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:160]))
        pg.on("response", lambda r: bad.append(f"{r.status} {r.url[:140]}") if r.status >= 400 else None)
        try:
            pg.goto("https://sanivius-com.translate.goog/?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp#sv=%7B%22sanivius.state%22%3A%22Texas%22%7D", wait_until="networkidle", timeout=60000)
            for k in range(6):
                pg.wait_for_timeout(3000)
                tabs = pg.locator('#mnav').inner_text()[:40].replace("\n", "/")
                log(f"[{name}] Spanish t+{3*(k+1)}s: tabs {tabs!r}")
                if "Inicio" in tabs or "Alertas" in tabs: break
            log(f"[{name}] Spanish page: lang {pg.evaluate('document.documentElement.lang')!r}; classes {pg.evaluate('document.documentElement.className')!r}")
            log(f"[{name}] Spanish text: {pg.evaluate('document.body.innerText').strip()[:400]!r}")
            log(f"[{name}] Spanish failed loads: {bad[:10]}")
            pg.screenshot(path=f"shots/{name}-8-spanish.png")
            for sel, opener in (("#q", "#sbtn"), ("#tfoodin", "[data-detail='t:food']")):
                try:
                    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
                    pg.click(opener, timeout=5000); pg.wait_for_timeout(1200)
                    pg.click(sel, timeout=5000); pg.wait_for_timeout(800)
                    pg.keyboard.type("pump", delay=50); pg.wait_for_timeout(300)
                    log(f"[{name}] Spanish typing {sel}: value {pg.input_value(sel)!r}; active {pg.evaluate('document.activeElement && (document.activeElement.id + \"/\" + document.activeElement.tagName)')!r}")
                except Exception as e:
                    log(f"[{name}] Spanish typing {sel} failed: {str(e)[:100]}")
            pg.goto("https://sanivius-com.translate.goog/?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp", wait_until="networkidle", timeout=60000); pg.wait_for_timeout(4000)
            try:
                pg.evaluate("document.querySelector('[data-cat=Aware]').click()"); pg.wait_for_timeout(2500)
                pg.locator("#lead .selbtn").first.click(timeout=5000); pg.wait_for_timeout(600)
                pg.locator("[data-selk]").nth(36).click(timeout=5000); pg.wait_for_timeout(2500)
                log(f"[{name}] Spanish state picker: heading {pg.locator('#lead h2').first.inner_text()!r}; active {pg.evaluate('document.activeElement && document.activeElement.tagName')!r}")
                pg.screenshot(path=f"shots/{name}-8-spanish-state.png")
            except Exception as e:
                log(f"[{name}] Spanish state picker failed: {str(e)[:100]}")
            pg.evaluate("(function(){var b=document.createElement('button');b.dataset.detail='t:med';document.body.appendChild(b);b.click();b.remove();})()"); pg.wait_for_timeout(1500)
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
    try:  # Be aware tab
        pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
        pg.evaluate("document.querySelector('[data-cat=Aware]').click()")
        pg.wait_for_selector(".awsec", timeout=20000); pg.wait_for_timeout(800)
        log(f"[{name}] be aware: " + " | ".join(l.strip() for l in pg.locator('#lead').inner_text().split(chr(10)) if l.strip())[:400])
        pg.screenshot(path=f"shots/{name}-11-aware.png", full_page=True)
        log(f"[{name}] be aware charts: forecast={pg.locator('.fcsvg').count()} dist={pg.locator('.dsvg').count()} strip={pg.locator('.ssvg').count()} viruses={pg.locator('.awseg button').count()}")
        try:
            o = pg.evaluate("fetch('outlook.json').then(r=>r.json())")
            models = sum(1 for st in o['states'].values() for r in st['resp'] if r.get('model'))
            nat = [(r['virus'], r['outlook'], (r.get('model') or {}).get('p'), (r.get('model') or {}).get('change')) for r in o['national']['resp']]
            log(f"[{name}] outlook models: {models} state forecasts; national {nat}")
        except Exception as e2:
            log(f"[{name}] outlook json: {str(e2)[:120]}")
    except Exception as e:
        log(f"[{name}] be aware failed: {str(e)[:150]}")
    if name == "phone":  # hospital parking from OpenStreetMap
        try:
            pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
            pg.evaluate("document.querySelector('[data-detail=\"t:er\"]').click()"); pg.wait_for_timeout(400)
            pg.evaluate("document.querySelector('.dbody [data-detail=\"t:parking\"]').click()"); pg.wait_for_timeout(400)
            pg.fill("#tparkin", "Houston, TX"); pg.keyboard.press("Enter")
            pg.wait_for_selector("[data-pkh]", timeout=40000)
            log(f"[{name}] parking hospitals: " + " | ".join(x.inner_text().replace(chr(10), " ") for x in pg.locator("[data-pkh]").all()[:4]))
            pg.locator("[data-pkh]").first.click()
            pg.wait_for_function("() => !/Finding parking/.test(document.getElementById('tres').innerText)", timeout=40000)
            log(f"[{name}] parking near first: " + " | ".join(l.strip() for l in pg.locator('#tres').inner_text().split(chr(10)) if l.strip())[:400])
            pg.locator(".dbody").screenshot(path=f"shots/{name}-10-parking.png")
        except Exception as e:
            log(f"[{name}] parking failed: {str(e)[:150]} | screen: {pg.locator('#tres').inner_text()[:200] if pg.locator('#tres').count() else 'no tres'}")
    if name == "phone":  # scanning: barcodes (ZXing) and label text (Tesseract) from photos
        import pathlib
        fx = pathlib.Path(__file__).resolve().parent.parent / "tests" / "fixtures"
        label = pg.context.new_page(); label.set_viewport_size({"width": 700, "height": 360})
        label.set_content('<div style="font:bold 64px Arial;padding:30px;background:#fff">LIPITOR<br><span style="font-size:40px">atorvastatin calcium 20 mg</span><br><span style="font-size:36px">LOT AB1234</span></div>')
        label.screenshot(path="/tmp/label.png"); label.close()
        for tool, img in (("med", fx / "scan_upc_ozempic.png"), ("med", fx / "scan_gs1_ozempic.png"), ("food", fx / "scan_ean_food.png"), ("med", pathlib.Path("/tmp/label.png")),
                          ("any", fx / "scan_ean_food.png"), ("any", fx / "scan_upc_ozempic.png")):
            try:
                pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
                # The medicine check is no longer a Quick check tile; open any tool the way the site does (a data-detail button).
                pg.evaluate("t => { const b = document.createElement('button'); b.dataset.detail = 't:' + (t === 'any' ? 'recall' : t); b.hidden = true; document.body.appendChild(b); b.click(); b.remove(); }", tool); pg.wait_for_timeout(400)
                pg.click(f"[data-scan={tool}]"); pg.wait_for_timeout(1500)  # live camera; the test browser has none, so use the photo option
                with pg.expect_file_chooser() as fc:
                    pg.locator("[data-camphoto]").first.click()
                fc.value.set_files(str(img))
                pg.wait_for_function("() => { const t = document.getElementById('tres'); return t && !/Reading|Looking up|Checking/.test(t.innerText) && t.innerText.length > 20; }", timeout=60000)
                pg.wait_for_timeout(1500)
                head = pg.evaluate("(document.querySelector('.dbody h2') || {}).innerText || ''")
                log(f"[{name}] scan {tool}/{img.name} -> {head}: " + " | ".join(l.strip() for l in pg.locator('#tres').inner_text().split("\n") if l.strip())[:300])
                pg.locator(".dbody").screenshot(path=f"shots/{name}-9-scan-{img.stem}.png")
            except Exception as e:
                log(f"[{name}] scan {img.name} failed: {str(e)[:150]}")
    if name == "phone":  # Free in-page translation (Google): page text and content that appears later, in Spanish
        try:
            ctx.add_cookies([{"name": "googtrans", "value": "/en/es", "domain": "sanivius.com", "path": "/"}])
            pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(6000)
            head = pg.evaluate("(document.getElementById('checks-h')||{}).innerText")
            line = pg.evaluate("(document.querySelector('#today .tdline')||{}).innerText")
            pg.evaluate("document.querySelector('#tabs [data-cat=Alerts]').click()"); pg.wait_for_timeout(12000)
            alert = pg.evaluate("(document.querySelector('#latest-title')||{}).innerText")
            th = pg.evaluate("(document.querySelector('#latest-title')||{}).innerHTML")
            fc = pg.evaluate("(document.querySelector('#stories h3, #lead h3, article h3')||{}).innerText")
            hs = pg.evaluate("(document.querySelector('.hstrip .hshead')||{}).innerText")
            log(f"[{name}] translate es detail: title html={(th or '')[:160]} | first card={fc} | hstrip={hs}")
            dg = pg.evaluate("""(()=>{const c=document.querySelector('select.goog-te-combo');return {combo:!!c, inGtel:!!document.querySelector('#gtel select.goog-te-combo'), val:c&&c.value, opts:c&&c.options.length, gt:typeof google!=='undefined'&&!!google.translate, frames:document.querySelectorAll('iframe.skiptranslate,iframe[id*=":"]').length}})()""")
            log(f"[{name}] translate es combo: {dg}")
            pg.evaluate("(()=>{const c=document.querySelector('select.goog-te-combo'); if(!c) return; c.value='es'; c.dispatchEvent(new Event('change'));})()"); pg.wait_for_timeout(5000)
            log(f"[{name}] translate es after combo change: {pg.evaluate(chr(40)+'document.querySelector(' + chr(39) + '#latest-title' + chr(39) + ')||{}).innerText')}")
            pg.evaluate("(()=>{const c=document.querySelector('select.goog-te-combo'); if(!c) return; c.value=''; c.dispatchEvent(new Event('change')); setTimeout(()=>{c.value='es'; c.dispatchEvent(new Event('change'));},800);})()"); pg.wait_for_timeout(6000)
            log(f"[{name}] translate es after reset+change: {pg.evaluate(chr(40)+'document.querySelector(' + chr(39) + '#latest-title' + chr(39) + ')||{}).innerText')}")
            log(f"[{name}] translate es: lang={pg.evaluate('document.documentElement.lang')} | Quick check -> {head} | today -> {(line or '')[:80]} | Alerts tab -> {(alert or '')[:80]}")
            pg.screenshot(path=f"shots/{name}-11-spanish.png")
            ctx.clear_cookies()
        except Exception as e:
            log(f"[{name}] translate failed: {str(e)[:150]}")
    if name == "phone":  # Ask Sanivius Pro relay on Cloudflare: reachable from the site, keys loaded, wrong code refused
        try:
            pg.goto(BASE, wait_until="domcontentloaded")
            r = pg.evaluate("""fetch('https://sanivius-ask.elvisteg.workers.dev', {method:'POST', headers:{'Content-Type':'application/json'},
                body: JSON.stringify({q:'Any flu outbreaks in Texas?', state:'Texas', lang:'en', history:[], pro:'SANI-TEST-0000'})})
                .then(r => r.text().then(t => r.status + ' ' + t.slice(0,160))).catch(e => 'ERR ' + e)""")
            r2 = pg.evaluate("""fetch('https://sanivius-ask.elvisteg.workers.dev', {method:'POST', headers:{'Content-Type':'application/json'},
                body: JSON.stringify({q:'Any flu outbreaks in Texas?', state:'Texas', lang:'en', history:[]})})
                .then(r => r.text().then(t => r.status + ' ' + t.slice(0,160))).catch(e => 'ERR ' + e)""")
            log(f"[{name}] ask relay: wrong code -> {r} | free -> {r2}")
        except Exception as e:
            log(f"[{name}] ask relay failed: {str(e)[:150]}")
    if name == "phone":  # Check a place against the live map, weather and CDC data
        for q in ("Austin, TX", "University of Michigan", "98101"):
            try:
                pg.goto(BASE, wait_until="networkidle"); pg.wait_for_timeout(800)
                pg.locator('#checks [data-detail="t:place"]').click(); pg.wait_for_timeout(400)
                pg.fill("#tplacein", q); pg.locator("#tplace button[type=submit]").click()
                pg.wait_for_selector(".plcard, #tres p.meta:not(:has(.spin))", timeout=60000); pg.wait_for_timeout(500)
                log(f"[{name}] place {q}: " + " | ".join(l.strip() for l in pg.locator("#tres").inner_text().split("\n") if l.strip())[:420])
                if q == "Austin, TX":
                    pg.fill("#tplacein2", "Denver, CO"); pg.locator("#tplace2 button").click()
                    pg.wait_for_selector(".plcmp", timeout=60000)
                    log(f"[{name}] compare: " + pg.locator(".plcmp").inner_text().replace("\n", " | ").replace("\t", " / ")[:400])
                    pg.locator(".dbody").screenshot(path=f"shots/{name}-10-place.png")
            except Exception as e:
                log(f"[{name}] place {q} failed: {str(e)[:150]}")
    if name == "phone":
        try:
            n = pg.evaluate("fetch('warnings.json'',{cache:'no-cache'}).then(r=>r.json()).then(d=>d.letters.length)")
            log(f"[{name}] FDA warning letters loaded: {n}")
        except Exception as e:
            log(f"[{name}] FDA warning letters failed: {str(e)[:100]}")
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

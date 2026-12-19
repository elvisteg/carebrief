"""Why doesn't Google's translation proxy translate text Sanivius adds after loading? Probe variants."""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
ADD = "() => { const d = document.createElement('div'); d.id = 'zz'; d.textContent = 'Wash your hands before you eat dinner.'; document.body.appendChild(d); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844})
    # 1. probe page, then mark the page Spanish the way Sanivius does, then add text
    pg.goto("https://sanivius-com.translate.goog/tt-probe.html" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(6000)
    pg.evaluate("document.documentElement.lang = 'es'"); pg.wait_for_timeout(500); pg.evaluate(ADD); pg.wait_for_timeout(6000)
    print("probe after lang=es, added:", pg.evaluate("document.getElementById('zz').innerText"))
    for nm in ("tt-mid.html", "tt-big.html"):
        pg.goto("https://sanivius-com.translate.goog/" + nm + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(12000)
        print(nm, "first line:", pg.evaluate("document.getElementById('a').innerText"), "| added later:", pg.evaluate("(document.getElementById('zz')||{}).innerText"))
    # page text size of the live site
    pg.goto("https://sanivius.com/", wait_until="networkidle", timeout=60000); pg.wait_for_timeout(3000)
    print("live site text chars:", pg.evaluate("document.body.textContent.length"), "| visible:", pg.evaluate("document.body.innerText.length"))
    # 2. live site, unminified state page
    pg.goto("https://sanivius-com.translate.goog/states/texas/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
    print("texas page tabs:", pg.locator("#mnav").inner_text()[:60].replace("\n", "/"), "| lang", pg.evaluate("document.documentElement.lang"))
    # 3. live site, set lang back to en, then add text
    pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
    print("site lang:", pg.evaluate("document.documentElement.lang"), "| tabs:", pg.locator("#mnav").inner_text()[:60].replace("\n", "/"))
    pg.evaluate("document.documentElement.lang = 'en'"); pg.wait_for_timeout(500); pg.evaluate(ADD); pg.wait_for_timeout(6000)
    print("site after lang=en, added:", pg.evaluate("document.getElementById('zz').innerText"))
    pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(6000)
    print("site after lang=en, tabs:", pg.locator("#mnav").inner_text()[:60].replace("\n", "/"), "| heading:", pg.evaluate("(document.getElementById('latest-title')||{}).innerText"))
    b.close()

"""Does CSS zoom on the page stop Google's translation proxy from translating text added later?"""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
def add(pg, i): pg.evaluate("i => { const d = document.createElement('div'); d.id = 'zz' + i; d.textContent = 'Wash your hands before you eat dinner.'; document.querySelector('main').prepend(d); }", i)
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, init in (("zoom as is", ""), ("zoom off from start", "document.addEventListener('DOMContentLoaded', () => { document.body.style.zoom = '1'; document.documentElement.style.setProperty('--zoom', '1'); });")):
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        if init: ctx.add_init_script(init)
        pg = ctx.new_page()
        pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
        print(label, "| body zoom:", pg.evaluate("getComputedStyle(document.body).zoom"), "| tabs:", pg.locator("#mnav").inner_text()[:50].replace("\n", "/"))
        add(pg, 1); pg.wait_for_timeout(6000)
        print(label, "| added at top:", pg.evaluate("document.getElementById('zz1').innerText"))
        pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(7000)
        print(label, "| after tap, tabs:", pg.locator("#mnav").inner_text()[:50].replace("\n", "/"), "| heading:", pg.evaluate("(document.getElementById('latest-title')||{}).innerText"))
        if label == "zoom as is":
            pg.evaluate("document.body.style.zoom = '1'; document.documentElement.style.setProperty('--zoom', '1')"); pg.wait_for_timeout(500)
            add(pg, 2); pg.wait_for_timeout(6000)
            print(label, "| zoom removed later, added:", pg.evaluate("document.getElementById('zz2').innerText"))
        ctx.close()
    b.close()

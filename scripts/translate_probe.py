"""Short labels added after load: does the page's declared language decide whether Google translates them?"""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
KEEP_EN = """(() => { const fix = () => { if (document.documentElement.lang !== 'en') document.documentElement.lang = 'en'; };
  new MutationObserver(fix).observe(document.documentElement, {attributes: true, attributeFilter: ['lang']}); })();"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, init in (("page says es (now)", ""), ("page kept as en", KEEP_EN)):
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        if init: ctx.add_init_script(init)
        pg = ctx.new_page()
        pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
        pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(7000)
        print(label, "| lang", pg.evaluate("document.documentElement.lang"), "| tabs:", pg.locator("#mnav").inner_text()[:50].replace("\n", "/"), "| heading:", pg.evaluate("document.getElementById('latest-title').innerText"), "| first alert:", pg.evaluate("((document.querySelector('#grid h3:not(.day)')||{}).innerText||'').slice(0,60)"))
        ctx.close()
    b.close()

"""How often does Sanivius redraw the tabs and Alerts heading through the translation proxy, and does Spanish stick?"""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
WATCH = """() => { window.__mut = {nav: 0, title: 0, main: 0};
  new MutationObserver(ms => ms.forEach(m => { const t = m.target;
    if (t.closest && t.closest('#mnav') || (t.parentNode && t.parentNode.closest && t.parentNode.closest('#mnav'))) __mut.nav++;
    if (t.id === 'latest-title' || (t.parentNode && t.parentNode.id === 'latest-title')) __mut.title++;
    __mut.main++; })).observe(document.body, {childList: true, subtree: true, characterData: true}); }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="domcontentloaded", timeout=60000)
    pg.evaluate(WATCH)
    for t in range(0, 30, 3):
        pg.wait_for_timeout(3000)
        print(f"t+{t+3}s tabs:", pg.locator("#mnav").inner_text()[:44].replace("\n", "/"), "| changes:", pg.evaluate("JSON.stringify(__mut)"))
    pg.evaluate("document.querySelector('[data-cat=Alerts]').click()")
    for t in range(0, 15, 3):
        pg.wait_for_timeout(3000)
        print(f"alerts t+{t+3}s tabs:", pg.locator("#mnav").inner_text()[:44].replace("\n", "/"), "| heading:", pg.evaluate("(document.getElementById('latest-title')||{}).innerText"), "| changes:", pg.evaluate("JSON.stringify(__mut)"))
    b.close()

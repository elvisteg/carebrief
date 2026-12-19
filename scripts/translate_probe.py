"""Which kind of update does Google's translation proxy pick up on Sanivius?"""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
    pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(5000)
    print("after tap | tabs:", pg.locator("#mnav").inner_text()[:44].replace("\n", "/"), "| heading:", pg.evaluate("document.getElementById('latest-title').innerText"))
    pg.evaluate("window.dispatchEvent(new Event('scroll')); window.dispatchEvent(new Event('resize')); window.scrollBy(0, 5); window.scrollBy(0, -5)"); pg.wait_for_timeout(5000)
    print("after scroll nudge | tabs:", pg.locator("#mnav").inner_text()[:44].replace("\n", "/"), "| heading:", pg.evaluate("document.getElementById('latest-title').innerText"))
    pg.evaluate("(() => { const h = document.getElementById('latest-title'), n = document.createElement(h.tagName); n.id = h.id; n.className = h.className; n.textContent = h.textContent; h.replaceWith(n); })()"); pg.wait_for_timeout(6000)
    print("heading swapped for a new element:", pg.evaluate("document.getElementById('latest-title').innerText"))
    pg.evaluate("(() => { const h = document.getElementById('latest-title'); const s = document.createElement('span'); s.textContent = 'Alerts for your family'; h.textContent = ''; h.appendChild(s); })()"); pg.wait_for_timeout(6000)
    print("heading given a new inner element:", pg.evaluate("document.getElementById('latest-title').innerText"))
    pg.evaluate("(() => { const m = document.getElementById('mnav'); m.replaceWith(m.cloneNode(true)); })()"); pg.wait_for_timeout(6000)
    print("tab bar replaced by a copy:", pg.locator("#mnav").inner_text()[:44].replace("\n", "/"))
    pg.evaluate("(() => { const d = document.createElement('div'); d.id = 'zzn'; d.style.cssText = 'position:fixed;bottom:0;left:0;right:0;background:#fff;z-index:99'; d.textContent = 'Wash your hands before you eat dinner.'; document.body.appendChild(d); })()"); pg.wait_for_timeout(6000)
    print("new fixed bar at the bottom:", pg.evaluate("document.getElementById('zzn').innerText"))
    b.close()

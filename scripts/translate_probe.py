"""Does Google's translation proxy (translate.goog) translate text that a page adds after loading?
Checks a tiny probe page and the live site. Used to find why Spanish stopped translating the tabs."""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto("https://sanivius-com.translate.goog/tt-probe.html" + Q, wait_until="networkidle", timeout=60000)
    pg.wait_for_timeout(12000)
    for i in "abcd":
        print(f"probe #{i}:", pg.evaluate(f"(document.getElementById('{i}')||{{}}).innerText"))
    print("probe html classes:", pg.evaluate("document.documentElement.className"))
    for label, url in (("site", "https://sanivius-com.translate.goog/" + Q),):
        pg.goto(url, wait_until="networkidle", timeout=60000)
        pg.wait_for_timeout(8000)
        print(f"{label} tabs:", pg.locator("#mnav").inner_text()[:60].replace("\n", "/"))
        pg.evaluate("() => { const d = document.createElement('div'); d.id = 'zz'; d.textContent = 'Wash your hands before you eat dinner.'; document.body.appendChild(d); }")
        pg.wait_for_timeout(6000)
        print(f"{label} added later:", pg.evaluate("document.getElementById('zz').innerText"))
        print(f"{label} today card:", pg.evaluate("(document.getElementById('today')||{}).innerText||''")[:160].replace("\n", " / "))
        print(f"{label} scripts:", pg.evaluate("[...document.scripts].map(s => s.src).filter(Boolean).map(s => s.slice(0, 90))"))
    b.close()

"""Opens the live site on a phone-sized browser and taps Alerts, once per variant,
each variant switching off one suspect, to find what makes the page crash."""
from playwright.sync_api import sync_playwright
BASE = "https://sanivius.com/"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
CSS = {
  "no ticker mask": ".seotick{-webkit-mask-image:none!important;mask-image:none!important}",
  "no ask motion": ".askfab{transition:none!important;transform:none!important}",
  "no menu grid change": ".bnav{grid-auto-flow:row!important;grid-template-columns:repeat(6,1fr)!important}",
  "no listen mask": ".listenbtn::before{-webkit-mask:none!important;mask:none!important}",
  "no side-by-side": "html.onhome main .col{display:flex!important}",
}
JS = {
  "no app badge": "try{delete Navigator.prototype.setAppBadge;delete Navigator.prototype.clearAppBadge}catch(e){}",
  "no smooth scroll": "Element.prototype.scrollTo=function(){};",
  "no timers": "window.setInterval=function(){return 0};",
}
def trial(pw, label, css=None, js=None, sw="allow", mobile=True):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1,
                        user_agent=UA if mobile else None, service_workers=sw)
    if js: ctx.add_init_script(js)
    pg = ctx.new_page(); crashed = []; cons = []
    pg.on("crash", lambda *_: crashed.append(1)); pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:120]))
    out = "?"
    try:
        pg.goto(BASE, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(1500)
        if css: pg.add_style_tag(content=css)
        pg.evaluate("document.querySelector('[data-cat=Alerts]').click()"); pg.wait_for_timeout(3000)
        out = "ok, %d cards" % pg.locator(".ac").count()
    except Exception as e:
        out = "CRASH" if crashed else "error: " + str(e)[:100]
    print(f"{label:22s} -> {out}" + ("" if out.startswith("ok") else " | last console: " + " || ".join(cons[-6:])), flush=True)
    b.close()
with sync_playwright() as pw:
    trial(pw, "baseline")
    trial(pw, "baseline again")
    trial(pw, "desktop size", mobile=False)
    trial(pw, "no service worker", sw="block")
    for k, v in CSS.items(): trial(pw, k, css=v)
    for k, v in JS.items(): trial(pw, k, js=v)
    trial(pw, "all CSS off", css="".join(CSS.values()))
    trial(pw, "all off", css="".join(CSS.values()), js="".join(JS.values()), sw="block")

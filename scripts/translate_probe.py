"""Inspect the markup of untranslated parts of Sanivius through the translation proxy."""
from playwright.sync_api import sync_playwright

Q = "?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=wapp"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto("https://sanivius-com.translate.goog/" + Q, wait_until="networkidle", timeout=60000); pg.wait_for_timeout(8000)
    print("font tags:", pg.evaluate("document.querySelectorAll('font').length"))
    print("nav html:", pg.evaluate("document.getElementById('mnav').outerHTML.slice(0, 700)"))
    print("nav ancestors:", pg.evaluate("(() => { let e = document.getElementById('mnav'), out = []; while (e) { out.push(e.tagName + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ').join('.') : '') + (e.getAttribute && e.getAttribute('translate') ? '[translate=' + e.getAttribute('translate') + ']' : '') + (e.getAttribute && e.getAttribute('lang') ? '[lang=' + e.getAttribute('lang') + ']' : '')); e = e.parentElement; } return out.join(' < '); })()"))
    print("today h:", pg.evaluate("(document.getElementById('today')||{outerHTML:''}).outerHTML.slice(0, 500)"))
    print("translated sample:", pg.evaluate("(() => { const f = document.querySelector('font'); return f ? f.parentElement.outerHTML.slice(0, 300) : 'none'; })()"))
    print("elements with translate attr:", pg.evaluate("[...document.querySelectorAll('[translate]')].map(e => e.tagName + '#' + e.id + '=' + e.getAttribute('translate')).slice(0, 10)"))
    print("elements with lang attr:", pg.evaluate("[...document.querySelectorAll('[lang]')].map(e => e.tagName + '#' + e.id + '=' + e.getAttribute('lang')).slice(0, 12)"))
    b.close()

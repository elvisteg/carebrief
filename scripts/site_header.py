"""One header for every Sanivius page other than Home, matching Home's: logo, text size, language, daily email, notifications.

Run: python3 scripts/site_header.py   (rewrites the static pages; item_pages.py uses header(root) for generated pages)
"""
import glob, os, re

CSS = ('<style>/* site header: same as Home */'
       'header.sv-hd{background:#fff;border-bottom:1px solid #E3E8EF;position:relative;z-index:40;padding:0!important;margin:0!important}'
       '.sv-in{max-width:1040px;box-sizing:border-box;margin:0 auto;padding:0 32px;display:flex;align-items:center;gap:8px;min-height:73px}'
       '.sv-logo{display:flex;align-items:center;gap:8px;font:800 30px/1 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,Arial,sans-serif;letter-spacing:-.04em;color:#0E1A2B!important;text-decoration:none!important;white-space:nowrap}'
       '.sv-logo i{width:16px;height:16px;border-radius:50%;background:#2F5FC8;box-shadow:0 0 0 5px #D6E2F8;flex:0 0 auto}'
       '.sv-tools{margin-left:auto;display:flex;align-items:center;gap:2px}'
       '.sv-tool{position:relative;display:inline-flex;align-items:center;justify-content:center;width:42px;height:42px;border-radius:12px;color:#14223D!important;text-decoration:none!important}'
       '.sv-tool:hover{background:#EEF3FA}.sv-tool:focus-visible{outline:3px solid #1F5FCC;outline-offset:1px}'
       '.sv-tool svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}'
       '.sv-aa{font:800 18px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;letter-spacing:-.02em}.sv-aa small{font-size:13px}'
       '.sv-badge{position:absolute;top:2px;right:0;min-width:18px;height:18px;border-radius:9px;background:#B4421A;color:#fff;font:700 11px/18px -apple-system,Segoe UI,Roboto,Arial,sans-serif;padding:0 4px;text-align:center}'
       '[data-theme=dark] header.sv-hd{background:#0F1726;border-bottom-color:#22304A}[data-theme=dark] .sv-logo{color:#E7ECF5!important}[data-theme=dark] .sv-tool{color:#E7ECF5!important}[data-theme=dark] .sv-tool:hover{background:#1A2538}'
       '@media (max-width:640px){.sv-in{padding:0 16px;min-height:59px}.sv-logo{font-size:24px;gap:6px}.sv-logo i{width:14px;height:14px;box-shadow:0 0 0 4px #D6E2F8}.sv-tools{gap:0}.sv-tool{width:45px;height:42px}}'
       '@media (max-width:380px){.sv-in{padding:0 10px 0 10px}.sv-logo{font-size:20px;gap:5px}.sv-tool{width:36px}}'
       'html{scroll-padding-bottom:110px}body footer.sfoot{padding-bottom:92px!important}iframe:focus,iframe:focus-visible{outline:3px solid #1F5FCC;outline-offset:2px}main input[type=checkbox],main input[type=radio]{width:24px;height:24px}'
       '@media (max-width:400px){html[data-svz=xl] .sv-in{padding:0 8px;gap:4px}html[data-svz=xl] .sv-logo{font-size:18px;gap:4px}html[data-svz=xl] .sv-tool{width:28px}html[data-svz=l] .sv-tool{width:32px}}'
       '.sv-tool.sv-on::after{content:"";position:absolute;right:7px;bottom:8px;width:9px;height:9px;border-radius:50%;background:#1E7A4C;box-shadow:0 0 0 2px #fff}'
       '.sv-ask{position:fixed;right:16px;bottom:calc(20px + env(safe-area-inset-bottom));z-index:55;display:inline-flex;align-items:center;min-height:42px;padding:0 18px;border-radius:999px;background:#1F5FCC!important;color:#fff!important;font:700 14.5px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;text-decoration:none!important;box-shadow:0 6px 20px rgba(14,26,43,.28);transition:transform .25s ease,opacity .25s ease}'
       '.sv-ask:focus-visible{outline:3px solid #0E1A2B;outline-offset:2px}.sv-ask.sv-away{transform:translateY(140%);opacity:0;pointer-events:none}@media (prefers-reduced-motion:reduce){.sv-ask{transition:none}}@media (max-width:640px){.sv-ask{right:12px}}@media print{.sv-ask{display:none}}'
       '</style>')


def header(root=''):
    h = (root or '') + './'
    return ('<header class="sv-hd"><div class="sv-in"><a class="sv-logo" href="' + h + '" aria-label="Sanivius home"><i aria-hidden="true"></i>Sanivius</a><nav class="sv-tools" aria-label="Sanivius tools">'
            '<a class="sv-tool sv-aa" href="' + h + '#textsize" data-svsize="1" aria-label="Text size" title="Text size"><span aria-hidden="true">A<small>A</small></span></a>'
            '<a class="sv-tool" href="' + h + '#language" aria-label="Language / Idioma" title="Language"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg></a>'
            '<a class="sv-tool" href="' + h + '#alert-signup" data-svmail="1" aria-label="Get the daily email" title="Daily email"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5.5" width="18" height="13" rx="2.2"/><path d="m3.8 7 8.2 6 8.2-6"/></svg></a>'
            '<a class="sv-tool" href="' + h + '#notify" aria-label="Notifications" title="Notifications"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0-6 6v3.5L4.5 15v1.5h15V15L18 12.5V9a6 6 0 0 0-6-6zM10 18.5a2 2 0 0 0 4 0"/></svg><span class="sv-badge" hidden></span></a>'
            '</nav></div></header>')


def head_extra(root=''):
    return CSS + '<script src="' + (root or '') + 'sub.js" defer></script>'


PAGES = ['about', 'card', 'data', 'feeds', 'methodology', 'partners', 'privacy', 'pro', 'terms', 'unsubscribe']

if __name__ == '__main__':
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
    for name in PAGES:
        p = os.path.join(base, name + '.html'); s = open(p, encoding='utf-8').read()
        s2 = re.sub(r'<header[\s>].*?</header>', lambda m: header(), s, count=1, flags=re.S) if re.search(r'<header[\s>]', s) else s.replace('<body>', '<body>' + header(), 1)
        if 'site header: same as Home' not in s2: s2 = s2.replace('</head>', head_extra() + '</head>', 1)
        if s2 != s: open(p, 'w', encoding='utf-8').write(s2); print('header:', name)

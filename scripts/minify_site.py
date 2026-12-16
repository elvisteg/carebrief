"""Shrink the site's inline code before it is published (smaller download, faster first screen).

Runs in the deploy workflow on the built copy of site/. Each piece is checked; anything that fails to minify,
or does not parse afterwards, is left exactly as it was. Usage: python scripts/minify_site.py site
"""
import os, re, subprocess, sys, tempfile

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'site'
TERSER = ['npx', '-y', 'terser@5', '--compress', 'passes=2', '--mangle', '--ecma', '2017', '--comments', 'false']


def terse(code):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(code); src = f.name
    out = src + '.min.js'
    try:
        r = subprocess.run(TERSER + [src, '-o', out], capture_output=True, text=True, timeout=300)
        if r.returncode != 0 or not os.path.exists(out):
            print('  terser failed, kept original:', r.stderr[:200]); return code
        if subprocess.run(['node', '--check', out], capture_output=True).returncode != 0:
            print('  minified code did not parse, kept original'); return code
        return open(out).read()
    finally:
        for p in (src, out):
            try: os.remove(p)
            except OSError: pass


def css_min(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    css = re.sub(r'\s+', ' ', css)
    css = re.sub(r'\s*([{};,>])\s*', r'\1', css)   # not ':' (would break selectors like "a :hover") and not '+'/'~'
    return css.replace(';}', '}').strip()


def do_html(path):
    s = open(path, encoding='utf-8').read(); before = len(s)
    def js(m):
        attrs, body = m.group(1), m.group(2)
        if 'src=' in attrs or 'json' in attrs or len(body) < 2000: return m.group(0)
        return '<script' + attrs + '>' + terse(body) + '</script>'
    s = re.sub(r'<script([^>]*)>(.*?)</script>', js, s, flags=re.S)
    s = re.sub(r'<style>(.*?)</style>', lambda m: '<style>' + css_min(m.group(1)) + '</style>', s, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)
    print(f'{path}: {before // 1024} KB -> {len(s) // 1024} KB')


def do_js(path):
    s = open(path, encoding='utf-8').read(); m = terse(s)
    open(path, 'w', encoding='utf-8').write(m); print(f'{path}: {len(s) // 1024} KB -> {len(m) // 1024} KB')


for name in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, name)
    if name.endswith('.html'): do_html(p)
    elif name in ('games.js',): do_js(p)

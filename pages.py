"""Static pages generated on every run: one page per US state or territory, and a sitemap.

Each state page is a copy of site/index.html that opens on that state (meta sanivius-state) and loads its data
from two folders up (meta sanivius-root), so it has its own address: /states/texas/.
"""
import html
import os
import re
from pathlib import Path

from signals import US_JURISDICTIONS

SITE_URL = os.environ.get("SITE_URL", "https://sanivius.com/").rstrip("/") + "/"
ROOT_LINKS = ("about.html#install", "about.html", "privacy.html", "terms.html", "methodology.html", "feeds.html", "partners.html", "alerts.xml", "manifest.webmanifest",
              "icons/favicon-32.png", "icons/apple-touch-icon.png", "./")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def state_page(template, state, root="../../"):
    title = f"{state} health threats – Sanivius"
    desc = (f"Health threats in {state} right now: outbreaks, CDC wastewater and ER signals, recalls and health scams, "
            "each labeled by how well it is confirmed.")
    out = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", template, count=1, flags=re.S)
    out = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(desc)}">', out, count=1)
    extra = (f'<meta name="sanivius-state" content="{html.escape(state)}">\n<meta name="sanivius-root" content="{root}">\n'
             f'<link rel="canonical" href="{SITE_URL}states/{slug(state)}/">\n')
    out = out.replace("</title>", "</title>\n" + extra, 1)
    out = out.replace('title="Sanivius: US health alerts" href="https://sanivius.com/feeds/us.xml"',
                      f'title="Sanivius: {html.escape(state)} health alerts" href="{SITE_URL}feeds/{slug(state)}.xml"')
    out = out.replace('href="feeds.html"', f'href="{root}feeds.html?state={slug(state)}"')
    for link in ROOT_LINKS:
        out = out.replace(f'href="{link}"', f'href="{root}{"" if link == "./" else link}"')
    out = out.replace('src="us-states.js"', f'src="{root}us-states.js"')
    return out


def write_state_pages(site):
    site = Path(site)
    template = (site / "index.html").read_text()
    for st in US_JURISDICTIONS:
        d = site / "states" / slug(st)
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(state_page(template, st))
    urls = [SITE_URL, SITE_URL + "methodology.html", SITE_URL + "about.html", SITE_URL + "terms.html", SITE_URL + "partners.html", SITE_URL + "feeds.html"] + [f"{SITE_URL}states/{slug(s)}/" for s in US_JURISDICTIONS]
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    return len(US_JURISDICTIONS)

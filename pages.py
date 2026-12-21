"""Static pages generated on every run: one page per US state or territory, and a sitemap.

Each state page is a copy of site/index.html that opens on that state (meta sanivius-state) and loads its data
from two folders up (meta sanivius-root), so it has its own address: /states/texas/.
"""
import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from signals import US_JURISDICTIONS

SITE_URL = os.environ.get("SITE_URL", "https://sanivius.com/").rstrip("/") + "/"
ROOT_LINKS = ("about.html#install", "about.html", "privacy.html", "terms.html", "methodology.html", "feeds.html", "partners.html", "pro.html", "card.html", "display.html", "alerts.xml", "manifest.webmanifest",
              "icons/favicon-32.png", "icons/apple-touch-icon.png", "./")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


OUTLOOK_WORD = {"rise": "rising", "may_rise": "may rise", "peak": "peaking", "steady": "steady", "ease": "easing"}
SEO_RE = re.compile(r"<!--SEO-->.*?<!--/SEO-->", re.S)


def _when(iso):
    try:
        from zoneinfo import ZoneInfo
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        return d.strftime("%b %-d, %Y, %-I:%M %p") + " ET"
    except (ValueError, TypeError, ImportError):
        return ""


def seo_section(state, wd, items, root, grades=None):
    """Visible, crawlable summary for Home (state=None) or one state page: the same numbers as the Today card,
    the 2-week outlook, the latest alerts and links to every state. Rebuilt with the data every 30 minutes."""
    e = html.escape
    place = state or "the US"
    s0 = ((wd or {}).get("states") or {}).get(state) if state else (wd or {}).get("us")
    if state and s0 is None and wd:
        s0 = {"alerts": 0, "high": 0, "resp": (wd.get("us") or {}).get("resp", [])}
    out = [f'<h2 id="seo-h">Health threats in {e(place)} today</h2>' if state else '<h2 id="seo-h">US health threats today</h2>']
    if s0:
        n, hi = s0.get("alerts", 0), s0.get("high", 0)
        line = (f"{n} health {'alert' if n == 1 else 'alerts'} in {e(place)} in the last 24 hours"
                + (f", {hi} of them high-risk." if hi else ".")) if n else f"No new health alerts in {e(place)} in the last 24 hours."
        resp = [f"{e(v['virus'])} {OUTLOOK_WORD.get(v.get('outlook'), 'steady')}" for v in (s0.get("resp") or [])[:3] if v.get("virus")]
        if resp:
            line += " Next 2 weeks, from CDC data: " + ", ".join(resp) + "."
        when = _when((wd or {}).get("updated"))
        out.append(f'<p class="meta">{line}' + (f" Updated {e(when)}." if when else "") + "</p>")
    else:
        out.append('<p class="meta">Outbreaks, recalls, safety notices, severe weather and health scams, updated about every 30 minutes.</p>')
    if state and grades:
        import report_card
        out.append(summary_html(state, grades))
        out.append(report_card.card_html(state, grades, root))
    if items:
        out.append(f"<h3>Latest alerts in {e(place)}</h3><ul class=\"seoalerts\">")
        for i in items[:6]:
            d = _when(i.get("published")).split(",")[0]
            where = ", ".join((i.get("states") or [])[:2]) or "Nationwide"
            out.append(f'<li><a href="#item={e(i["id"])}">{e(i.get("title") or "")}</a>'
                       f'<span class="meta">{e(where)} · {e(i.get("source") or "")}{" · " + e(d) if d else ""}</span></li>')
        out.append("</ul>")
    feed = f"feeds.html?state={slug(state)}" if state else "feeds.html"
    out.append(f'<p class="meta">Follow {e(place)} alerts: <a href="{root}{feed}">RSS feed</a> · <button type="button" class="linkbtn" data-nlopen="1">daily email</button></p>')
    links = "".join(f'<li><a href="{root}states/{slug(x)}/">{e(x)}</a></li>' for x in US_JURISDICTIONS if x != state)
    out.append(f'<details class="seost"><summary>{"Other states" if state else "Choose a state"}</summary><ul class="seostates">{links}</ul></details>')
    return "<!--SEO-->" + "".join(out) + "<!--/SEO-->"


TODAY_RE = re.compile(r'<section id="today" class="today"[^>]*>.*?</section>', re.S)
OUT_WORD = {"rise": ("Rising", " hi"), "may_rise": ("May rise", " hi"), "peak": ("Peaking", " hi"), "steady": ("Steady", ""), "ease": ("Easing", " lo")}


def today_html(state, wd, grades=None):
    """The Today card as plain HTML with the current numbers, same markup and classes as todayHtml() in the app."""
    e = html.escape
    s0 = ((wd or {}).get("states") or {}).get(state) if state else (wd or {}).get("us")
    if not s0:
        return None
    place = state or "the US"
    n, hi = s0.get("alerts", 0), s0.get("high", 0)
    if hi:
        dot, line = "alert", f"{hi} high-risk health {'alert' if hi == 1 else 'alerts'} in {place} in the last 24 hours"
    elif n:
        dot, line = "watch", f"{n} new health {'alert' if n == 1 else 'alerts'} in {place} in the last 24 hours"
    else:
        dot, line = "", f"No new health alerts in {place} in the last 24 hours"
    resp = {v.get("virus"): v.get("outlook") for v in (s0.get("resp") or (wd or {}).get("us", {}).get("resp") or [])}
    stats = "".join(f'<span class="tdst"><span class="tdv">{name}</span><b class="tdo{OUT_WORD.get(resp.get(k), ("Steady", ""))[1]}">{OUT_WORD.get(resp.get(k), ("Steady", ""))[0]}</b></span>'
                    for k, name in (("Influenza", "Flu"), ("Flu", "Flu"), ("COVID-19", "COVID-19"), ("RSV", "RSV")) if k in resp)
    g = ((grades or {}).get("states") or {}).get(state) if state else None
    grade = (f'<span class="tdgrade"><b class="rcg rc{g["grade"]}" aria-hidden="true">{g["grade"]}</b>Health grade</span>' if g and g.get("grade") else "")
    when = _when((wd or {}).get("updated"))
    if not state:  # Home: the welcome card, same as todayHtml() before a state is chosen
        return ('<section id="today" class="today" aria-labelledby="today-h" aria-live="polite">'
                '<h2 id="today-h" class="tdline tdhead">Health alerts for where you live</h2>'
                '<p class="tdsub">Outbreaks, recalls, severe weather and health scams, in plain words. Free, no ads, no sign-up.</p>'
                '<p class="tdpl">Choose your state to start</p><span class="tdsel tdbig" style="display:flex;align-items:center">Select your state</span>'
                '<div class="tdrow"><span class="tdnote">Or look at the whole country:</span><a class="tdgo" href="#alerts">US alerts today</a></div>'
                f'<p class="tdnote tdnx">Next 2 weeks:</p><div class="tdstats">{stats}</div>'
                f'<p class="tdfoot">Outlook from CDC data{" · updated " + e(when) if when else ""}</p></section>')
    return ('<section id="today" class="today" aria-labelledby="today-h" aria-live="polite"><div class="tdtop"><span class="tdk">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>'
            f'<span class="tdsel" style="display:inline-block">{e(state or "United States")}</span></span></div>'
            f'<h2 id="today-h" class="tdline"><i class="tddot {dot}" aria-hidden="true"></i>{e(line)}</h2>'
            f'<div class="tdrow">{grade}<span class="tdnote">Next 2 weeks:</span></div><div class="tdstats">{stats}</div>'
            f'<p class="tdfoot">Outlook from CDC data{" · updated " + e(when) if when else ""}</p></section>')


def summary_html(state, grades):
    """One plain paragraph per state built from its report card: different numbers and wording on every state page."""
    e = html.escape
    g = ((grades or {}).get("states") or {}).get(state) if state else None
    if not g or not g.get("grade"):
        return ""
    import report_card
    sj = g.get("subjects") or {}
    d = lambda k: (sj.get(k) or {}).get("detail") or ""
    parts = [f"<b>{e(state)} right now:</b> health threat grade {g['grade']} ({report_card.WORD[g['grade']].lower()} threat level)."]
    if d("resp") and "No CDC" not in d("resp"):
        parts.append(f"Flu, COVID-19 and RSV: {e(d('resp'))}.")
    parts.append("Outbreaks reaching the state: " + (e(d("outbreaks")) if d("outbreaks") != "None confirmed" else "none confirmed") + ".")
    parts.append(f"Health alerts: {e(d('alerts'))[:1].lower() + e(d('alerts'))[1:]}. Severe weather: {e(d('weather'))[:1].lower() + e(d('weather'))[1:]}.")
    if d("outlook") and d("outlook") != "No forecast":
        parts.append(f"Next 2 weeks: {e(d('outlook'))}.")
    return '<p class="seosum">' + " ".join(parts) + "</p>"


def stamp(html_text, updated):
    """Header date chip: the data's update time instead of "Loading…" (the app replaces it on load)."""
    w = _when(updated)
    return html_text.replace('<span id="updated">Loading…</span>', f'<span id="updated">Updated {html.escape(w)}</span>', 1) if w else html_text


def page_ld(state, url, updated):
    """Structured data: who publishes the site, what the page is about and when it last changed."""
    org = {"@type": "Organization", "@id": SITE_URL + "#org", "name": "Sanivius", "url": SITE_URL, "logo": SITE_URL + "icons/icon-512.png", "email": "hello@sanivius.com"}
    site = {"@type": "WebSite", "@id": SITE_URL + "#site", "name": "Sanivius", "url": SITE_URL, "inLanguage": "en-US", "publisher": {"@id": SITE_URL + "#org"},
            "description": "Free US health threat alerts by state: outbreaks, recalls, safety notices, weather and health scams, each labeled by how well it is confirmed."}
    page = {"@type": "WebPage", "@id": url + "#page", "url": url, "isPartOf": {"@id": SITE_URL + "#site"}, "publisher": {"@id": SITE_URL + "#org"},
            "inLanguage": "en-US", "name": f"{state} health threats today" if state else "US health threats today",
            "about": {"@type": "State", "name": state, "containedInPlace": {"@type": "Country", "name": "United States"}} if state else {"@type": "Country", "name": "United States"}}
    if updated:
        page["dateModified"] = updated
    graph = [org, site, page]
    if state:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Sanivius", "item": SITE_URL},
            {"@type": "ListItem", "position": 2, "name": f"{state} health threats", "item": url}]})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}) + "</script>"


_UPDATED = {}


def state_page(template, state, root="../../", seo=None, today=None):
    title = f"{state} health threats – Sanivius"
    desc = (f"Health threats in {state} right now: outbreaks, CDC wastewater and ER signals, recalls and health scams, "
            "each labeled by how well it is confirmed.")
    url = f"{SITE_URL}states/{slug(state)}/"
    out = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", template, count=1, flags=re.S)
    out = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(desc)}">', out, count=1)
    out = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', out, count=1)
    out = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', out, count=1)
    out = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{html.escape(title)}">', out, count=1)
    out = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{html.escape(desc)}">', out, count=1)
    out = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: page_ld(state, url, _UPDATED.get("t")), out, count=1, flags=re.S)
    out = out.replace('<h1 class="sr">Sanivius: health threats near you</h1>', f'<h1 class="sr">{html.escape(state)} health threats today</h1>', 1)
    extra = (f'<meta name="sanivius-state" content="{html.escape(state)}">\n<meta name="sanivius-root" content="{root}">\n')
    if 'rel="canonical"' not in out:
        extra += f'<link rel="canonical" href="{url}">\n'
    out = out.replace("</title>", "</title>\n" + extra, 1)
    out = out.replace('title="Sanivius: US health alerts" href="https://sanivius.com/feeds/us.xml"',
                      f'title="Sanivius: {html.escape(state)} health alerts" href="{SITE_URL}feeds/{slug(state)}.xml"')
    out = out.replace('href="feeds.html"', f'href="{root}feeds.html?state={slug(state)}"')
    if today:
        out = TODAY_RE.sub(lambda m: today, out, count=1)
    out = stamp(out, _UPDATED.get("t"))
    if seo:
        out = SEO_RE.sub(lambda m: seo, out, count=1)
    else:
        out = out.replace('href="states/', f'href="{root}states/')
    for link in ROOT_LINKS:
        out = out.replace(f'href="{link}"', f'href="{root}{"" if link == "./" else link}"')
    out = out.replace('src="us-states.js"', f'src="{root}us-states.js"')
    return out


def _seo_data(site):
    """Widget numbers and the latest alerts (same rules as the RSS feeds); empty if the data files are missing."""
    try:
        wd = json.loads((site / "widget.json").read_text())
    except (OSError, ValueError):
        wd = None
    try:
        import rss_feeds
        news = json.loads((site / "news.json").read_text())
        every = rss_feeds.pool(news)
        top = [i for i in every if rss_feeds.in_top_list(i)]
    except Exception:  # noqa: BLE001
        every, top = [], []
    return wd, every, top


def _today():
    """Home and state pages change every run, so their sitemap date is today (UTC)."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _grades(site):
    try:
        return json.loads((site / "grades.json").read_text())
    except (OSError, ValueError):
        return None


def write_state_pages(site):
    site = Path(site)
    template = (site / "index.html").read_text()
    wd, every, top = _seo_data(site)
    grades = _grades(site)
    _UPDATED["t"] = (wd or {}).get("updated")
    if wd or top:  # Home: the US summary, rebuilt in place (the build copy only; the repo keeps the plain template)
        home = SEO_RE.sub(lambda m: seo_section(None, wd, top, "", grades), template, count=1)
        th = today_html(None, wd, grades)
        if th:
            home = TODAY_RE.sub(lambda m: th, home, count=1)
        home = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: page_ld(None, SITE_URL, _UPDATED.get("t")), home, count=1, flags=re.S)
        (site / "index.html").write_text(stamp(home, _UPDATED.get("t")))
    for st in US_JURISDICTIONS:
        d = site / "states" / slug(st)
        d.mkdir(parents=True, exist_ok=True)
        mine = [i for i in top if st in (i.get("states") or [])]
        mine += [i for i in every if i.get("kind") == "Outbreak notice" and i.get("official") and st in (i.get("states") or []) and i not in mine]
        mine.sort(key=lambda i: i.get("published") or "", reverse=True)
        seo = seo_section(st, wd, mine, "../../", grades) if (wd or top) else None
        (d / "index.html").write_text(state_page(template, st, seo=seo, today=today_html(st, wd, grades)))
    urls = [SITE_URL, SITE_URL + "methodology.html", SITE_URL + "about.html", SITE_URL + "terms.html", SITE_URL + "partners.html", SITE_URL + "pro.html", SITE_URL + "card.html", SITE_URL + "display.html", SITE_URL + "feeds.html"] + [f"{SITE_URL}states/{slug(s)}/" for s in US_JURISDICTIONS]
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{u}</loc>" + (f"<lastmod>{_today()}</lastmod>" if (u == SITE_URL or "/states/" in u) else "") + "</url>\n" for u in urls) + "</urlset>\n")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    return len(US_JURISDICTIONS)

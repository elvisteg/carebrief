"""Search-friendly pages for what people look up: one page per official alert (recalls,
outbreak notices, drug safety, scams), per drug shortage and per disease outbreak, plus hub
pages. Written into the build copy of the site after the state pages, and added to the sitemap.

Only alerts from official agencies get a page: their notices are public records, and news
summaries stay inside the app.
"""
import json
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'scripts'))
import site_header
import re
from datetime import datetime, timedelta, timezone
from html import escape as e
from pathlib import Path

from pages import SITE_URL, slug, US_JURISDICTIONS

ALERT_KINDS = {"Recall", "Outbreak notice", "Drug and device safety", "Scam and fraud", "Care access"}
KIND_WORD = {"Recall": "Recall", "Outbreak notice": "Outbreak notice", "Drug and device safety": "Drug and device safety",
             "Scam and fraud": "Health scam warning", "Care access": "Care access"}
DO_DEFAULT = {
    "Recall": "Check the product name, lot number and dates against the notice. Stop using the product and follow the instructions for a refund, repair or disposal.",
    "Outbreak notice": "Follow your health department’s advice. Call a doctor if you have symptoms, and check whether vaccines or tests are recommended for you.",
    "Drug and device safety": "Don’t stop a medicine or device on your own. Read the notice and talk to your doctor or pharmacist about what it means for you.",
    "Scam and fraud": "Don’t share personal, insurance or payment details with unexpected callers, texts or emails. Report suspected fraud to the FTC at reportfraud.ftc.gov.",
    "Care access": "Call ahead before you go, and ask your doctor or pharmacy about other places to get care.",
}
SHORTAGE_URL = "https://dps.fda.gov/drugshortages"
FOOT = ('<footer class="sfoot"><div class="wrap"><p><a href=\"{r}./\">Home</a> · <a href=\"{r}guides/\">Blog</a> · <a href=\"{r}daily-email.html\">Daily email</a> · <a href=\"{r}pro.html\">Sanivius Pro</a> · <a href=\"{r}partners.html\">For organizations</a> · <a href=\"{r}about.html\">About</a> · <a href=\"{r}press.html\">Investors and press</a> · <a href=\"{r}methodology.html\">Sources and methods</a> · <a href=\"{r}feeds.html\">RSS feeds</a> · <a href=\"{r}display.html\">Lobby display</a> · <a href=\"{r}terms.html\">Terms</a> · <a href=\"{r}privacy.html\">Privacy</a> · <a href=\"mailto:hello@sanivius.com\">hello@sanivius.com</a><br>'
        'Not medical advice. Every alert links to its source.</p></div></footer>')
ZOOM = '<script>try{var t=localStorage.getItem("sanivius.theme");t=t?JSON.parse(t):(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");document.documentElement.setAttribute("data-theme",t==="dark"?"dark":"light");var z=+JSON.parse(localStorage.getItem("sanivius.size"));document.documentElement.style.setProperty("--zoom",z>=1.3?1.35:z>=1.2?1.25:1.15)}catch(e){}</script><style>body{zoom:var(--zoom,1.15)}</style>'  # same text size as the rest of the site (A/A button)
CSS = """footer.sfoot .wrap{max-width:1040px!important;width:auto!important;margin:0 auto!important;padding:0 32px!important;box-sizing:border-box!important}@media (max-width:640px){footer.sfoot .wrap{padding:0 16px!important}}@media (max-width:380px){footer.sfoot .wrap{padding:0 10px!important}}
*{box-sizing:border-box}body{margin:0;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#0E1A2B;background:#F7F9FC}
a{color:#1F5FCC}.wrap{max-width:760px;margin:0 auto;padding:0 18px}
header{background:#fff;border-bottom:1px solid #E3E8EF}header .wrap{display:flex;align-items:center;justify-content:space-between;min-height:56px}
.logo{display:inline-flex;align-items:center;gap:8px;font-weight:800;font-size:20px;color:#0E1A2B;text-decoration:none}.logo i{width:18px;height:18px;border-radius:50%;background:#2F6FDB;box-shadow:0 0 0 5px #D6E2F8}
.open{font-weight:700;font-size:15px;text-decoration:none;border:1px solid #CBD5E1;border-radius:999px;padding:8px 14px;color:#0E1A2B;background:#fff}
main{padding:22px 0 34px}.crumbs{font-size:14px;color:#586577;margin:0 0 10px}.crumbs a{color:inherit}
h1{font-size:28px;line-height:1.25;margin:0 0 8px}h2{font-size:19px;margin:26px 0 8px}
.meta{color:#586577;font-size:14.5px;margin:0 0 16px}.tag{display:inline-block;font-size:13px;font-weight:700;background:#EEF2F7;border-radius:999px;padding:2px 10px;margin:0 6px 6px 0}
.card{background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:14px 18px;margin:0 0 14px}.do{border-left:4px solid #2F6FDB}
ul.list{list-style:none;padding:0;margin:0}ul.list li{padding:11px 0;border-top:1px solid #E3E8EF}ul.list li:first-child{border-top:0}ul.list a{font-weight:700;text-decoration:none;color:#0E1A2B}ul.list a:hover{text-decoration:underline}
ul.list small{display:block;color:#586577;font-size:13.5px}.states a{margin-right:10px;white-space:nowrap}.src{font-size:15px}
footer.sfoot{border-top:1px solid #E3E8EF;padding:20px 0;font-size:13px;line-height:1.9;color:#586577}footer.sfoot p{margin:0}footer.sfoot a{color:inherit;text-decoration:underline}
@media (max-width:480px){h1{font-size:24px}}"""


def _date(iso):
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).strftime("%B %-d, %Y")
    except (ValueError, TypeError):
        return ""


def _page(path, title, desc, body, crumbs, ld, root):
    url = SITE_URL + path
    crumb_html = " › ".join(f'<a href="{root}{p}">{e(t)}</a>' if p is not None else e(t) for t, p in crumbs)
    items = [{"@type": "ListItem", "position": i + 1, "name": t, "item": SITE_URL + (p if p is not None else path)} for i, (t, p) in enumerate(crumbs)]
    lds = [ld, {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}]
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)} – Sanivius</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="article">'
            f'<meta property="og:image" content="{SITE_URL}icons/og.png"><meta name="twitter:card" content="summary_large_image">'
            f'<link rel="icon" href="{root}icons/favicon-32.png"><link rel="apple-touch-icon" href="{root}icons/apple-touch-icon.png">'
            f'<style>{CSS}</style>' + ZOOM + "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds) +
            site_header.head_extra(root) + f'</head><body>' + site_header.header(root) + f''
            f'<main><div class="wrap"><p class="crumbs">{crumb_html}</p>{body}</div></main>{FOOT.format(r=root)}</body></html>\n')


def _states_html(states, root):
    return " ".join(f'<a href="{root}states/{slug(s)}/">{e(s)}</a>' for s in states if s in US_JURISDICTIONS)


def alert_slug(i):
    return (slug(i.get("title") or "alert")[:70].rstrip("-") or "alert") + "-" + str(i.get("id") or "")[:6]


def alert_page(i, root="../../"):
    kind = i.get("kind") or "Alert"
    states = [s for s in (i.get("states") or []) if s in US_JURISDICTIONS]
    where = ", ".join(states[:3]) + (" and more" if len(states) > 3 else "") if states else "Nationwide"
    date = _date(i.get("published"))
    summary = (i.get("summary") or "").strip()
    do = (i.get("action") or "").strip() or DO_DEFAULT.get(kind, "Read the full notice and follow its instructions.")
    hub = ("Recalls", "recalls/") if kind == "Recall" else ("Outbreaks", "outbreaks/") if kind == "Outbreak notice" else None
    tags = [KIND_WORD.get(kind, kind), where] + (["Official source"] if i.get("official") else [])
    if i.get("units"):
        tags.append(f"{int(i['units']):,} units")
    body = (f'<h1>{e(i.get("title") or "")}</h1><p class="meta">{e(i.get("source") or "")}{" · " + e(date) if date else ""}</p>'
            + "".join(f'<span class="tag">{e(t)}</span>' for t in tags)
            + (f'<div class="card"><p style="margin:0">{e(summary)}</p></div>' if summary else "")
            + f'<div class="card do"><h2 style="margin-top:0">What to do</h2><p style="margin:0">{e(do)}</p></div>'
            + (f'<p class="src"><a href="{e(i.get("url") or "")}" rel="nofollow noopener">Read the full notice from {e(i.get("source") or "the agency")}</a></p>' if i.get("url") else "")
            + (f'<h2>Where</h2><p class="states">{_states_html(states, root)}</p>' if states else "")
            + f'<p><a href="{root}#item={e(str(i.get("id") or ""))}">See this alert in Sanivius</a>, with related alerts for your state.</p>')
    t = i.get("title") or ""
    short = t if len(t) <= 60 else t[:58].rsplit(" ", 1)[0] + "…"
    crumbs = [("Sanivius", "")] + ([hub] if hub else []) + [(short, None)]
    desc = (summary or i.get("title") or "")[:155]
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": i.get("title"), "description": desc, "datePublished": i.get("published"),
          "about": KIND_WORD.get(kind, kind), "isBasedOn": i.get("url"), "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL}}
    return _page(f"alerts/{alert_slug(i)}/", i.get("title") or "Alert", desc, body, crumbs, ld, root)


def shortage_page(d, related, root="../../"):
    name, avail, since, area = d.get("name") or "", d.get("avail") or "Limited", d.get("since") or "", d.get("for") or ""
    status = "Unavailable" if avail.lower().startswith("unavail") else "In short supply"
    body = (f'<h1>{e(name)} shortage</h1><p class="meta">Status from the FDA drug shortage list{" · listed since " + e(_date(since)) if since else ""}</p>'
            f'<span class="tag">{e(status)}</span>' + (f'<span class="tag">{e(area)}</span>' if area else "")
            + f'<div class="card"><p style="margin:0">The FDA lists <b>{e(name)}</b> as <b>{e(avail.lower())}</b>. Pharmacies may have trouble filling some strengths or forms, and supply can change week to week.</p></div>'
            '<div class="card do"><h2 style="margin-top:0">What to do</h2><ul style="margin:0;padding-left:18px">'
            '<li>Don’t stop or change a medicine on your own.</li><li>Ask your pharmacist whether another strength, form or maker is available, and whether other pharmacies have it.</li>'
            '<li>Ask for your refill a few days early.</li><li>If nothing is available, ask your doctor about alternatives.</li></ul></div>'
            f'<p class="src"><a href="{SHORTAGE_URL}" rel="nofollow noopener">Check the FDA drug shortage database</a></p>'
            + (f'<h2>Other shortages in {e(area)}</h2><ul class="list">' + "".join(f'<li><a href="{root}shortages/{slug(x["name"])}/">{e(x["name"])}</a><small>{e(x.get("avail") or "")}</small></li>' for x in related[:8]) + "</ul>" if related else ""))
    desc = f"{name} is {avail.lower()} according to the FDA drug shortage list. What it means and what to ask your pharmacist."[:155]
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f"{name} shortage", "description": desc, "about": {"@type": "Drug", "name": name},
          "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL}}
    return _page(f"shortages/{slug(name)}/", f"{name} shortage", desc, body, [("Sanivius", ""), ("Drug shortages", "shortages/"), (name, None)], ld, root)


def group_outbreaks(events):
    by = {}
    for ev in events or []:
        if ev.get("country") != "United States" or not ev.get("disease"):
            continue
        g = by.setdefault(ev["disease"], {"disease": ev["disease"], "states": [], "trend": "", "level": "", "cases": None, "first_seen": None, "why": [], "items": []})
        for s in ev.get("states") or ([ev["state"]] if ev.get("state") else []):
            if s in US_JURISDICTIONS and s not in g["states"]:
                g["states"].append(s)
        rank = {"Rising": 3, "New": 2, "Steady": 1}
        if rank.get(ev.get("trend"), 0) > rank.get(g["trend"], 0):
            g["trend"] = ev.get("trend")
        if ev.get("level") == "Confirmed" or not g["level"]:
            g["level"] = ev.get("level") or g["level"]
        f = ev.get("figures") or {}
        if f.get("cases") and (not g["cases"] or f["cases"] > g["cases"]["cases"]):
            g["cases"] = f
        fs = ev.get("first_seen")
        if fs and (not g["first_seen"] or fs < g["first_seen"]):
            g["first_seen"] = fs
        if ev.get("why") and ev["why"] not in g["why"]:
            g["why"].append(ev["why"])
        seen = {x.get("url") for x in g["items"]}
        g["items"] += [x for x in (ev.get("items") or []) if isinstance(x, dict) and x.get("official") and x.get("url") not in seen]
    return sorted(by.values(), key=lambda g: (-len(g["states"]), g["disease"]))


def outbreak_page(g, alerts_by_id, root="../../"):
    d, states = g["disease"], g["states"]
    c = g["cases"]
    reports = sorted(g["items"], key=lambda x: x.get("published") or "", reverse=True)[:8]
    def rep(x):  # our own page when we have one, otherwise the official notice
        mine = alerts_by_id.get(x.get("url"))
        href = f'{root}alerts/{alert_slug(mine)}/' if mine else e(x.get("url") or "")
        rel = "" if mine else ' rel="nofollow noopener"'
        return f'<li><a href="{href}"{rel}>{e(x.get("title") or "")}</a><small>{e(x.get("source") or "")} · {e(_date(x.get("published")))}</small></li>'

    body = (f'<h1>{e(d)} in the US</h1><p class="meta">{e(g["level"] or "Reported")}{" · " + e(g["trend"].lower()) if g["trend"] else ""}{" · first seen " + e(_date(g["first_seen"])) if g["first_seen"] else ""}</p>'
            + (f'<div class="card"><p style="margin:0"><b>{c["cases"]:,} cases</b> reported by {e(c.get("source") or "health officials")}{" as of " + e(_date(c.get("as_of"))) if c.get("as_of") else ""}.'
               + (f' <a href="{e(c["url"])}" rel="nofollow noopener">See the official count</a>.' if c.get("url") else "") + '</p></div>' if c else "")
            + (f'<h2>States with reports</h2><p class="states">{_states_html(states, root)}</p>' if states else "<p>Reported in the US. No specific state is named yet.</p>")
            + (f'<h2>Latest official notices</h2><ul class="list">' + "".join(rep(x) for x in reports) + "</ul>" if reports else "")
            + f'<div class="card do"><h2 style="margin-top:0">What to do</h2><p style="margin:0">{e(DO_DEFAULT["Outbreak notice"])}</p></div>'
            f'<p><a href="{root}">Open Sanivius</a> for alerts and the two-week outlook for your state.</p>')
    where = ", ".join(states[:3]) + (" and more" if len(states) > 3 else "")
    desc = (f"Where {d} is being reported in the US" + (f": {where}" if where else "") + (f". {c['cases']:,} cases reported by {c.get('source')}." if c else ".") + " Official notices and what to do.")[:155]
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f"{d} in the US", "description": desc, "about": {"@type": "MedicalCondition", "name": d},
          "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL}}
    return _page(f"outbreaks/{slug(d)}/", f"{d} in the US: where it’s spreading", desc, body, [("Sanivius", ""), ("Outbreaks", "outbreaks/"), (d, None)], ld, root)


def hub_page(kind, rows, root="../"):
    title, path, intro = {
        "recalls": ("Recalls this week", "recalls/", "Food, product, medicine and vehicle recalls from US agencies, newest first."),
        "shortages": ("Drug shortages in the US", "shortages/", "Medicines the FDA lists as in short supply or unavailable."),
        "outbreaks": ("Disease outbreaks in the US", "outbreaks/", "Outbreaks reported in the US, with the states involved and official counts."),
    }[kind]
    body = f'<h1>{e(title)}</h1><p class="meta">{e(intro)} Updated every 30 minutes.</p><ul class="list">' + "".join(
        f'<li><a href="{root}{href}">{e(t)}</a><small>{e(sub)}</small></li>' for t, href, sub in rows) + "</ul>"
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": intro, "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL}}
    return _page(path, title, intro, body, [("Sanivius", ""), (title, None)], ld, root)


def write_all(site, now=None):
    """Writes every page; returns (all page URLs, URLs new since the last run, for IndexNow)."""
    site = Path(site)
    now = now or datetime.now(timezone.utc)
    news = json.loads((site / "news.json").read_text())
    alerts = [i for i in news.get("items") or [] if i.get("category") == "Alerts" and i.get("kind") in ALERT_KINDS and i.get("official") and i.get("id") and i.get("title")
              and i.get("country") == "United States"]
    alerts.sort(key=lambda i: i.get("published") or "", reverse=True)
    by_id = {i["id"]: i for i in alerts}
    urls, fresh = [], []
    recent = now - timedelta(minutes=40)
    for i in alerts:
        p = site / "alerts" / alert_slug(i)
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text(alert_page(i))
        u = f"{SITE_URL}alerts/{alert_slug(i)}/"
        urls.append(u)
        try:
            if datetime.fromisoformat(i["published"].replace("Z", "+00:00")) >= recent:
                fresh.append(u)
        except (KeyError, ValueError, AttributeError):
            pass
    drugs = [d for d in (news.get("shortages") or {}).get("drugs") or [] if d.get("name")]
    for d in drugs:
        p = site / "shortages" / slug(d["name"])
        p.mkdir(parents=True, exist_ok=True)
        related = [x for x in drugs if x is not d and d.get("for") and x.get("for") == d.get("for")]
        (p / "index.html").write_text(shortage_page(d, related))
        urls.append(f"{SITE_URL}shortages/{slug(d['name'])}/")
    groups = group_outbreaks(news.get("events"))
    for g in groups:
        p = site / "outbreaks" / slug(g["disease"])
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text(outbreak_page(g, {i.get("url"): i for i in alerts if i.get("url")}))
        urls.append(f"{SITE_URL}outbreaks/{slug(g['disease'])}/")
    recalls = [i for i in alerts if i.get("kind") == "Recall"]
    hubs = {
        "recalls": [(i["title"], f"alerts/{alert_slug(i)}/", f'{i.get("source") or ""} · {_date(i.get("published"))}') for i in recalls[:60]],
        "shortages": [(f'{d["name"]} shortage', f'shortages/{slug(d["name"])}/', f'{d.get("avail") or ""}{" · " + d["for"] if d.get("for") else ""}') for d in sorted(drugs, key=lambda d: d["name"].lower())],
        "outbreaks": [(f'{g["disease"]} in the US', f'outbreaks/{slug(g["disease"])}/', ", ".join(g["states"][:4]) or "United States") for g in groups],
    }
    for k, rows in hubs.items():
        p = site / k
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text(hub_page(k, rows))
        urls.insert(0, f"{SITE_URL}{k}/")
    daily = now.hour == 11 and now.minute < 30  # hubs, shortages and outbreaks: one ping a day is plenty
    if daily:
        fresh += [u for u in urls if "/alerts/" not in u]
    gj = site / "guides" / "urls.json"
    if gj.exists():  # guides: announce on the day they're published or reviewed, and the day after
        try:
            g = json.loads(gj.read_text())
            age = (now.date() - datetime.fromisoformat(g["reviewed"]).date()).days
            if daily and 0 <= age <= 1:
                fresh += g["urls"]
        except (ValueError, KeyError, TypeError):
            pass
    _add_to_sitemap(site, urls)
    _link_from_state_pages(site, groups)
    (site / "indexnow.json").write_text(json.dumps({"generated": now.isoformat(), "urls": fresh}))
    return urls, fresh


def _add_to_sitemap(site, urls):
    sm = site / "sitemap.xml"
    if not sm.exists():
        return
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    extra = "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
    sm.write_text(sm.read_text().replace("</urlset>", extra + "</urlset>", 1))


def _link_from_state_pages(site, groups):
    """Crawlable links into the new pages, inside the pre-rendered summary that search engines read."""
    for st in US_JURISDICTIONS:
        f = site / "states" / slug(st) / "index.html"
        if not f.exists():
            continue
        mine = [g for g in groups if st in g["states"]]
        links = '<p class="meta">' + " · ".join(
            [f'<a href="../../outbreaks/{slug(g["disease"])}/">{e(g["disease"])} in the US</a>' for g in mine[:6]]
            + ['<a href="../../recalls/">Recalls this week</a>', '<a href="../../shortages/">Drug shortages</a>', '<a href="../../outbreaks/">All outbreaks</a>', '<a href="../../guides/">Family safety guides</a>', f'<a href="../../daily-email.html">Daily safety email for {e(st)}</a>']) + "</p>"
        html = f.read_text()
        if "<!--/SEO-->" in html:
            f.write_text(html.replace("<!--/SEO-->", links + "<!--/SEO-->", 1))
    home = site / "index.html"
    if home.exists() and "<!--/SEO-->" in home.read_text():
        h = home.read_text()
        home.write_text(h.replace("<!--/SEO-->", '<p class="meta"><a href="recalls/">Recalls this week</a> · <a href="shortages/">Drug shortages</a> · <a href="outbreaks/">Disease outbreaks</a></p><!--/SEO-->', 1))

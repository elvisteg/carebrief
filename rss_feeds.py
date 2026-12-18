"""RSS feeds anyone can follow in Feedly, Inoreader, Outlook, Slack or any news reader (site/feeds/).

  feeds/us.xml               Top alerts for the whole US
  feeds/<state-slug>.xml     Top alerts for one state, its official outbreak notices, and nationwide food and medicine recalls
  feeds/<topic>.xml          One topic for the whole US (food recalls, medicine and device safety, outbreaks, scams, weather)
  feeds/sanivius.opml        Every feed in one file, for readers that import a list

The feeds use the same rules as the site's Alerts > Top alerts (widget_data.top_alert), over the last 7 days, with the
same duplicate-story check, so a reader never sees something the site would hide. Each entry links back to the alert on
Sanivius (#item=<id>), where people get the plain-language "what to do", and names the original source.
"""
import html
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

from pages import SITE_URL, slug
from signals import US_JURISDICTIONS
from widget_data import _published, one_each, top_alert

WINDOW_HOURS = 7 * 24
MAX_ITEMS = 60
# Same extra rule as the site's Top alerts list: court and arrest stories are news, not alerts, unless they warn people.
COURT = re.compile(r"\b(sentenced|indicted|pleads? guilty|pleaded guilty|convicts?|convicted|charged|arrested|jury|lawsuit|settles?|settlement)\b", re.I)
FRAUDNEWS = re.compile(r"\b(fraud|prison|pardon(ed)?|suspects?|tosses|indictment|prosecutors?|task force)\b", re.I)
WARN = re.compile(r"\b(warn(s|ing)?|alert|beware|scam (call|text)s?|recall|outbreak|shortage)\b", re.I)
MEDS = {"Drugs and medical devices", "Drugs and supplements", "Cosmetics and personal care"}
US_AGENCY = re.compile(r"\b(FDA|CDC|MMWR|USDA|FSIS|CPSC|NHTSA|FTC|EPA|NIH|HHS|CMS|National Weather Service|NWS|FEMA)\b")
OUTBREAK_WORDS = re.compile(r"\b(outbreak|outbreaks|epidemic|pandemic|measles|cholera|ebola|marburg|mpox|avian influenza|h5n1|dengue|polio)\b", re.I)


def is_us(i):
    """Sanivius covers the US only: a US state, a US country tag, or an official notice from a US federal agency."""
    if i.get("states"):
        return True
    if i.get("country") == "United States":
        return True
    return not i.get("country") and bool(i.get("official")) and bool(US_AGENCY.search(i.get("source") or ""))


def in_top_list(i):
    """What the site's Top alerts list shows: outbreaks and unverified early signals live in Be aware instead."""
    return i.get("kind") not in ("Outbreak notice", "Early signal") and not OUTBREAK_WORDS.search(i.get("title") or "")

TOPICS = [
    ("food-recalls", "Food recalls", "Food recalls and food safety alerts across the US",
     lambda i: i.get("kind") == "Recall" and i.get("topic") == "Food"),
    ("medicine-device-safety", "Medicine and medical device safety", "Recalls and safety warnings for medicines, supplements and medical devices",
     lambda i: i.get("kind") == "Drug and device safety" or (i.get("kind") == "Recall" and i.get("topic") in MEDS)),
    ("outbreaks", "Outbreaks", "Disease outbreak notices from US health agencies",
     lambda i: i.get("kind") == "Outbreak notice" and i.get("official")),
    ("scams", "Health scams and fraud", "Health scams and fraud warnings",
     lambda i: i.get("kind") == "Scam and fraud"),
    ("weather-hazards", "Severe weather and hazards", "High-risk weather and environmental hazards",
     lambda i: i.get("kind") == "Natural hazard"),
]


def _nationwide(i):
    """Recalls and outbreak notices that name no state apply to everyone, so they go in every state's feed."""
    return not (i.get("states") or []) and i.get("official") and (
        (i.get("kind") == "Recall" and i.get("topic") in ({"Food"} | MEDS))
        or i.get("kind") == "Drug and device safety")


def pool(news, now=None):
    now = now or datetime.now(timezone.utc)
    items = [dict(i) for i in news.get("items", []) if top_alert(i, now, WINDOW_HOURS)]
    items = [i for i in items if i.get("risk") == "High" or WARN.search(i.get("title") or "")
             or not (COURT.search(i.get("title") or "") or FRAUDNEWS.search(i.get("title") or ""))]
    items = [i for i in one_each(items) if is_us(i)]
    items.sort(key=lambda i: _published(i) or now, reverse=True)
    return items


def _x(s):
    return html.escape(str(s or ""), quote=False)


def _entry(i, state_url):
    pub = _published(i)
    where = ", ".join((i.get("states") or [])[:4]) or "Nationwide"
    facts = " · ".join(x for x in (where, i.get("kind"), (i.get("risk") + " risk") if i.get("risk") else "", i.get("status"),
                                   "Official" if i.get("official") else "") if x)
    body = (f"<p>{html.escape(i.get('summary') or '')}</p>"
            f"<p><b>{html.escape(facts)}</b></p>"
            f"<p>Source: <a href=\"{html.escape(i.get('url') or '')}\">{html.escape(i.get('source') or 'original report')}</a> · "
            f"<a href=\"{html.escape(state_url)}\">More on Sanivius</a></p>"
            "<p>Sanivius is for information only and is not medical advice. In an emergency, call 911.</p>")
    link = f"{SITE_URL}?src=rss#item={i['id']}"
    cats = "".join(f"<category>{_x(c)}</category>" for c in [i.get("kind"), i.get("topic")] + (i.get("states") or [])[:6] if c)
    return (f"<item><title>{_x(i.get('title'))}</title><link>{_x(link)}</link>"
            f"<guid isPermaLink=\"false\">sanivius-{_x(i['id'])}</guid>"
            + (f"<pubDate>{format_datetime(pub)}</pubDate>" if pub else "")
            + f"<source url=\"{_x(SITE_URL)}\">{_x(i.get('source'))}</source>{cats}"
            f"<description>{_x(body)}</description></item>")


def _channel(path, title, desc, page_url, self_url, items, now):
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
             f"<title>{_x(title)}</title><link>{_x(page_url)}</link><description>{_x(desc)}</description>",
             f'<atom:link href="{_x(self_url)}" rel="self" type="application/rss+xml"/>',
             f"<language>en-us</language><ttl>30</ttl><lastBuildDate>{format_datetime(now)}</lastBuildDate>",
             f"<image><url>{_x(SITE_URL)}icons/icon-192.png</url><title>{_x(title)}</title><link>{_x(page_url)}</link></image>"]
    parts += [_entry(i, page_url) for i in items[:MAX_ITEMS]]
    parts.append("</channel></rss>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_feeds(news, site, now=None):
    """Write every feed; returns {"us": n, "states": n, "topics": n} for the log."""
    now = now or datetime.now(timezone.utc)
    d = Path(site) / "feeds"
    d.mkdir(parents=True, exist_ok=True)
    every = pool(news, now)
    items = [i for i in every if in_top_list(i)]
    _channel(d / "us.xml", "Sanivius: US health alerts", "Top health alerts across the US, each labeled by how well it is confirmed. Updated every 30 minutes.",
             SITE_URL, f"{SITE_URL}feeds/us.xml", items, now)
    outlines = [("Sanivius: US health alerts", "feeds/us.xml", SITE_URL)]
    for key, name, desc, test in TOPICS:
        _channel(d / f"{key}.xml", f"Sanivius: {name}", desc + ". Updated every 30 minutes.", SITE_URL, f"{SITE_URL}feeds/{key}.xml",
                 [i for i in every if test(i)], now)
        outlines.append((f"Sanivius: {name}", f"feeds/{key}.xml", SITE_URL))
    for st in US_JURISDICTIONS:
        page = f"{SITE_URL}states/{slug(st)}/"
        mine = [i for i in items if st in (i.get("states") or []) or _nationwide(i)]
        mine += [i for i in every if i.get("kind") == "Outbreak notice" and i.get("official") and st in (i.get("states") or []) and i not in mine]
        mine.sort(key=lambda i: _published(i) or now, reverse=True)
        _channel(d / f"{slug(st)}.xml", f"Sanivius: {st} health alerts",
                 f"Health alerts and official outbreak notices in {st}, plus nationwide food and medicine recalls. Updated every 30 minutes.",
                 page, f"{SITE_URL}feeds/{slug(st)}.xml", mine, now)
        outlines.append((f"Sanivius: {st}", f"feeds/{slug(st)}.xml", page))
    opml = ['<?xml version="1.0" encoding="UTF-8"?>', '<opml version="2.0"><head><title>Sanivius feeds</title></head><body>',
            '<outline text="Sanivius" title="Sanivius">']
    opml += [f'<outline type="rss" text="{html.escape(t)}" title="{html.escape(t)}" xmlUrl="{html.escape(SITE_URL + u)}" htmlUrl="{html.escape(p)}"/>'
             for t, u, p in outlines]
    opml.append("</outline></body></opml>")
    (d / "sanivius.opml").write_text("\n".join(opml) + "\n", encoding="utf-8")
    return {"us": len(items), "states": len(US_JURISDICTIONS), "topics": len(TOPICS)}


if __name__ == "__main__":
    import json
    import sys
    print(write_feeds(json.load(open(sys.argv[1] if len(sys.argv) > 1 else "site/news.json")), sys.argv[2] if len(sys.argv) > 2 else "site"))

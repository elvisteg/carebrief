#!/usr/bin/env python3
"""Fetch RSS/Atom feeds listed in feeds.json and write site/news.json.

Usage: python fetch_news.py [--feeds feeds.json] [--out site/news.json]
Stores only headline, short snippet, thumbnail URL and link; never full article text.
"""
import argparse
import hashlib
import os
import html
import json
import re
import socket
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.sax.saxutils import escape

import feedparser
try:
    from deep_translator import GoogleTranslator
except ImportError:  # translation is optional
    GoogleTranslator = None

USER_AGENT = "SaniviusBot/1.0 (news aggregator; links back to publishers)"
MAX_PER_FEED = 15
MAX_TOTAL = 150
MAX_AGE_DAYS = 3
SITE_URL = os.environ.get("SITE_URL", "https://sanivius.com/")
SNIPPET_CHARS = 220

# Simple keyword rules: the first match on the headline sets the tab.
# Anything that matches nothing keeps the feed's default category. Edit freely.
CATEGORY_RULES = [
    ("Alerts", r"\b(recall|recalls|recalled|safety alert|safety communication|warning letter|warning letters|market withdrawal)\b"),
    ("Insurance", r"\b(insurer|insurers|insurance|medicare|medicaid|payer|payers|premium|premiums|coverage|aca|marketplace)\b"),
    ("Drugs", r"\b(fda|drug|drugs|pharma|biotech|vaccine|vaccines|trial|approval|approves|gene therapy)\b"),
    ("Policy", r"\b(cms|hhs|congress|senate|house|bill|rule|rules|law|regulation|policy|court|budget)\b"),
    ("Health Tech", r"\b(ai|artificial intelligence|digital|app|telehealth|software|cyber|ehr|data|startup|wearable)\b"),
    ("Hospitals", r"\b(hospital|hospitals|health system|nurse|nurses|physician|physicians|clinic|clinics|staffing|rural)\b"),
]
RULES = [(name, re.compile(rx, re.I)) for name, rx in CATEGORY_RULES]


COUNTRIES = ["Afghanistan","Algeria","Angola","Argentina","Australia","Bangladesh","Bolivia","Brazil","Burundi","Cambodia","Cameroon","Canada","Chad","Chile","China","Colombia","Congo","Democratic Republic of the Congo","Cuba","Ecuador","Egypt","Ethiopia","France","Germany","Ghana","Guinea","Haiti","Honduras","India","Indonesia","Iran","Iraq","Italy","Japan","Kenya","Laos","Lebanon","Liberia","Madagascar","Malawi","Malaysia","Mali","Mexico","Mozambique","Myanmar","Nepal","Nigeria","Pakistan","Panama","Papua New Guinea","Paraguay","Peru","Philippines","Poland","Romania","Russia","Rwanda","Saudi Arabia","Senegal","Sierra Leone","Singapore","Somalia","South Africa","South Sudan","Spain","Sri Lanka","Sudan","Syria","Tanzania","Thailand","Uganda","Ukraine","United Kingdom","Vietnam","Yemen","Zambia","Zimbabwe","Gaza","Cote d'Ivoire","Cabo Verde","Dominican Republic","Guatemala","Venezuela","Turkey","Netherlands","Portugal","Greece","Bulgaria"]
COUNTRY_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, COUNTRIES), key=len, reverse=True)) + r")\b")
US_RE = re.compile(r"\b(United States|U\.S\.|US|CDC|HHS|state health department)\b|\b(Texas|California|Florida|New York|Ohio|Michigan|Washington|Oregon|Colorado|Illinois|Arizona|Georgia)\b")
OUTBREAK_RE = re.compile(r"\b(outbreaks?|epidemics?|measles|cholera|ebola|marburg|mpox|avian influenza|h5n1|dengue|polio|chikungunya|nipah)\b", re.I)


def find_country(title, summary, source):
    """Best-effort country for an outbreak notice; empty when unclear."""
    if source == "CDC Travel Health Notices" or source.startswith("WHO") or source.startswith("ECDC"):
        m = COUNTRY_RE.search(title) or COUNTRY_RE.search(summary or "")
        if m:
            return m.group(1)
    m = COUNTRY_RE.search(title)
    if m:
        return m.group(1)
    if US_RE.search(title):
        return "United States"
    return ""


SIGNAL_RE = re.compile(r"\b(outbreaks?|epidemics?|clusters?|mystery (illness|disease)|unknown (illness|disease)|poisoning|poisoned|contaminat\w*|recall\w*|adverse|side effects?|toxic|deaths?|died|sickened|hospitali[sz]ed|infections?|virus|bird flu|h5n1|measles|cholera|dengue|ebola|marburg|mpox|nipah|polio|salmonella|listeria|e\. coli|shortage|counterfeit|fake (drug|medicine)s?|warning|warns|alert)\b", re.I)
TRANSLATE_BUDGET = 200   # new translations per run
LANG_NAMES = {"es": "Spanish", "pt": "Portuguese", "fr": "French", "de": "German", "ar": "Arabic", "zh": "Chinese", "ja": "Japanese",
              "hi": "Hindi", "id": "Indonesian", "it": "Italian", "ru": "Russian", "tr": "Turkish", "ko": "Korean", "sw": "Swahili"}
_cache, _cache_path, _new = {}, None, [0]


def load_translation_cache(path):
    global _cache, _cache_path
    _cache_path = Path(path)
    try:
        _cache = json.loads(_cache_path.read_text())
    except Exception:
        _cache = {}


def save_translation_cache():
    if _cache_path is None:
        return
    _cache_path.parent.mkdir(parents=True, exist_ok=True)
    # keep the cache from growing forever
    items = list(_cache.items())[-3000:]
    _cache_path.write_text(json.dumps(dict(items), ensure_ascii=False))


def translate(text, lang):
    """Machine-translate to English. Returns None when it cannot."""
    if not text or lang == "en":
        return text
    key = lang + "|" + text
    if key in _cache:
        return _cache[key]
    if GoogleTranslator is None or _new[0] >= TRANSLATE_BUDGET:
        return None
    try:
        out = GoogleTranslator(source=lang, target="en").translate(text[:480])
        _new[0] += 1
    except Exception as exc:
        print(f"[warn] translate ({lang}): {exc}")
        return None
    if out:
        _cache[key] = out
    return out


DISEASES = [
    ("Cholera", r"cholera|c[óo]lera"), ("Measles", r"measles|sarampi[óo]n|rougeole|masern|sarampo"),
    ("Ebola", r"ebola"), ("Marburg", r"marburg"), ("Mpox", r"mpox|monkeypox"),
    ("Avian influenza", r"avian (influenza|flu)|bird flu|h5n1|h5n5|h7n9|grippe aviaire|gripe aviar"),
    ("Dengue", r"dengue"), ("Polio", r"polio"), ("Chikungunya", r"chikungunya"), ("Nipah", r"nipah"),
    ("COVID-19", r"covid|sars-cov-2|coronavirus"), ("Influenza", r"\binfluenza\b|\bflu\b"),
    ("Salmonella", r"salmonella"), ("Listeria", r"listeria"), ("E. coli", r"e\. ?coli|escherichia"),
    ("Hepatitis A", r"hepatitis a"), ("Meningitis", r"meningitis|meningococc"), ("Anthrax", r"anthrax"),
    ("Plague", r"\bplague\b"), ("Typhoid", r"typhoid"), ("Yellow fever", r"yellow fever"), ("Zika", r"\bzika\b"),
    ("Whooping cough", r"whooping cough|pertussis"), ("Malaria", r"malaria"), ("Lassa fever", r"lassa"),
    ("Diphtheria", r"diphtheria"), ("Rabies", r"rabies"), ("RSV", r"\brsv\b|respiratory syncytial"),
    ("Contaminated medicine", r"contaminated (cough syrup|medicine|drug)|cough syrup|counterfeit|fake (drug|medicine)"),
]
DISEASE_RES = [(n, re.compile(rx, re.I)) for n, rx in DISEASES]
EVENT_WINDOW_DAYS = 21


def disease_of(text):
    for name, rx in DISEASE_RES:
        if rx.search(text):
            return name
    return ""


def build_events(items, now):
    """Group reports about the same disease and place into one event, then label how well it is supported.

    Rules only, no AI model: the label depends on what kind of sources reported it, how many
    independent ones, and how recent they are. It says how well supported a report is, not how
    risky it is for any person.
    """
    cutoff = now - timedelta(days=EVENT_WINDOW_DAYS)
    groups = {}
    for i in items:
        if i["category"] != "Alerts" or i["kind"] not in ("Outbreak notice", "Early signal"):
            continue
        if datetime.fromisoformat(i["published"]) < cutoff:
            continue
        disease = disease_of(i["title"] + " " + (i["summary"] or ""))
        if not disease:
            continue
        country = i.get("country") or ""
        groups.setdefault((disease, country), []).append(i)
    events = []
    for (disease, country), rows in groups.items():
        rows.sort(key=lambda r: r["published"], reverse=True)
        names = {r["source"] for r in rows}
        official = sorted({r["source"] for r in rows if r.get("official")})
        recent = sum(1 for r in rows if datetime.fromisoformat(r["published"]) >= now - timedelta(hours=72))
        older = len(rows) - recent
        first = min(r["published"] for r in rows)
        if official:
            level = "Confirmed"
            why = "Reported by an official agency (" + ", ".join(official) + ")"
        elif len(names) >= 2:
            level = "Corroborated"
            why = "Reported by " + str(len(names)) + " independent sources, none an official agency yet"
        else:
            level = "Unconfirmed"
            why = "Single source so far, not confirmed by an official agency"
        if datetime.fromisoformat(first) >= now - timedelta(hours=48):
            trend = "New"
        elif recent > older:
            trend = "Rising"
        elif recent == 0:
            trend = "Quiet"
        else:
            trend = "Ongoing"
        events.append({
            "id": hashlib.sha1(f"{disease}|{country}".encode()).hexdigest()[:10],
            "disease": disease, "country": country, "level": level, "trend": trend, "why": why,
            "reports": len(rows), "sources": len(names), "first_seen": first, "last_seen": rows[0]["published"],
            "items": [{"title": r["title"], "url": r["url"], "source": r["source"], "official": bool(r.get("official")),
                       "published": r["published"], "language": r.get("language", ""), "original_title": r.get("original_title", "")}
                      for r in rows[:8]],
        })
    rank = {"Confirmed": 0, "Corroborated": 1, "Unconfirmed": 2}
    events.sort(key=lambda e: (rank[e["level"]], e["last_seen"]), reverse=False)
    events.sort(key=lambda e: e["last_seen"], reverse=True)
    events.sort(key=lambda e: rank[e["level"]])
    return events[:40]


def classify(title, default):
    for name, rx in RULES:
        if rx.search(title):
            return name
    return default


META_RE = re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::secure_url)?["\'][^>]*>', re.I)
CONTENT_RE = re.compile(r'content=["\']([^"\']+)["\']', re.I)
OG_LOOKUPS = 60      # most article pages to open per run
OG_SECONDS = 150     # stop looking up images after this long


def https(url):
    """Browsers block http images on an https page, so upgrade them."""
    return "https:" + url[5:] if url and url.startswith("http:") else url


def fetch_og_image(url):
    """Read the article's own preview image (og:image) from the first part of its page."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=8) as r:
            ctype = r.headers.get("Content-Type", "")
            if ctype and "html" not in ctype:
                return None
            body = r.read(200000).decode("utf-8", "ignore")
    except Exception:
        return None
    for m in META_RE.finditer(body):
        c = CONTENT_RE.search(m.group(0))
        if c:
            found = urljoin(url, html.unescape(c.group(1)))
            if found.lower().startswith(("http://", "https://")):
                return found
    return None


TAG_RE = re.compile(r"<[^>]+>")
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)
WORD_RE = re.compile(r"[a-z0-9]+")


def clean(text, limit=SNIPPET_CHARS):
    text = html.unescape(TAG_RE.sub(" ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(".,;:") + "…"
    return text


def canonical(url):
    parts = urlsplit(url or "")
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def title_key(title):
    words = [w for w in WORD_RE.findall(title.lower()) if w not in ("and", "the", "a")]
    return " ".join(words)


def image_of(entry):
    for attr in ("media_thumbnail", "media_content"):
        for m in entry.get(attr, []) or []:
            if m.get("url"):
                return m["url"]
    for link in entry.get("links", []) or []:
        if link.get("rel") == "enclosure" and str(link.get("type", "")).startswith("image/"):
            return link.get("href")
    blob = " ".join(
        [entry.get("summary", "")] + [c.get("value", "") for c in entry.get("content", []) or []]
    )
    m = IMG_RE.search(blob)
    return m.group(1) if m else None


def published_of(entry):
    for attr in ("published_parsed", "updated_parsed"):
        t = entry.get(attr)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc)
    return None


def write_rss(path, title, desc, items):
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>',
             f"<title>{escape(title)}</title>", f"<link>{escape(SITE_URL)}</link>",
             f"<description>{escape(desc)}</description>"]
    for i in items[:50]:
        when = format_datetime(datetime.fromisoformat(i["published"]))
        parts.append(
            f"<item><title>{escape(i['title'])}</title><link>{escape(i['url'])}</link>"
            f"<guid isPermaLink=\"false\">{i['id']}</guid><pubDate>{when}</pubDate>"
            f"<description>{escape(i['source'] + ': ' + i['summary'])}</description></item>")
    parts.append("</channel></rss>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds", default=str(here / "feeds.json"))
    ap.add_argument("--out", default=str(here / "site" / "news.json"))
    args = ap.parse_args()

    socket.setdefaulttimeout(20)
    load_translation_cache(here / ".cache" / "translations.json")
    feeds = json.loads(Path(args.feeds).read_text())
    now = datetime.now(timezone.utc)

    items, sources = [], []
    seen_urls, seen_titles = set(), set()

    for feed in feeds:
        count, ok = 0, True
        cutoff = now - timedelta(days=feed.get("max_age_days", MAX_AGE_DAYS))
        try:
            parsed = feedparser.parse(feed["url"], agent=USER_AGENT)
            if parsed.bozo and not parsed.entries:
                raise ValueError(str(parsed.bozo_exception))
            for e in parsed.entries[:MAX_PER_FEED]:
                title = clean(e.get("title"), 200)
                url = e.get("link")
                if not title or not url:
                    continue
                when = published_of(e) or now
                if when < cutoff or when > now + timedelta(hours=1):
                    continue
                lang = feed.get("lang", "en")
                original, summary = "", clean(e.get("summary") or e.get("description"))
                if lang != "en":
                    english = translate(title, lang)
                    if not english:
                        continue  # cannot show it to English readers
                    original, title = title, clean(english, 200)
                if feed.get("signal") and not SIGNAL_RE.search(title + " " + (summary if lang == "en" else "")):
                    continue  # blog posts only count when they sound like a health or safety signal
                if lang != "en":
                    summary = clean(translate(summary[:300], lang) or "")
                ukey, tkey = canonical(url), title_key(title)
                if ukey in seen_urls or tkey in seen_titles:
                    continue
                seen_urls.add(ukey)
                seen_titles.add(tkey)
                items.append({
                    "id": hashlib.sha1(ukey.encode()).hexdigest()[:12],
                    "title": title,
                    "url": url,
                    "source": feed["name"],
                    "category": feed["category"] if feed.get("fixed") else classify(title, feed["category"]),
                    "kind": feed.get("kind", ""),
                    "country": feed.get("country", ""),
                    "official": bool(feed.get("official")),
                    "published": when.isoformat(),
                    "summary": summary,
                    "image": image_of(e),
                    "lang": lang if lang != "en" else "",
                    "language": LANG_NAMES.get(lang, lang) if lang != "en" else "",
                    "original_title": original,
                })
                count += 1
        except Exception as exc:  # one bad feed must not stop the run
            ok = False
            print(f"[warn] {feed['name']}: {exc}")
        sources.append({"name": feed["name"], "category": feed["category"], "count": count, "ok": ok})
        print(f"{feed['name']}: {count} items")

    save_translation_cache()
    for i in items:
        i["image"] = https(i["image"])
        if i["category"] != "Alerts" and OUTBREAK_RE.search(i["title"]):
            i["category"], i["kind"] = "Alerts", "Outbreak notice"
        if i["category"] == "Alerts" and not i["kind"]:
            i["kind"] = "Recall news"
        if i["kind"] in ("Outbreak notice", "Early signal") and not i["country"]:
            i["country"] = find_country(i["title"], i["summary"], i["source"])
    items.sort(key=lambda i: i["published"], reverse=True)
    events = build_events(items, now)
    print(f"Events: {len(events)} grouped from outbreak notices and early signals")
    alerts = [i for i in items if i["category"] == "Alerts"][:60]
    others = [i for i in items if i["category"] != "Alerts"][:MAX_TOTAL]
    items = sorted(alerts + others, key=lambda i: i["published"], reverse=True)

    # Many feeds carry no picture, so open the newest articles and read their preview image.
    started, looked = time.time(), 0
    for i in items:
        if i["image"] or i["category"] == "Alerts":
            continue
        if looked >= OG_LOOKUPS or time.time() - started > OG_SECONDS:
            break
        looked += 1
        i["image"] = https(fetch_og_image(i["url"]))
    with_img = sum(1 for i in items if i["image"])
    print(f"Images: {with_img} of {len(items)} stories have one ({looked} article pages checked)")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"generated_at": now.isoformat(), "sources": sources, "items": items, "events": events},
        ensure_ascii=False, indent=1))
    print(f"Wrote {len(items)} items to {out}")

    # RSS feeds of alerts, so an email service can send them (see README).
    write_rss(out.parent / "alerts.xml", "Sanivius alerts", "Recalls, safety notices and health alerts", alerts)
    for kind in sorted({i["kind"] for i in alerts if i["kind"]}):
        slug = re.sub(r"[^a-z0-9]+", "-", kind.lower()).strip("-")
        write_rss(out.parent / f"alerts-{slug}.xml", f"Sanivius alerts: {kind}", kind,
                  [i for i in alerts if i["kind"] == kind])


if __name__ == "__main__":
    main()

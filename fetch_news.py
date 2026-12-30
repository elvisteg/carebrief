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
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.sax.saxutils import escape

import feedparser

import events_major
import hazards
import incidents
import care_access
import product_recalls
import providers
import local as places
import pages
import surveillance
import wastewater
from signals import US_JURISDICTIONS, HEALTH_IMPACT, health_link, scam_topic, social_topic, apply_official_counts, attach_guidance, attach_recalls, update_history, track_changes, build_events, cluster_stories, parse_cdc_measles, disease_of, find_countries, find_states, is_event_text, looks_english, tidy_post
try:
    from deep_translator import GoogleTranslator
except ImportError:  # translation is optional
    GoogleTranslator = None

USER_AGENT = "Mozilla/5.0 (compatible; SaniviusBot/1.0; +https://sanivius.com/about.html)"
MAX_PER_FEED = 15
CDC_MEASLES_URL = "https://www.cdc.gov/measles/data-research/index.html"
MAX_TOTAL = 150
MAX_AGE_DAYS = 7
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


OUTBREAK_RE = re.compile(r"\b(outbreaks?|epidemics?|measles|cholera|ebola|marburg|mpox|avian influenza|h5n1|dengue|polio|chikungunya|nipah)\b", re.I)


PERSONAL_RE = re.compile(r"^\W*(i|i'm|i've|i'll|my|me|we|our)\b|\bmy (son|daughter|child|kids?|baby|mom|dad|mother|father|husband|wife|friend|boyfriend|girlfriend)\b", re.I)
SIGNAL_RE = re.compile(r"\b(outbreaks?|epidemics?|clusters?|mystery (illness|disease)|unknown (illness|disease)|poisoning|poisoned|contaminat\w*|recall\w*|adverse|side effects?|toxic|deaths?|died|sickened|hospitali[sz]ed|infections?|virus|bird flu|h5n1|measles|cholera|dengue|ebola|marburg|mpox|nipah|polio|salmonella|listeria|e\. coli|shortage|counterfeit|fake (drug|medicine)s?|warning|warns|alert)\b", re.I)
TRANSLATE_BUDGET = 120   # new translations per run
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


def deepl_translate(text, lang, api_key):
    """DeepL API (the free plan allows 500,000 characters a month). Returns None on any failure."""
    host = "api-free.deepl.com" if api_key.endswith(":fx") else "api.deepl.com"
    body = urllib.parse.urlencode({"text": text, "source_lang": lang.upper()[:2], "target_lang": "EN-US"}).encode()
    req = urllib.request.Request(f"https://{host}/v2/translate", data=body,
                                 headers={"Authorization": "DeepL-Auth-Key " + api_key, "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())["translations"][0]["text"]
    except Exception as exc:
        print(f"[warn] DeepL ({lang}): {str(exc)[:80]}")
        return None


_fails = [0]
_via = {"deepl": 0, "google": 0}


def deepl_status():
    """Log whether a DeepL key is set and working (never prints the key)."""
    key = os.environ.get("DEEPL_API_KEY", "").strip()
    if not key:
        print("DEEPL: no key set; using the free Google endpoint")
        return
    host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
    try:
        req = urllib.request.Request(f"https://{host}/v2/usage", headers={"Authorization": "DeepL-Auth-Key " + key, "User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=15) as r:
            u = json.loads(r.read())
        print(f"DEEPL: key works ({'free' if key.endswith(':fx') else 'pro'} plan); used {u.get('character_count', 0):,} of {u.get('character_limit', 0):,} characters this month")
    except Exception as exc:  # noqa: BLE001
        print(f"DEEPL: key is set ({len(key)} characters, {'free' if key.endswith(':fx') else 'pro'} format) but the check failed: {str(exc)[:80]}")


def translate(text, lang):
    """Machine-translate to English. Returns None when it cannot.

    The free endpoint allows about 5 requests a second, so calls are spaced out, and after 3 failures in
    a row translation stops for the rest of the run instead of hammering the service.
    """
    if not text or lang == "en":
        return text
    key = lang + "|" + text
    if key in _cache:
        return _cache[key]
    key_deepl = os.environ.get("DEEPL_API_KEY", "").strip()
    if (GoogleTranslator is None and not key_deepl) or _new[0] >= TRANSLATE_BUDGET or _fails[0] >= 3:
        return None
    key_deepl = os.environ.get("DEEPL_API_KEY", "").strip()
    if key_deepl:
        out = deepl_translate(text[:480], lang, key_deepl)
        if out:
            _new[0] += 1
            _fails[0] = 0
            _via["deepl"] += 1
            _cache[key] = out
            return out
        if GoogleTranslator is None:
            _fails[0] += 1
            return None  # otherwise fall back to the Google endpoint below
    time.sleep(0.4)
    try:
        out = GoogleTranslator(source=lang, target="en").translate(text[:480])
        _new[0] += 1
        _via["google"] += 1
        _fails[0] = 0
    except Exception as exc:
        _fails[0] += 1
        print(f"[warn] translate ({lang}): {str(exc)[:80]}" + (" - pausing translation for this run" if _fails[0] >= 3 else ""))
        return None
    if out:
        _cache[key] = out
    return out


def expand_feeds(feeds):
    """A feed marked "per_state" has a {query} placeholder in its url and becomes one feed per US state, DC and Puerto Rico."""
    out = []
    for feed in feeds:
        if not feed.get("per_state"):
            out.append(feed)
            continue
        for name in US_JURISDICTIONS:
            copy = {k: v for k, v in feed.items() if k != "per_state"}
            copy["name"] = f"{feed['name']}: {name}"
            copy["url"] = feed["url"].replace("{query}", urllib.parse.quote(feed["query"].format(name)))
            copy["pause"] = 0.8  # be gentle with the news search: one request after another
            out.append(copy)
    return out


def within(seconds, fn, fallback):
    """Run fn in a daemon thread and give up after `seconds`, so a slow data source cannot stall the whole run."""
    import threading
    box = {}
    t = threading.Thread(target=lambda: box.setdefault("v", fn()), daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive() or "v" not in box:
        print(f"[warn] gave up after {seconds}s")
        return fallback
    return box["v"]


def fetch_feed(url):
    """Download a feed ourselves so we can report why it failed. Returns (status, content_type, bytes)."""
    if not url.startswith("http"):
        return 200, "file", Path(url).read_bytes()
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept-Language": "en",
        "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.8, */*;q=0.5"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(4_000_000)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", "") if exc.headers else "", b""


FEED_BUDGET = 8 * 60   # seconds for downloading all feeds; later feeds are skipped (and keep their last stories)


def prefetch(feeds, budget=FEED_BUDGET):
    """Download every feed in parallel. Google News is fetched by two workers in turn with the feed's pause,
    because it throttles bursts; agency and other feeds use ten workers. Returns {index: result or exception}."""
    from concurrent.futures import ThreadPoolExecutor
    start = time.time()
    results = {}

    def one(ix):
        feed = feeds[ix]
        if time.time() - start > budget:
            results[ix] = TimeoutError("skipped: time budget for feeds used up")
            return
        if feed.get("pause"):
            time.sleep(feed["pause"])
        try:
            results[ix] = fetch_feed(feed["url"])
        except Exception as exc:  # noqa: BLE001
            results[ix] = exc

    def run_lane(ixs):
        for ix in ixs:
            one(ix)

    google = [ix for ix, f in enumerate(feeds) if "news.google.com" in f["url"]]
    other = [ix for ix, f in enumerate(feeds) if "news.google.com" not in f["url"]]
    with ThreadPoolExecutor(max_workers=12) as ex:
        lanes = [ex.submit(run_lane, google[0::2]), ex.submit(run_lane, google[1::2])]
        list(ex.map(one, other))
        for lane in lanes:
            lane.result()
    print(f"Downloaded {len(feeds)} feeds in {time.time() - start:.0f}s "
          f"({sum(1 for r in results.values() if isinstance(r, Exception))} errors or skipped)")
    return results


NOTICE_SCAM = re.compile(r"\b(phishing|scams?|fraud\w*|spoof\w*|impersonat\w*|fake (?:calls?|texts?|emails?))\b", re.I)
NOTICE_HEALTH = re.compile(r"\b(outbreaks?|cases?|infect\w*|virus\w*|viral|disease\w*|measles|flu|influenza|covid\w*|rsv|salmonella|listeria|e\.? ?coli|"
                           r"hepatitis|tuberculosis|tb|pertussis|whooping|mpox|rabies|west nile|legionnaires|legionella|norovirus|botulism|vaccin\w*|"
                           r"exposures?|illness\w*|sick|h5n1|avian|bird flu|dengue|malaria|lead|poisoning|contamina\w*|advisory|warning|alert|"
                           r"surveillance|cluster|deaths?|hospitali\w*|mosquito\w*|ticks?|candida|auris|strep\w*|mening\w*|cholera|polio|ebola|marburg)\b", re.I)


def relabel_notice(title, kind, category):
    """Health-department feeds label every post an outbreak notice. A scam warning is a scam warning; a post with no
    disease or exposure words at all (a report, a job, an event) is news, not an outbreak."""
    if NOTICE_SCAM.search(title or ""):
        return "Scam and fraud", "Alerts"
    if not NOTICE_HEALTH.search(title or ""):
        return "", "News"
    return kind, category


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


TRACKING_PARAMS = ("utm_", "fbclid", "gclid", "mc_", "ref", "cmpid", "ocid", "cid", "source", "soc_src", "soc_trk")


def canonical(url):
    """A stable key for a link: lower-case host, no trailing slash, and the query kept unless it only tracks clicks.

    Some agencies (CDC's media feeds) tell items apart only by the query string, so it cannot simply be dropped.
    """
    parts = urlsplit(url or "")
    keep = sorted((k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not k.lower().startswith(TRACKING_PARAMS))
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), urllib.parse.urlencode(keep), ""))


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


# Web addresses that end in another country's code (".in", ".co.uk", ".co.id"), except codes US sites often use.
US_FRIENDLY_TLD = {"us", "tv", "io", "co", "fm", "me", "ai", "ly", "am", "to", "gg", "cc", "ws", "la"}
FOREIGN_SOURCE_RE = re.compile(r"\b(Times of India|Hindustan Times|Economic Times|Indian Express|India Today|Punch Newspapers|Premium Times|IOL|News24|The Citizen|"
                               r"Canberra Times|WAtoday|Nine\.com\.au|Courier Mail|Sydney Morning Herald|ABC \(Australia\)|Irish Independent|RTÉ|The Journal\.ie|"
                               r"South Wales Argus|York Press|Rochdale Times|Stourbridge News|Glasgow Live|Manchester Evening News|BBC|Sky News|The Guardian|"
                               r"Daily Observer|Dhaka Tribune|Daily Star|Dawn|Geo News|Gulf News|Khaleej Times|Arab News|Time Out Abu Dhabi|The National|"
                               r"Free Malaysia Today|The Star Malaysia|Straits Times|CNA|Rappler|Inquirer\.net|Jakarta|Antara|Bangkok Post|Japan Times|News On Japan|"
                               r"South China Morning Post|Taipei Times|Korea Herald|Punjab Newsline|Inshorts|The Quint|MillenniumPost|Northeast News|Hub News|Urban Acres|urbanacres|"
                               r"Howl\.Link|Limapagi|Business Standard|Mint|NDTV|EL PAÍS|Le Monde|Deutsche Welle|DW|France 24|Al Jazeera|TVB|The West Australian|Latest News Delhi)\b", re.I)
NON_US_AGENCY_RE = re.compile(r"World Health Organization|UK Health Security|PAHO|ECDC|European Centre|Africa CDC|Public Health Agency of Canada|Health Canada", re.I)
PRESS_RELEASE_RE = re.compile(r"\b(PR Newswire|GlobeNewswire|Business Wire|Accesswire|EIN Presswire|openPR)\b", re.I)
US_OUTLET_RE = re.compile(r"^(?:(?:\d+(?:\.\d)?\s)?[KW][A-Z]{2,3}(?=\b|\d|-)|\d+Alive|(?:ABC|CBS|NBC|FOX|CW)\s?\d*\b|Patch\b|NewsBreak|Spectrum News|WTOP|Sun Sentinel|NPR|PBS)")


def foreign_outlet(host, publisher):
    """True for news outlets from outside the US: a foreign country web address, a non-Latin name, or a known foreign outlet."""
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if len(tld) == 2 and tld not in US_FRIENDLY_TLD:
        return True
    if re.search(r"\.co\.[a-z]{2}$|\.com\.[a-z]{2}$", host):
        return True
    if publisher and not re.search(r"[A-Za-z]", publisher):
        return True  # "懂球帝", "يمن مونيتور"
    return bool(FOREIGN_SOURCE_RE.search(publisher or "")) or bool(re.search(r"\.(?:co\.)?id\b|\.in\b|\.au\b|\.uk\b|\.za\b|\.ng\b|\.pk\b", publisher or "", re.I))


# Alerts must be things that can affect someone's health or care now; policy, opinion and court news go to News.
CASE_RE = re.compile(r"\b(cases?|outbreaks?|exposures?|exposed|confirmed|deaths?|died|dies|hospitali[sz]ed|ill(?:ness|nesses)?|sick(?:ened)?|spread(?:s|ing)?|"
                     r"positive|detect(?:ed|ions?)|infections?|infected|clusters?|recall(?:s|ed)?|contaminat\w*|warning|advisory|alert|surge[sd]?|precautions)\b", re.I)
NOT_ALERT_RE = re.compile(r"\b(opinion|editorial|commentary|letters?|webinar|podcast|interview|explainer|history|anniversary|awareness (week|month)|prevention week|"
                          r"vaccine (guidance|guidelines|recommendations?)|recommend(s|ed|ations?)?|executive order|rules?\b|polic(y|ies)|lawsuit|sues?|sued|settle(s|ment)?|"
                          r"resolution|bill\b|legislat\w*|lawmakers|committee|what to know|what's crazy|why\b|how to|tips|guide\b|fact sheet|phishing|funding|grant|budget|report finds|study finds)", re.I)
CARE_EVENT_RE = re.compile(r"\b(clos(e|es|ed|ing|ure|ures)|shut(s|ting)?\s?(down)?|strikes?|walkouts?|divert(s|ed|ing)?|diversions?|outages?|code black|"
                           r"shortages?|evacuat\w*|lockdown|cyber\w*|ransomware|ends? (labor|maternity|services?)|cuts? (services?|beds?)|layoffs?)\b", re.I)
COURT_RE = re.compile(r"\b(sentenced|indicted|indictment|pleads? guilty|pleaded guilty|convict(s|ed)?|charged|arrested|jury|trial|prison|task force|prosecutors?)\b", re.I)
GAME_RE = re.compile(r"\b(game|gaming|raid|HBO|Netflix|movie|film|series|book|album|concert review|history|stroller|recap)\b", re.I)


def tidy_alerts(items):
    """Move news that is not an alert (policy, opinion, court cases, reference pages) to News, and drop non-US alerts."""
    moved = dropped = 0
    for i in items:
        if i.get("category") != "Alerts":
            continue
        t, k, src = i["title"], i.get("kind", ""), i.get("source", "")
        if i.get("official") and k not in ("Outbreak notice", "Early signal"):
            continue  # official recalls, weather, shortages and inspections are alerts as published
        to = ""
        if k in ("Outbreak notice", "Early signal"):
            if NON_US_AGENCY_RE.search(src) and not REGION_CUE_RE.search(t):
                i["drop"] = True; dropped += 1; continue  # WHO fact sheets and global reports
            strong = (re.search(r"\d", t) and disease_of(t) and (CASE_RE.search(t) or re.search(r"\b(people|children|residents|patients|students)\b", t, re.I))) \
                or re.search(r"\b(possible|potential) (measles|exposure)|symptoms\b.*\bvisit", t, re.I)  # "Measles cases surge to 310", "54 people ... have had measles"
            if not strong and (NOT_ALERT_RE.search(t) or not CASE_RE.search(t)):
                to = "Policy"
        elif k == "Care access" and not CARE_EVENT_RE.search(t):
            to = "Insurance" if re.search(r"medicaid|medicare|insurance|aca\b|obamacare|snap", t, re.I) else "Policy"
        elif k == "Scam and fraud" and COURT_RE.search(t) and not re.search(r"\b(warn(s|ing)?|alert|beware|targeting|scam calls?|texts?)\b", t, re.I):
            to = "Insurance"
        elif k == "Natural hazard" and GAME_RE.search(t):
            i["drop"] = True; dropped += 1; continue
        if PRESS_RELEASE_RE.search(src):
            to = to or "Health Tech"
        if to:
            i["category"], i["kind"] = to, ""
            moved += 1
            continue
        if foreign_outlet("", src):
            i["drop"] = True; dropped += 1; continue
        if k in ("Public safety", "Major event", "Social risk", "Natural hazard", "Provider safety"):
            # News searches return the whole world: keep only stories with a US place, a US word or a US outlet
            # (TV and radio call letters, or a US city in the outlet's name: "Atlanta News First", "Miami Herald").
            if not (i.get("states") or REGION_CUE_RE.search(t + " " + i.get("summary", "")) or US_OUTLET_RE.search(src) or find_states(src)):
                i["drop"] = True; dropped += 1
    return moved, dropped


REGION = ("United States",)  # US only for now; add "Canada" here to bring it back
REGION_CUE_RE = re.compile(r"\b(US|U\.S\.|USA|America|Americans?|FDA|CDC|CMS|Medicare|Medicaid|Beth Israel|Mount Sinai|Lebanon, (NH|PA|TN|OR|OH|MO|IN))\b")
CANADA_RE = re.compile(r"\b(Canada|Canadians?|Health Canada|Ontario|Quebec|Québec|British Columbia|Alberta|Manitoba|Saskatchewan|Nova Scotia|Newfoundland|Prince Edward Island|Yukon|Nunavut|Northwest Territories|Toronto|Montreal|Montréal|Vancouver|Ottawa|Calgary|Edmonton|Winnipeg|Halifax)\b")
GLOBAL_STORY_RE = re.compile(r"\b(global(ly)?|worldwide|world health organi[sz]ation|across africa|in africa|in europe|in asia)\b", re.I)


def in_region(i):
    """True when a story is about the US, or names no country at all (US outlets, US agencies)."""
    cs = [c for c in (i.get("countries") or ([i["country"]] if i.get("country") else [])) if c]
    if REGION_CUE_RE.search(i.get("title", "")):
        return True
    if not cs:
        return not GLOBAL_STORY_RE.search(i.get("title", ""))  # "global", "worldwide", WHO reports with no US angle
    return any(c in REGION for c in cs)


def main():
    kept_social = {}
    seen_hazard_posts = set()
    here = Path(__file__).parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds", default=str(here / "feeds.json"))
    ap.add_argument("--out", default=str(here / "site" / "news.json"))
    args = ap.parse_args()

    socket.setdefaulttimeout(20)
    load_translation_cache(here / ".cache" / "translations.json")
    deepl_status()
    feeds = expand_feeds(json.loads(Path(args.feeds).read_text()))
    now = datetime.now(timezone.utc)

    prev_path = here / ".cache" / "previous.json"
    try:
        previous = json.loads(prev_path.read_text()).get("items", [])
    except Exception:
        previous = []
    items, sources = [], []
    seen_urls, seen_titles = set(), set()
    first_seen = {canonical(i["url"]): i["published"] for i in previous}

    run_start = time.time()
    downloaded = prefetch(feeds)
    for fx, feed in enumerate(feeds):
        count, ok, problem, total_entries, newest = 0, True, "", 0, None
        cutoff = now - timedelta(days=feed.get("max_age_days", MAX_AGE_DAYS))
        try:
            got = downloaded.get(fx) or TimeoutError("not downloaded")
            if isinstance(got, Exception):
                raise got
            status, ctype, body = got
            if status != 200:
                raise ValueError(f"HTTP {status}")
            parsed = feedparser.parse(body)
            if parsed.bozo and not parsed.entries:
                kind_of = "an HTML page, not a feed" if body[:200].lstrip().lower().startswith((b"<!doctype html", b"<html")) else str(parsed.bozo_exception)
                raise ValueError(f"not a readable feed ({kind_of}; content-type {ctype or 'unknown'})")
            total_entries = len(parsed.entries)
            # Some feeds list oldest first (CDC Newsroom has 1,800+ entries), so sort before trimming.
            entries = sorted(parsed.entries, key=lambda e: published_of(e) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
            newest = published_of(entries[0]) if entries else None
            for e in entries[:feed.get("scan", MAX_PER_FEED)]:
                title = clean(e.get("title"), 200)
                if not title and feed.get("social"):
                    title = clean(e.get("summary") or e.get("description"), 160)  # Mastodon posts have no title
                url = e.get("link")
                if not title or not url:
                    continue
                when = published_of(e)
                if when is None:
                    # Some agency feeds carry no dates. Keep the date we first saw the item so it does not look new every run.
                    when = datetime.fromisoformat(first_seen[canonical(url)]) if canonical(url) in first_seen else now
                if when < cutoff or when > now + timedelta(hours=1):
                    continue
                if feed.get("social"):
                    # Ordinary people's posts: skip personal health stories, and keep only posts that name a disease.
                    title = tidy_post(title)[:160]
                    if PERSONAL_RE.search(title) or not looks_english(title) or (feed.get("kind") != "Natural hazard" and not disease_of(title)):
                        continue
                publisher = ""
                if feed.get("publisher"):
                    # Aggregator feeds (Google News): credit the real outlet, not the aggregator.
                    publisher = clean((e.get("source") or {}).get("title"), 80)
                    if publisher and title.endswith(" - " + publisher):
                        title = title[: -len(publisher) - 3].strip()
                    else:
                        m = re.search(r"\s[-\u2013\u2014]\s([^\u2013\u2014]{2,60})$", title)
                        if m:
                            publisher = publisher or m.group(1).strip()
                            title = title[:m.start()].strip()
                    if not publisher or not title:
                        continue
                    host = (urlsplit((e.get("source") or {}).get("href") or "").hostname or "").lower()
                    if foreign_outlet(host, publisher):
                        continue  # US only: outlets from other countries (by web address or script)
                lang = feed.get("lang", "en")
                original, summary = "", clean(e.get("summary") or e.get("description"))
                if publisher:
                    summary = ""  # Google News summaries only repeat the headline and links
                if lang != "en":
                    english = translate(title, lang)
                    if not english:
                        continue  # cannot show it to English readers
                    original, title = title, clean(english, 200)
                if feed.get("signal") and not is_event_text(title, feed["name"]):
                    continue  # research, policy and conference items are not early signals
                if feed.get("signal") and not SIGNAL_RE.search(title + " " + (summary if lang == "en" else "")):
                    continue  # blog posts only count when they sound like a health or safety signal
                topic = ""
                if feed.get("require") and not re.search(feed["require"], title, re.I):
                    continue
                status, risk = "", ""
                if feed.get("kind") == "Natural hazard":
                    topic, risk = hazards.hazard_news(title + " " + summary)
                    if not topic:
                        continue
                    sig = re.sub(r"\W+", " ", title.lower())[:70]
                    if sig in seen_hazard_posts:
                        continue  # the same post or relayed warning from several tags
                    seen_hazard_posts.add(sig)
                    status = "Unconfirmed"
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Care access":
                    topic, status, risk = care_access.access_news(title + " " + summary)
                    if not topic:
                        continue
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Public safety":
                    topic, status, risk = incidents.incident_news(title + " " + summary)
                    if not topic:
                        continue
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Major event":
                    topic, status, risk = events_major.event_news(title + " " + summary)
                    if not topic:
                        continue
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Provider safety":
                    topic, status = providers.provider_news(title + " " + summary)
                    if not topic:
                        continue
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Social risk":
                    topic = feed.get("topic") or social_topic(title)
                    if not topic:
                        continue
                    kept_social[feed["name"]] = kept_social.get(feed["name"], 0) + 1
                    if kept_social[feed["name"]] > feed.get("max_items", 12):
                        continue
                elif feed.get("kind") == "Scam and fraud":
                    topic = scam_topic(title + " " + summary)
                    if not topic:
                        continue  # agency feeds cover every kind of crime; keep health, insurance, drug and food scams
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
                    "source": publisher or feed.get("label", feed["name"]),
                    "feed": feed.get("label", feed["name"]),
                    "social": bool(feed.get("social")),
                    "origin": hashlib.sha1((e.get("author") or urlsplit(url).netloc or "").encode()).hexdigest()[:8] if feed.get("social") else "",
                    "category": feed["category"] if feed.get("fixed") else classify(title, feed["category"]),
                    "kind": feed.get("kind", ""),
                    "topic": topic,
                    "status": status,
                    "risk": risk,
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
            ok, problem = False, str(exc)[:160]
            print(f"[warn] {feed['name']}: {problem}")
        stale = False
        if not ok:
            # Keep showing this feed's last good stories instead of letting it vanish for a temporary block.
            keep = [i for i in previous if (i.get("feed") or i.get("source")) == feed.get("label", feed["name"])
                    and datetime.fromisoformat(i["published"]) >= cutoff and canonical(i["url"]) not in seen_urls]
            for i in keep:
                seen_urls.add(canonical(i["url"]))
                seen_titles.add(title_key(i["title"]))
            items.extend(keep)
            count, stale = len(keep), bool(keep)
        sources.append({"name": feed["name"], "category": feed["category"], "count": count, "ok": ok, "problem": problem, "stale": stale, "group": feed.get("group", "")})
        print(f"{feed['name']}: {count} items kept of {total_entries} in feed"
              + (f", newest {newest:%Y-%m-%d}" if ok and newest else "") + ("" if ok else " (FAILED)"))

    save_translation_cache()
    # Official natural hazard alerts: National Weather Service (US, by county), GDACS (global), InciWeb (US wildfires).
    hz, hz_err = within(120, lambda: hazards.fetch(places._data(), now), ([], ["timed out"]))
    for err in hz_err:
        print(f"[warn] hazards {err}")
    for h in hz:
        items.append({"id": hashlib.sha1((h["url"] + h["title"]).encode()).hexdigest()[:12], "feed": h["source"], "social": False,
                      "origin": "", "category": "Alerts", "kind": "Natural hazard", "image": "", "lang": "", "language": "",
                      "original_title": "", **h})
    for h in hz:
        print("HZJSON " + json.dumps(h, separators=(",", ":")))
    # CMS nursing home penalties and immediate-jeopardy citations (official, monthly).
    (facilities, cms_items), cms_err = within(150, lambda: (providers.fetch_cms(places._data(), now), []), (({}, []), ["failed or timed out"]))
    cms_cache = here / ".cache" / "cms.json"
    if facilities:
        cms_cache.write_text(json.dumps({"facilities": facilities, "items": cms_items}))
    elif cms_cache.exists():  # CMS data changes monthly: reuse the last good copy when the API fails
        c = json.loads(cms_cache.read_text())
        facilities, cms_items = c.get("facilities", {}), c.get("items", [])
        print(f"[warn] CMS unavailable; reusing cached data ({len(facilities)} nursing homes)")
    for err in cms_err:
        print(f"[warn] CMS {err}")
    for h in cms_items:
        items.append({"id": hashlib.sha1((h["url"] + h["title"]).encode()).hexdigest()[:12], "feed": h["source"], "social": False,
                      "origin": "", "category": "Alerts", "kind": "Provider safety", "image": "", "lang": "", "language": "",
                      "original_title": "", **h})
    # FDA drug shortages (official): new and resolved shortages, plus a count of current ones.
    (short_items, shortages), _ = within(60, lambda: (care_access.fetch_shortages(now), []), (([], {}), []))
    try:
        if care_access.append_history(".cache/supply_history.jsonl", getattr(care_access.fetch_shortages, "last_rows", []), now):
            open(".cache/history_changed", "w").close()
            print("Supply history: added today's snapshot")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] supply history: {exc}")
    for h in short_items:
        items.append({"id": hashlib.sha1((h["title"] + h["published"]).encode()).hexdigest()[:12], "feed": h["source"], "social": False,
                      "origin": "", "category": "Alerts", "kind": "Care access", "lang": "", "language": "", "original_title": "", "image": "", **h})
    print(f"FDA drug shortages: { {k: v for k, v in shortages.items() if k != 'drugs'} }, {len(shortages.get('drugs', []))} drugs listed")
    for h in short_items[:15]:
        print(f"  SHORTAGE [{h['status']} | {h['risk']}] {h['title'][:100]}")
    # Vehicle (NHTSA) and consumer product (CPSC) recalls, official, daily.
    (prod_items, prod_err), _ = within(90, lambda: (product_recalls.fetch(now), []), (([], ["timed out"]), []))
    for err in prod_err:
        print(f"[warn] product recalls {err}")
    for h in prod_items:
        items.append({"id": hashlib.sha1((h["url"] + h["title"]).encode()).hexdigest()[:12], "feed": h["source"], "social": False,
                      "origin": "", "category": "Alerts", "kind": "Recall", "lang": "", "language": "", "original_title": "",
                      "image": "", **h})
    print(f"Product recalls: {len(prod_items)} (" + ", ".join(f"{t}: {sum(1 for h in prod_items if h['topic'] == t)}" for t in sorted({h['topic'] for h in prod_items})) + ")")
    for h in prod_items[:80]:
        print(f"  PRODUCT [{h['topic']} | {h['risk']}{' | ' + h['advisory'] if h.get('advisory') else ''}] {h['source'][:5]}: {h['title'][:110]}")
    print(f"CMS: {len(facilities)} nursing homes with penalties or immediate-jeopardy citations in 6 months; {len(cms_items)} alerts")
    print(f"Hazards: {len(hz)} official alerts (" + ", ".join(f"{k}: {sum(1 for h in hz if h['source'].startswith(k))}" for k in ("National", "GDACS", "InciWeb"))
          + f"); high risk: {sum(1 for h in hz if h['risk'] == 'High')}")
    for i in items:
        i["image"] = https(i["image"])
        if i["category"] != "Alerts" and OUTBREAK_RE.search(i["title"]) and is_event_text(i["title"], i["source"]):
            i["category"], i["kind"] = "Alerts", "Outbreak notice"
        if i["kind"] in ("Outbreak notice", "Early signal"):  # health-department feeds label everything an outbreak notice
            k2, c2 = relabel_notice(i["title"], i["kind"], i["category"])
            if k2 == "Scam and fraud" or i.get("official"):
                i["kind"], i["category"] = k2, c2
        if i["category"] == "Alerts" and not i["kind"]:
            i["kind"] = "Recall"  # recall stories from news outlets sit with the official recalls
        if i["kind"] == "Recall" and not i.get("topic"):
            i["topic"] = product_recalls.food_drug_topic(i["title"] + " " + i["summary"])
        if (i["kind"] == "Natural hazard" and i.get("official")) or (i["kind"] == "Provider safety" and i.get("facility")):
            pass  # states and counties come from the agency
        elif i["kind"] in ("Outbreak notice", "Early signal", "Social risk", "Natural hazard", "Provider safety", "Major event", "Public safety", "Care access"):
            i["states"] = find_states(i["title"], i["summary"], bool(i.get("official")))
            if i["states"]:
                i["counties"], i["cities"] = places.find_local(i["title"] + " " + i["summary"], i["states"])
            if i["kind"] == "Care access" and not i.get("official"):
                i["impact"] = care_access.IMPACT.get(i.get("topic", ""), "")
                raw = i["title"] + " " + i["summary"]
                national = re.search(r"\b(medicaid|medicare|cms|hhs|fda|aca|obamacare|federal|congress|nationwide|u\.s\.|americans)\b", raw, re.I)
                text = raw.lower()
                i["states"] = [st for st in i["states"] if st.lower() in text or (places.CODE.get(st) and re.search(r",\s*" + places.CODE[st] + r"\b", raw))
                               or any(places.find_local(raw, [st]))]
                i["counties"], i["cities"] = places.find_local(raw, i["states"])
                if (i.get("countries") and "United States" not in i["countries"]) or not (i["states"] or national):
                    i["drop"] = True  # US only: a named US place or a national program
            if i["kind"] == "Provider safety":
                # US only: needs a US state or city (any spelling find_states knows) or a US agency, and no foreign country
                if (i.get("countries") and "United States" not in i["countries"]) or not (i["states"] or providers.US_HINT_RE.search(i["title"] + " " + i["summary"])):
                    i["drop"] = True
                text = (i["title"] + " " + i["summary"]).lower()
                i["states"] = [st for st in i["states"] if st.lower() in text]
                i["counties"], i["cities"] = places.find_local(i["title"] + " " + i["summary"], i["states"])
            if i["kind"] == "Natural hazard":
                i["impact"] = hazards.HEALTH_IMPACT.get(i.get("topic", ""), "")
                text = (i["title"] + " " + i["summary"]).lower()
                i["states"] = [st for st in i["states"] if st.lower() in text]
            if i["kind"] in ("Major event", "Public safety"):
                i["impact"] = (events_major.IMPACT if i["kind"] == "Major event" else incidents.IMPACT).get(i.get("topic", ""), "")
                # Local event news names the city more often than the state: keep a state when it is named, written
                # as a postal code after a place ("Lynchburg, VA"), or when a county or a city find_local trusts is named.
                raw = i["title"] + " " + i["summary"]
                text = raw.lower()
                keep = []
                for st in i["states"]:
                    code = places.CODE.get(st, "")
                    lc, lci = places.find_local(raw, [st])
                    if st.lower() in text or (code and re.search(r",\s*" + code + r"\b", raw)) or lc or lci:
                        keep.append(st)
                i["states"] = keep
                i["counties"], i["cities"] = places.find_local(raw, keep)
            if i["kind"] == "Social risk":
                i["impact"] = HEALTH_IMPACT.get(i.get("topic", ""), "")
                i["health_link"] = health_link(i["title"] + " " + i["summary"]) or i.get("topic") in ("Pollution and environment", "Disasters")
                # City-name guesses are too loose for general news ("University of Rochester" is not in Florida); keep named states only.
                text = (i["title"] + " " + i["summary"]).lower()
                i["states"] = [st for st in i["states"] if st.lower() in text]
                i["counties"], i["cities"] = places.find_local(i["title"] + " " + i["summary"], i["states"])
            found = find_countries(i["title"], i["summary"], i["source"])
            if i["states"] and "United States" not in found:
                found = ["United States"] + found
            i["countries"] = found or ([i["country"]] if i["country"] else [])
            i["country"] = i["countries"][0] if i["countries"] else ""
    # Sanivius covers the United States only: drop stories that are only about other countries.
    moved, dropped = tidy_alerts(items)
    items = [i for i in items if not i.get("drop")]
    print(f"Alert tidy: {moved} moved to News (policy, opinion, court, press releases), {dropped} dropped (no US place, reference pages, games)")
    before = len(items)
    for i in items:
        if "countries" not in i:  # news stories: tag countries the same way alerts are tagged
            i["countries"] = find_countries(i["title"], i.get("summary", ""), i.get("source", "")) or ([i["country"]] if i.get("country") else [])
        if CANADA_RE.search(i["title"]) and "Canada" not in i["countries"]:
            i["countries"] = [c for c in i["countries"] if c != "Global"] + ["Canada"]
            if not i.get("country") or i["country"] == "Global":
                i["country"] = i["countries"][0]
    items = [i for i in items if in_region(i)]
    print(f"Region filter (US only): kept {len(items)} of {before} stories")
    items.sort(key=lambda i: i["published"], reverse=True)
    events = build_events(items, now)
    events = [e for e in events if e.get("country") in REGION]
    counts = {}
    try:
        status, _, body = fetch_feed(CDC_MEASLES_URL)
        got = parse_cdc_measles(body.decode("utf-8", "replace")) if status == 200 else None
        if got:
            counts["Measles"] = {**got, "source": "CDC", "url": CDC_MEASLES_URL}
        print(f"CDC measles count: {got['cases']:,} as of {got['as_of']}" if got else f"CDC measles count: not found (HTTP {status})")
    except Exception as exc:  # the page can change or block us; the news-based figure is the fallback
        print(f"[warn] CDC measles count: {str(exc)[:100]}")
    apply_official_counts(events, counts)

    # CDC wastewater data changes weekly; fetch it at most every 6 hours and keep the last good copy.
    ww_path = here / ".cache" / "wastewater.json"
    try:
        ww = json.loads(ww_path.read_text())
    except (OSError, ValueError):
        ww = {}
    age = now - datetime.fromisoformat(ww["fetched_at"]) if ww.get("fetched_at") else timedelta(days=99)
    if age > timedelta(hours=6) or ww.get("errors") or "clinical" not in ww or "counties" not in ww or not (ww.get("clinical") or {}).get("series"):
        fresh = within(150, lambda: wastewater.fetch(lambda u: fetch_feed(u)), {"states": {}, "national": {}, "errors": ["timed out"]})
        clinical = within(120, lambda: surveillance.fetch(lambda u: fetch_feed(u)), {"states": {}, "national": {}, "errors": ["timed out"]})
        fresh["errors"] = fresh.get("errors", []) + clinical.pop("errors", [])
        if clinical.get("states"):
            clinical["series"] = within(60, lambda: surveillance.fetch_series(lambda u: fetch_feed(u)), {})
            fresh["clinical"] = clinical
        elif ww.get("clinical"):
            fresh["clinical"] = ww["clinical"]  # keep last week's if CDC is unreachable
        if fresh.get("states"):
            ww = {**fresh, "fetched_at": now.isoformat()}
            ww_path.parent.mkdir(parents=True, exist_ok=True)
            ww_path.write_text(json.dumps(ww))
        for err in fresh.get("errors", []):
            print(f"[warn] wastewater {err}")
    wastewater.attach(events, ww)
    surveillance.attach(events, ww.get("clinical") or {})
    cl = ww.get("clinical") or {}
    print(f"ER/hospital data: {len(cl.get('states', {}))} states; national " + ", ".join(
        f"{k}: ER {v.get('level')} {v.get('trend')}" for k, v in (cl.get("national", {}).get("er") or {}).items())
        + f"; {sum(1 for e in events if e.get('clinical'))} cards carry it")
    nat = ww.get("national", {})
    print(f"Wastewater: week ending {ww.get('week_end', '?')}, {len(ww.get('states', {}))} states, "
          + ", ".join(f"{k}: {v.get('level') or (str(len(v.get('states_detected', []))) + ' states detected')}" for k, v in nat.items())
          + f"; {sum(1 for e in events if e.get('ww'))} cards carry it")

    print("WWNAT " + json.dumps({"week_end": ww.get("week_end"), "national": ww.get("national")}))
    for st_name, per in sorted(ww.get("states", {}).items()):
        print("WWST " + json.dumps({st_name: per}))
    print("CLNAT " + json.dumps((ww.get("clinical") or {}).get("national", {})))
    for st_name, per in sorted((ww.get("clinical") or {}).get("states", {}).items()):
        print("CLST " + json.dumps({st_name: per}))
    for i in items:
        if i.get("kind") == "Provider safety" and not i.get("drop"):
            print(f"  PROVIDER [{i['topic']} | {i.get('status')}] {', '.join(i.get('states') or [])[:30]} | {i['source'][:25]}: {i['title'][:100]}")
        if i.get("kind") == "Natural hazard":
            print(f"  HAZARD [{i['topic']} | {i.get('status')} | {i.get('risk')}] {', '.join(i.get('states') or i.get('countries') or [])[:40]} | {i['source'][:25]}: {i['title'][:90]}")
        if i.get("kind") == "Social risk":
            print(f"  SOCIAL [{i['topic']}] {', '.join(i.get('states') or i.get('countries') or [])[:40]} | {i['source']}: {i['title'][:100]}")
        if i.get("kind") == "Care access" and not i.get("drop"):
            print(f"  ACCESS [{i['topic']} | {i.get('status')} | {i.get('risk')}] {', '.join(i.get('states') or [])[:40]} | {i['source'][:25]}: {i['title'][:100]}")
        if i.get("kind") == "Public safety":
            print(f"  SAFETY [{i['topic']} | {i.get('status')} | {i.get('risk')}] {', '.join(i.get('states') or i.get('countries') or [])[:40]} | {i['source'][:25]}: {i['title'][:100]}")
        if i.get("kind") == "Major event":
            print(f"  MAJOR [{i['topic']} | {i.get('status')} | {i.get('risk')}] {', '.join(i.get('states') or i.get('countries') or [])[:40]} | {i['source'][:25]}: {i['title'][:100]}")
        if i.get("kind") == "Scam and fraud":
            print(f"  SCAM [{i['topic']}] {i['source']}: {i['title'][:110]}")
    print(f"Recalls linked: {attach_recalls(events, items, now)} recalls matched to foodborne cards; "
          f"{sum(1 for e in events if e.get('recalls'))} cards show them")
    for e in events:
        if e.get("recalls"):
            print(f"  RECALLS on {e['disease']} {e.get('state') or e['country']}: " + " | ".join(r["title"][:80] for r in e["recalls"]))
    hist_path = here / ".cache" / "event_history.json"
    try:
        history = json.loads(hist_path.read_text())
    except (OSError, ValueError):
        history = {}
    history = update_history(events, history)
    history = track_changes(events, history, now)
    print(f"Timelines: {sum(1 for e in events if len(e.get('timeline', [])) > 1)} events with more than one milestone; "
          f"{sum(1 for e in events if e.get('since_yesterday'))} with changes since yesterday")
    try:
        hist_path.write_text(json.dumps(history))
    except OSError as exc:
        print(f"[warn] event history: {exc}")
    for e in events:
        if e.get("lead_days"):
            print(f"  LEAD {e['lead_days']}d before official: {e['disease']} {e.get('state') or e['country']}")
    try:
        guidance_doc = json.loads((Path(__file__).parent / "data" / "guidance.json").read_text())
        state_health = json.loads((Path(__file__).parent / "data" / "state_health.json").read_text())
    except (OSError, ValueError) as exc:
        print(f"[warn] guidance data: {exc}")
        guidance_doc, state_health = {}, {}
    guidance = attach_guidance(events, guidance_doc)
    print(f"Guidance: {len(guidance)} diseases published, {sum(1 for e in events if e['has_guidance'])} events carry it"
          + ("" if guidance else " (hidden until a reviewer is set or publish_unreviewed is true)"))
    near = []
    cluster_stories(items, now, near=near)
    print(f"Top stories: {sum(1 for i in items if i['category'] != 'Alerts')} news stories considered")
    for r, k, a, b in sorted(near, reverse=True)[:12]:
        print(f"  NEAR {r} ({k} shared): {a[:70]} || {b[:70]}")
    print(f"Top stories: {sum(1 for i in items if i['dup_of'])} repeat reports folded into {sum(1 for i in items if i['coverage'] > 1 and not i['dup_of'])} stories")
    print(f"Events: {len(events)} grouped from outbreak notices and early signals")
    us = [e for e in events if e["country"] == "United States" and e["scope"] != "state"]
    local = [e for e in events if e["scope"] == "state"]
    print(f"US events: {len(us)} national, {len(local)} state cards across {len({e['state'] for e in local})} states")
    for e in local[:25]:
        print(f"  STATE {e['state']:<14} {e['disease']:<18} {e['level']:<12} {e['trend']:<8} {e['sources']}src")
    for e in (e for e in events if e["scope"] != "state"):
        figs = e["figures"] and ", ".join(f"{v:,} {k}" for k, v in e["figures"].items() if k in ("deaths", "cases")) or ""
        if e["figures"]:
            figs += f" (from {e['figures']['source']}{', official' if e['figures']['official'] else ', unofficial'})"
        print(f"  EVENT {e['level']:<12} {e['trend']:<8} {e['disease']:<20} {e['country'] or '(no country)':<30} {e['sources']}src {e['reports']}rep {figs}" + (f" [{', '.join(e['states'])}]" if e.get("states") else ""))
        print(f"        e.g. {e['items'][0]['source']}: {e['items'][0]['title'][:90]}")
    used = {it["url"] for e in events for it in e["items"]}
    items = [i for i in items if not i.pop("drop", False)]
    # advice columns, studies and explainers are not early signals, whichever feed they came from
    items = [i for i in items if not (i.get("kind") in ("Early signal", "Outbreak notice") and not i.get("official")
                                      and not is_event_text(i["title"], i.get("source", "")))]
    items = [i for i in items if not i.get("social") or i["url"] in used]  # lone personal posts never show
    alerts, per_kind = [], {}
    for i in items:  # newest first; cap each alert kind so one busy kind cannot push the others out
        if i["category"] != "Alerts":
            continue
        k = i.get("kind") or ""
        per_kind[k] = per_kind.get(k, 0) + 1
        if per_kind[k] <= (150 if k in ("Provider safety", "Recall") else 60):
            alerts.append(i)
    print("Alerts kept per kind:", {k: min(v, 150 if k in ("Provider safety", "Recall") else 60) for k, v in per_kind.items()}, "of", per_kind)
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
        {"generated_at": now.isoformat(), "shortages": shortages, "health": {"feeds": len(sources), "failed": sum(1 for x in sources if not x["ok"]),
                                                     "seconds": round(time.time() - run_start)}, "sources": sources, "items": items, "events": events,
         "guidance": guidance, "state_health": state_health if guidance else {}, "guidance_updated": guidance_doc.get("updated", ""),
         "wastewater": {k: ww.get(k) for k in ("week_end", "fetched_at", "states", "national") if ww.get(k)},
         "clinical": {k: v for k, v in (ww.get("clinical") or {}).items() if k not in ("counties", "county_week", "series")}},
        ensure_ascii=False, indent=1))
    print(f"Wrote {len(items)} items to {out}")
    try:  # Be aware: the two-week outlook, and today's snapshot for the track record
        import outlook
        hist_path = ".cache/outlook_history.jsonl"
        news_now = json.loads(out.read_text())
        ol = outlook.build(news_now, now, outlook.load_history(hist_path), series=(ww.get("clinical") or {}).get("series") or {})
        if outlook.save_snapshot(hist_path, outlook.snapshot(ol, now)):
            open(".cache/history_changed", "w").close()
            print("Outlook history: added today's snapshot")
        (out.parent / "outlook.json").write_text(json.dumps(ol, ensure_ascii=False, separators=(",", ":")))
        print(f"Outlook: {len(ol['states'])} states, track record {ol['track']}")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] outlook: {exc}")
    try:  # Early warnings for family places (early_warning.py): red cards on the site, pushes from the Pro worker
        import early_warning
        import local
        ol_now = json.loads((out.parent / "outlook.json").read_text()) if (out.parent / "outlook.json").exists() else {}
        ew = early_warning.build(json.loads(out.read_text()), ol_now, now, dict(local.CODE))
        (out.parent / "warnings.json").write_text(json.dumps(ew, ensure_ascii=False, separators=(",", ":")))
        import collections
        tiers = collections.Counter(w["tier"] for w in ew["warnings"])
        print(f"Early warnings: {ew['count']} ({tiers.get('Warning', 0)} warnings, {tiers.get('Watch', 0)} watches) across {len({w['state'] for w in ew['warnings']})} states")
        for w in ew["warnings"][:8]:
            print(f"  EW {w['tier']:7} {w['score']:3} {w['state']} {w['kind']:11} {w.get('title', '')[:80]}")
        try:  # track record: when we warned vs when officials confirmed (ewtrack.py), kept on the history branch
            import ewtrack
            ch, tr = ewtrack.record(".cache/warning_ledger.json", ew["warnings"], now)
            if ch:
                open(".cache/history_changed", "w").close()
            print(f"EW track: {tr['signals']} signals since {tr['since']}, early signals {tr['early_signals']}, weather lead {tr['weather_median_hours_before_onset']} h")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] ew track: {exc}")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] early warnings: {exc}")
    try:  # Embeddable widget for organizations: a few KB per visit instead of the whole news file
        import widget_data
        ol_now = json.loads((out.parent / "outlook.json").read_text()) if (out.parent / "outlook.json").exists() else {}
        wd = widget_data.build(json.loads(out.read_text()), ol_now, now)
        (out.parent / "widget.json").write_text(json.dumps(wd, ensure_ascii=False, separators=(",", ":")))
        print(f"Widget: {wd['us']['alerts']} US alerts in 24 h, {sum(1 for v in wd['states'].values() if v['alerts'])} states with alerts")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] widget: {exc}")
    try:  # Health threat report card for each state (report_card.py)
        import report_card
        ol_now = json.loads((out.parent / "outlook.json").read_text()) if (out.parent / "outlook.json").exists() else {}
        grades = report_card.build(json.loads(out.read_text()), ol_now, now)
        (out.parent / "grades.json").write_text(json.dumps(grades, ensure_ascii=False, separators=(",", ":")))
        import collections
        print("Report cards: " + ", ".join(f"{k or 'not graded'} {n}" for k, n in sorted(collections.Counter(v["grade"] for v in grades["states"].values()).items())))
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] report cards: {exc}")
    try:  # RSS feeds per state and topic, for Feedly and other news readers (rss_feeds.py)
        import rss_feeds
        fr = rss_feeds.write_feeds(json.loads(out.read_text()), out.parent, now)
        print(f"Feeds: {fr['us']} US alerts in 7 days, {fr['states']} state feeds, {fr['topics']} topic feeds")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] feeds: {exc}")
    try:  # FDA warning letters, loaded by the site only when a quick check or a recall pop-up needs them
        import fda_warnings
        letters = fda_warnings.fetch(now)
        (out.parent / "warnings.json").write_text(json.dumps({"updated": now.isoformat(), "letters": [
            {"c": w["company"], "k": w["key"], "n": w["num"], "d": w["date"], "u": w["url"]} for w in letters]}, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] FDA warning letters: {exc}")
    try:  # big product-injury lawsuits in federal court (court_cases.py), loaded by the site only for medicine, recall and product cards
        import court_cases
        cd = court_cases.fetch(now)
        (out.parent / "court.json").write_text(json.dumps(court_cases.site_json(cd, now), ensure_ascii=False, separators=(",", ":")))
        print(f"Court cases: {len(cd.get('cases', []))} product cases from the list of {cd.get('report_date') or 'unknown date'}")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] court cases: {exc}")
    print(f"Translations this run: {_via['deepl']} by DeepL, {_via['google']} by Google, {len(_cache)} cached")
    print(f"HEALTH feeds={len(sources)} failed={sum(1 for x in sources if not x['ok'])} seconds={round(time.time() - run_start)}")
    try:
        print(f"State pages: {pages.write_state_pages(out.parent)} written, plus sitemap.xml")
        try:
            import item_pages
            _all, _fresh = item_pages.write_all(out.parent)
            print(f"Search pages: {len(_all)} (alerts, shortages, outbreaks, hubs); {len(_fresh)} new for IndexNow")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] search pages: {exc}")
        n_local = places.write_local_files(out.parent, ww, ww.get("clinical"), facilities)
        print(f"Local files: {n_local} states; counties with ER data: {sum(len(v) for v in (ww.get('clinical') or {}).get('counties', {}).values())}, "
              f"with wastewater sites: {sum(len(v) for v in ww.get('counties', {}).values())}; "
              f"reports naming a county or city: {sum(1 for i in items if i.get('counties') or i.get('cities'))}")
        for code in ("TX", "WI"):
            try:
                ld = json.loads((out.parent / "local" / f"{code}.json").read_text())
                ld["counties"] = {k: v for k, v in ld["counties"].items() if v.get("er") or v.get("ww")}
                ld["cities"] = {}
                print(f"LOCALJSON {code} " + json.dumps(ld, separators=(",", ":")))
            except (OSError, ValueError):
                pass
        for i in items:
            if i.get("counties") or i.get("cities"):
                print(f"  LOCAL {', '.join((i.get('counties') or []) + (i.get('cities') or []))[:60]} | {i['title'][:90]}")
    except OSError as exc:
        print(f"[warn] state pages: {exc}")
    try:
        prev_path.parent.mkdir(parents=True, exist_ok=True)
        prev_path.write_text(json.dumps({"items": items}, ensure_ascii=False))
    except OSError as exc:
        print(f"[warn] could not save previous run: {exc}")

    # RSS feeds of alerts, so an email service can send them (see README).
    write_rss(out.parent / "alerts.xml", "Sanivius alerts", "Recalls, safety notices and health alerts", alerts)
    for kind in sorted({i["kind"] for i in alerts if i["kind"]}):
        slug = re.sub(r"[^a-z0-9]+", "-", kind.lower()).strip("-")
        write_rss(out.parent / f"alerts-{slug}.xml", f"Sanivius alerts: {kind}", kind,
                  [i for i in alerts if i["kind"] == kind])


if __name__ == "__main__":
    main()

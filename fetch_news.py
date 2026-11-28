#!/usr/bin/env python3
"""Fetch RSS/Atom feeds listed in feeds.json and write site/news.json.

Usage: python fetch_news.py [--feeds feeds.json] [--out site/news.json]
Stores only headline, short snippet, thumbnail URL and link; never full article text.
"""
import argparse
import hashlib
import html
import json
import re
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import feedparser

USER_AGENT = "CareBriefBot/1.0 (news aggregator; links back to publishers)"
MAX_PER_FEED = 15
MAX_TOTAL = 150
MAX_AGE_DAYS = 3
SNIPPET_CHARS = 220

# Simple keyword rules: the first match on the headline sets the tab.
# Anything that matches nothing keeps the feed's default category. Edit freely.
CATEGORY_RULES = [
    ("Insurance", r"\b(insurer|insurers|insurance|medicare|medicaid|payer|payers|premium|premiums|coverage|aca|marketplace)\b"),
    ("Drugs", r"\b(fda|drug|drugs|pharma|biotech|vaccine|vaccines|trial|approval|approves|gene therapy)\b"),
    ("Policy", r"\b(cms|hhs|congress|senate|house|bill|rule|rules|law|regulation|policy|court|budget)\b"),
    ("Health Tech", r"\b(ai|artificial intelligence|digital|app|telehealth|software|cyber|ehr|data|startup|wearable)\b"),
    ("Hospitals", r"\b(hospital|hospitals|health system|nurse|nurses|physician|physicians|clinic|clinics|staffing|rural)\b"),
]
RULES = [(name, re.compile(rx, re.I)) for name, rx in CATEGORY_RULES]


def classify(title, default):
    for name, rx in RULES:
        if rx.search(title):
            return name
    return default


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


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds", default=str(here / "feeds.json"))
    ap.add_argument("--out", default=str(here / "site" / "news.json"))
    args = ap.parse_args()

    socket.setdefaulttimeout(20)
    feeds = json.loads(Path(args.feeds).read_text())
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=MAX_AGE_DAYS)

    items, sources = [], []
    seen_urls, seen_titles = set(), set()

    for feed in feeds:
        count, ok = 0, True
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
                    "category": classify(title, feed["category"]),
                    "published": when.isoformat(),
                    "summary": clean(e.get("summary") or e.get("description")),
                    "image": image_of(e),
                })
                count += 1
        except Exception as exc:  # one bad feed must not stop the run
            ok = False
            print(f"[warn] {feed['name']}: {exc}")
        sources.append({"name": feed["name"], "category": classify(title, feed["category"]), "count": count, "ok": ok})
        print(f"{feed['name']}: {count} items")

    items.sort(key=lambda i: i["published"], reverse=True)
    items = items[:MAX_TOTAL]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"generated_at": now.isoformat(), "sources": sources, "items": items},
        ensure_ascii=False, indent=1))
    print(f"Wrote {len(items)} items to {out}")


if __name__ == "__main__":
    main()

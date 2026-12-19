"""Place, disease and figure detection, and grouping of reports into events.

Rule-based on purpose: no AI model, no running cost, and every label can be explained.
"""
import hashlib
import json
import re
from pathlib import Path
from datetime import datetime, timedelta, timezone

COUNTRIES = """Afghanistan|Albania|Algeria|Andorra|Angola|Argentina|Armenia|Australia|Austria|Azerbaijan|Bahamas|Bahrain|Bangladesh|Barbados|Belarus|Belgium|Belize|Benin|Bhutan|Bolivia|Bosnia and Herzegovina|Botswana|Brazil|Brunei|Bulgaria|Burkina Faso|Burundi|Cabo Verde|Cambodia|Cameroon|Canada|Central African Republic|Chad|Chile|China|Colombia|Comoros|Congo|Republic of the Congo|Costa Rica|Côte d'Ivoire|Croatia|Cuba|Cyprus|Czechia|Democratic Republic of the Congo|Denmark|Djibouti|Dominica|Dominican Republic|Ecuador|Egypt|El Salvador|Equatorial Guinea|Eritrea|Estonia|Eswatini|Ethiopia|Fiji|Finland|France|Gabon|Gambia|Germany|Ghana|Greece|Grenada|Guatemala|Guinea|Guinea-Bissau|Guyana|Haiti|Honduras|Hong Kong|Hungary|Iceland|India|Indonesia|Iran|Iraq|Ireland|Israel|Italy|Jamaica|Japan|Jordan|Kazakhstan|Kenya|Kosovo|Kuwait|Kyrgyzstan|Laos|Latvia|Lebanon|Lesotho|Liberia|Libya|Lithuania|Luxembourg|Madagascar|Malawi|Malaysia|Maldives|Mali|Malta|Mauritania|Mauritius|Mexico|Moldova|Mongolia|Montenegro|Morocco|Mozambique|Myanmar|Namibia|Nepal|Netherlands|New Zealand|Nicaragua|Niger|Nigeria|North Korea|North Macedonia|Norway|Oman|Pakistan|Palestine|Panama|Papua New Guinea|Paraguay|Peru|Philippines|Poland|Portugal|Qatar|Romania|Russia|Rwanda|Saudi Arabia|Senegal|Serbia|Sierra Leone|Singapore|Slovakia|Slovenia|Somalia|South Africa|South Korea|South Sudan|Spain|Sri Lanka|Sudan|Suriname|Sweden|Switzerland|Syria|Taiwan|Tajikistan|Tanzania|Thailand|Timor-Leste|Togo|Trinidad and Tobago|Tunisia|Turkey|Turkmenistan|Uganda|Ukraine|United Arab Emirates|United Kingdom|Uruguay|Uzbekistan|Venezuela|Vietnam|Yemen|Zambia|Zimbabwe""".split("|")
ALIASES = {
    "DRC": "Democratic Republic of the Congo", "Congo": "Democratic Republic of the Congo", "DR Congo": "Democratic Republic of the Congo",
    "Democratic Republic of Congo": "Democratic Republic of the Congo", "Congo-Kinshasa": "Democratic Republic of the Congo",
    "UK": "United Kingdom", "Britain": "United Kingdom", "England": "United Kingdom", "Scotland": "United Kingdom", "Wales": "United Kingdom",
    "UAE": "United Arab Emirates", "Ivory Coast": "Côte d'Ivoire", "Cote d'Ivoire": "Côte d'Ivoire", "Burma": "Myanmar",
    "Türkiye": "Turkey", "Cape Verde": "Cabo Verde", "Gaza": "Palestine", "West Bank": "Palestine", "Swaziland": "Eswatini",
    "Viet Nam": "Vietnam", "Lao PDR": "Laos", "Korea": "South Korea",
}
US_JURISDICTIONS = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Puerto Rico", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"]
POSTAL = dict(zip("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA PR RI SC SD TN TX UT VT VA WA WV WI WY".split(), US_JURISDICTIONS))
US_STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "Florida", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington State", "West Virginia", "Wisconsin", "Wyoming", "District of Columbia", "Puerto Rico"]


def _alt(words):
    return "|".join(sorted((re.escape(w) for w in words), key=len, reverse=True))


# Case-sensitive on purpose, so "turkey" the bird and "chad" the name are not read as countries.
COUNTRY_RE = re.compile(r"(?<![\w-])(" + _alt(COUNTRIES + list(ALIASES)) + r")(?![\w-])")
TURKEY_BIRD_RE = re.compile(r"Turkey(?=\s+(farms?|flocks?|meat|producers?|plants?))")
STATE_RE = re.compile(r"(?<![\w-])(" + _alt(US_STATES) + r")(?![\w-])")
US_CUE_RE = re.compile(r"\b(United States|U\.S\.A?\.?|USA|CDC|HHS|FDA|state health department|county health)\b")
AMBIGUOUS_CODES = {"IN", "OR", "ME", "OK", "HI", "ID", "LA", "PA", "DE", "AL", "MA", "OH"}
POSTAL_RE = re.compile(r"(?:,|\()\s*(" + "|".join(POSTAL) + r")(?![A-Za-z])")
DOTTED_RE = re.compile(r"(?:,|\()\s*([A-Z]\.[A-Z]\.)")
DC_RE = re.compile(r"\bD\.?C\.?(?![A-Za-z])|District of Columbia")
STATE_NAME_RE = re.compile(r"(?<![\w-])(" + _alt([n for n in US_JURISDICTIONS if n != "Washington"] + ["Washington State", "Washington state"]) + r")(?![\w-])")
TRUSTED_PLACE_SOURCES = ("WHO", "ECDC", "CDC Travel")
GLOBAL_RE = re.compile(r"\b(global|worldwide|multi-?country|multi-?region(al)?|several countries)\b", re.I)
# Headlines about research, policy or conferences mention diseases and countries but are not events.
NON_EVENT_RE = re.compile(r"\b(study|studies|researchers?|scientists?|trials?|prevalence|analysis|review|survey|preprint|"
                          r"candidate vaccines?|vaccine (coverage|deal|access|rollout)|coverage|welcomes?|lift(s|ed|ing)?|restrictions?|"
                          r"conference|summit|webinar|funding|grants?|awards?|market|bred mosquitoes|evidence|"
                          r"blame|opinion|op-ed|podcast|youtube|newsletter|advice|tips|how to|explained|myths?|warning signs|lessons|"
                          r"won.?t let me|dear (abby|annie)|ask (amy|ellie|eric)|my (ex|ex-wife|ex-husband|wife|husband|son|daughter|partner|kids?|child|mom|dad|mother|father))\b|\?|"
                          r"^(Nature|Lancet|MMWR|Eurosurveillance|Microorganisms|One Health|Viruses|J\s|medRxiv|bioRxiv|Emerg Infect Dis)", re.I)
EVENT_TRUSTED = ("CDC Travel", "ECDC")  # their titles are event titles, so the filter is not applied


def is_event_text(title, source=""):
    """False for headlines about research, policy or conferences rather than an outbreak or hazard."""
    return source.startswith(EVENT_TRUSTED) or not NON_EVENT_RE.search(title or "")


_PLACES = None


def _places():
    """Lazy-load data/us_places.json: unambiguous US cities and counties -> postal code."""
    global _PLACES
    if _PLACES is None:
        try:
            raw = json.loads((Path(__file__).resolve().parent / "data" / "us_places.json").read_text())
        except (OSError, ValueError):
            raw = {"cities": {}, "counties": {}}
        cities, counties = raw["cities"], raw["counties"]
        city_re = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, cities), key=len, reverse=True)) + r")(?![\w-])") if cities else None
        county_re = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, counties), key=len, reverse=True)) + r")\s+(?:County|Parish)\b") if counties else None
        _PLACES = (city_re, cities, county_re, counties)
    return _PLACES


def _place_states(text):
    """States implied by a US city or county named in the text (county names are strong; cities need a US context)."""
    city_re, cities, county_re, counties = _places()
    hits = []
    if county_re:
        hits += [(m.start(), POSTAL[counties[m.group(1)]]) for m in county_re.finditer(text) if counties[m.group(1)] in POSTAL]
    if city_re:
        hits += [(m.start(), POSTAL[cities[m.group(1)]]) for m in city_re.finditer(text) if cities[m.group(1)] in POSTAL]
    return [st for _, st in sorted(hits)]


def find_states(title, summary="", official=False):
    """US states, DC and Puerto Rico named in a report (50 states + DC + PR = 52), in order of appearance.

    A bare 'Washington' is ignored because it usually means the capital or the government.
    """
    out = []

    def scan(text):
        hits = []
        for m in STATE_NAME_RE.finditer(text or ""):
            hits.append((m.start(), "Washington" if m.group(1).startswith("Washington") else m.group(1)))
        for m in POSTAL_RE.finditer(text or ""):
            code, before, after = m.group(1), (text or "")[:m.start()], (text or "")[m.end():]
            if not re.search(r"[A-Z][a-z]+(?:\s[A-Z][a-z]+)*$", before):
                continue  # a code must follow a capitalised place name: "Lubbock, TX"
            if code in AMBIGUOUS_CODES and not re.match(r"\s*(?:$|[).,;:\]]|[-\u2013\u2014]\s)", after):
                continue  # IN, OR, ME... only count at the end of a phrase: "Portland, OR"
            hits.append((m.start(), POSTAL[code]))
        for m in DOTTED_RE.finditer(text or ""):
            code = m.group(1).replace(".", "")  # AP style: "Eddy County, N.M."
            if code in POSTAL:
                hits.append((m.start(), POSTAL[code]))
        for m in DC_RE.finditer(text or ""):
            hits.append((m.start(), "District of Columbia"))
        if not hits and not [c for c in find_countries(text or "") if c != "United States"]:
            hits = [(i, st) for i, st in enumerate(_place_states(text or ""))]  # "Lubbock", "Gaines County"
        for _, name in sorted(hits):
            if name not in out:
                out.append(name)

    scan(title)
    if not out and official:
        scan(summary)
    return out[:6]


def find_countries(title, summary="", source=""):
    """Countries named in a report, best first (at most 3). Empty when none are clear."""
    found = []

    def scan(text):
        text = TURKEY_BIRD_RE.sub(" ", text or "")
        hit_state = bool(STATE_RE.search(text))
        text = STATE_RE.sub(" ", text)  # so "New Mexico" is not read as Mexico
        for m in COUNTRY_RE.finditer(text):
            c = ALIASES.get(m.group(1), m.group(1))
            if c not in found:
                found.append(c)
        if (hit_state or US_CUE_RE.search(text)) and "United States" not in found:
            found.append("United States")

    scan(title)
    if not found and GLOBAL_RE.search(title or ""):
        return ["Global"]
    if not found and source.startswith(TRUSTED_PLACE_SOURCES):
        scan(summary)
    return found[:3]


DISEASES = [
    ("Cholera", r"cholera|c[óo]lera"), ("Measles", r"measles|sarampi[óo]n|rougeole|masern|sarampo"),
    ("Ebola", r"ebola"), ("Marburg", r"marburg"), ("Mpox", r"mpox|monkeypox"),
    ("Avian influenza", r"avian (influenza|flu)|bird flu|\bh\d+n\d+\b|\bhpai\b|highly pathogenic|grippe aviaire|gripe aviar"),
    ("Dengue", r"dengue"), ("Polio", r"polio"), ("Chikungunya", r"chikungunya"), ("Nipah", r"nipah"),
    ("COVID-19", r"covid|sars-cov-2|coronavirus"), ("Influenza", r"\binfluenza\b|\bflu\b"),
    ("Salmonella", r"salmonella"), ("Listeria", r"listeria"), ("E. coli", r"e\. ?coli|escherichia"),
    ("Hepatitis A", r"hepatitis a\b"), ("Meningitis", r"meningitis|meningococc"), ("Anthrax", r"anthrax"),
    ("Plague", r"\bplague\b"), ("Typhoid", r"typhoid"), ("Yellow fever", r"yellow fever"), ("Zika", r"\bzika\b"),
    ("Whooping cough", r"whooping cough|pertussis"), ("Malaria", r"malaria"), ("Lassa fever", r"lassa"),
    ("Diphtheria", r"diphtheria"), ("Rabies", r"rabies"), ("RSV", r"\brsv\b|respiratory syncytial"),
    ("Contaminated medicine", r"contaminated (cough syrup|medicine|drug)|cough syrup|counterfeit|fake (drug|medicine)"),
]
DISEASE_RES = [(n, re.compile(rx, re.I)) for n, rx in DISEASES]
EVENT_WINDOW_DAYS = 21

FIG_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:new |suspected |confirmed |probable |additional |more )*"
                    r"(deaths?|fatalit(?:y|ies)|(?:[A-Za-z-]{3,20}\s+)?(?:cases?|infections?|illnesses)|(?:people )?(?:died|infected|sickened))\b", re.I)


ENGLISH_WORDS = re.compile(r"\b(the|and|in|of|to|is|are|for|on|with|at|from|as|by|has|have|reports?|cases?|new)\b", re.I)


def looks_english(text):
    """Rough check used for social posts, which are not translated: at least two common English words."""
    return len(ENGLISH_WORDS.findall(text or "")) >= 2


def tidy_post(text):
    """Make a social post usable as a headline: drop links, hashtag marks and extra spaces."""
    text = re.sub(r"https?://\S+|www\.\s?\S+", " ", text or "")
    text = re.sub(r"\S*\.[a-z]{2,}/\S*(\s+/\S*)*", " ", text, flags=re.I)  # bare or cut-off links such as site.com/a/b /29
    text = text.replace("#", " ")
    return re.sub(r"\s+", " ", text).strip(" :-–—")


def disease_of(text):
    for name, rx in DISEASE_RES:
        if rx.search(text):
            return name
    return ""


NATIONWIDE_RE = re.compile(r"\b(nationwide|nationally|national (total|count)|across the (u\.?s\.?|us|country|nation)|in the (u\.?s\.?|us|united states) (this|so far)|u\.?s\.? total)\b", re.I)


def figures_of(text):
    """Largest 'deaths' and 'cases' numbers stated in a report, e.g. {'deaths': 12, 'cases': 150}."""
    out = {}
    for m in FIG_RE.finditer(text or ""):
        n = int(m.group(1).replace(",", ""))
        if 1990 <= n <= 2100 and "," not in m.group(1):
            continue  # a year, not a count
        kind = "deaths" if re.match(r"death|fatal|died", m.group(2), re.I) or "died" in m.group(2).lower() else "cases"
        out[kind] = max(out.get(kind, 0), n)
    return out


def _top_states(rows):
    counts = {}
    for r in rows:
        for st in r.get("states") or []:
            counts[st] = counts.get(st, 0) + 1
    return [st for st, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))][:8]


def _make_event(disease, country, rows, now, state=""):
    """One event card from the reports about a disease in a place (and optionally one state). None if too weak to show."""
    rows = sorted(rows, key=lambda r: r["published"], reverse=True)
    names = {r["source"] for r in rows if not r.get("social")}
    origins = {r.get("origin") or r["source"] for r in rows if r.get("social")}
    official = sorted({r["source"] for r in rows if r.get("official")})
    recent = sum(1 for r in rows if datetime.fromisoformat(r["published"]) >= now - timedelta(hours=72))
    older = len(rows) - recent
    first = min(r["published"] for r in rows)
    first_official = min((r["published"] for r in rows if r.get("official")), default=None)
    first_row = min(rows, key=lambda r: r["published"])
    first_off_row = min((r for r in rows if r.get("official")), key=lambda r: r["published"], default=None)
    new_24h = sum(1 for r in rows if datetime.fromisoformat(r["published"]) >= now - timedelta(hours=24))
    if not names and len(origins) < 2:
        return None  # one individual's post is not an event
    if official:
        level, why = "Confirmed", "Reported by an official agency (" + ", ".join(official) + ")"
    elif len(names) >= 2:
        level, why = "Corroborated", "Reported by " + str(len(names)) + " independent sources, none an official agency yet"
    elif names:
        level, why = "Unconfirmed", "Single source so far; no official agency feed we follow has reported it"
    else:
        level, why = "Unconfirmed", "Only posts by " + str(len(origins)) + " individuals so far (personal blogs and social media); treat as a rumor until a news outlet or agency confirms"
    if datetime.fromisoformat(first) >= now - timedelta(hours=48):
        trend = "New"
    elif recent == 0:
        trend = "Quiet"
    elif recent > older:
        trend = "Rising"
    else:
        trend = "Ongoing"
    # Figures come from the newest official report if there is one, else the newest report, and say which.
    figs = None
    for r in sorted(rows, key=lambda r: (not r.get("official"), -datetime.fromisoformat(r["published"]).timestamp())):
        if r.get("social"):
            continue  # a number from a personal blog or social post is never shown as a case count
        text = r["title"] + " " + (r["summary"] or "")
        if state and not r.get("official") and NATIONWIDE_RE.search(text):
            continue  # a state card must not show a national total from a local story
        f = figures_of(text)
        if f:
            figs = {**f, "source": r["source"], "official": bool(r.get("official"))}
            break
    return {
        "id": hashlib.sha1(f"{disease}|{country}|{state}".encode()).hexdigest()[:10],
        "disease": disease, "country": country, "state": state, "level": level, "trend": trend, "why": why,
        "states": [state] if state else (_top_states(rows) if country == "United States" else []),
        "figures": figs, "reports": len(rows), "sources": len(names) + len(origins),
        "first_seen": first, "first_official": first_official, "last_seen": rows[0]["published"],
        "first_source": "" if first_row.get("social") else first_row["source"],
        "first_official_source": first_off_row["source"] if first_off_row else "", "new_24h": new_24h,
        "items": [{"title": r["title"], "url": r["url"], "source": r["source"], "official": bool(r.get("official")),
                   "published": r["published"], "language": r.get("language", ""), "original_title": r.get("original_title", "")}
                  for r in rows[:8]],
    }


def build_events(items, now):
    """Group reports about the same disease and place into one event and label how well supported it is.

    The label depends on the kind of sources, how many independent ones, and how recent. It says how
    well supported a report is, not how risky it is for any person.
    """
    cutoff = now - timedelta(days=EVENT_WINDOW_DAYS)
    groups = {}
    for i in items:
        if i["category"] != "Alerts" or i["kind"] not in ("Outbreak notice", "Early signal"):
            continue
        if datetime.fromisoformat(i["published"]) < cutoff:
            continue
        if not is_event_text(i["title"], i["source"]):
            continue
        text = i["title"] + " " + (i["summary"] or "")
        disease = disease_of(text)
        if not disease:
            continue
        cs = (i.get("countries") or [i.get("country") or ""])[:3]
        if "United States" in cs and len([c for c in cs if c]) > 1 and not i.get("states"):
            # "CDC watches Nipah in India": the outbreak is in India, not the US, unless a US state is named.
            cs = [c for c in cs if c != "United States"]
        for country in cs:
            # A report with no place is too loose to group with others; only official ones make a card.
            if not country and not i.get("official"):
                continue
            groups.setdefault((disease, country), []).append(i)
    events = []
    for (disease, country), rows in groups.items():
        ev = _make_event(disease, country, rows, now)
        if ev:
            ev["scope"] = "national" if country == "United States" else "country"
            events.append(ev)
        if country == "United States":
            # One card per state too, built only from that state's own reports, so a national figure never lands on a state.
            for st in sorted({st for r in rows for st in (r.get("states") or [])}):
                ev = _make_event(disease, country, [r for r in rows if st in (r.get("states") or [])], now, state=st)
                if ev:
                    ev["scope"] = "state"
                    events.append(ev)
    # Link country-level cards to an official notice for the same disease, for example a multi-country outbreak.
    for e in events:
        if e["level"] == "Confirmed":
            continue
        for o in events:
            if o is not e and o["level"] == "Confirmed" and o["disease"] == e["disease"] and o["country"] in ("Global", e["country"]) and o.get("scope") != "state":
                off = next((r for r in o["items"] if r["official"]), o["items"][0])
                e["related"] = {"title": off["title"], "url": off["url"], "source": off["source"], "country": o["country"]}
                break

    # Active events first (New, Rising, Ongoing before Quiet), then better supported, then most recent.
    rank = {"Confirmed": 0, "Corroborated": 1, "Unconfirmed": 2}
    active = {"New": 0, "Rising": 0, "Ongoing": 0, "Quiet": 1}
    events.sort(key=lambda e: e["last_seen"], reverse=True)
    events.sort(key=lambda e: (active[e["trend"]], rank[e["level"]]))
    wide = [e for e in events if e["scope"] != "state"]
    local = [e for e in events if e["scope"] == "state"]
    return wide[:40] + local[:120]


# ---- Top stories: group the same story from several outlets, then rank by importance -------------------------------

STORY_STOP = set("""the and for with from that this these those after over says say said will has have had how why what who not
but more than into about their his her they you your our can could would may just amid via vs new its are was were been being
also still now out off one two three year years week weeks day days today first last next report reports reported
""".split())
WORD = re.compile(r"[a-z][a-z0-9'-]{2,}")
CATEGORY_WEIGHT = {"Policy": 1.2, "Drugs": 1.1, "Hospitals": 1.0, "Health Tech": 1.0, "Insurance": 1.0, "Voices": 0.7, "Alerts": 0.6}


def _story_words(title):
    return {w.strip("'-") for w in WORD.findall(title.lower()) if w not in STORY_STOP}


def cluster_stories(items, now, window_hours=72, near=None):
    """Mark repeat coverage of one story and score each story.

    Reports from different outlets are the same story when their headlines share most of their key words and were
    published within three days. The first report in time stays visible; the others get `dup_of` and are listed
    under it as `also`. Alerts are left alone because the event cards already group them.
    Sets on each item: coverage (outlets reporting it), also (up to 4 other outlets), dup_of, score.
    """
    news = [i for i in items if i["category"] != "Alerts"]
    words = {i["id"]: _story_words(i["title"]) for i in news}
    stamp = {i["id"]: datetime.fromisoformat(i["published"]).timestamp() for i in news}
    parent = {i["id"]: i["id"] for i in news}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_time = sorted(news, key=lambda i: stamp[i["id"]])
    for n, a in enumerate(by_time):
        wa = words[a["id"]]
        for b in by_time[n + 1:]:
            if stamp[b["id"]] - stamp[a["id"]] > window_hours * 3600:
                break
            if a["source"] == b["source"]:
                continue
            wb = words[b["id"]]
            shared = len(wa & wb)
            ratio = shared / max(1, min(len(wa), len(wb)))
            if shared >= 3 and ratio >= 0.6:
                parent[find(b["id"])] = find(a["id"])
            elif near is not None and shared >= 2 and ratio >= 0.3:
                near.append((round(ratio, 2), shared, a["title"], b["title"]))  # a near miss, logged so the threshold can be tuned
    groups = {}
    for i in news:
        groups.setdefault(find(i["id"]), []).append(i)
    for i in items:
        i["coverage"], i["also"], i["dup_of"] = 1, [], ""
    for rows in groups.values():
        rows.sort(key=lambda r: (not r.get("image"), stamp[r["id"]]))  # keep the one with a picture, else the first to report
        lead = rows[0]
        outlets = []
        for r in rows:
            if r["source"] not in outlets:
                outlets.append(r["source"])
        lead["coverage"] = len(outlets)
        lead["also"] = [{"source": r["source"], "url": r["url"]} for r in rows[1:] if r["source"] != lead["source"]][:4]
        for r in rows[1:]:
            r["dup_of"] = lead["id"]
            r["coverage"] = lead["coverage"]
    for i in items:
        age_h = max(0.0, (now.timestamp() - datetime.fromisoformat(i["published"]).timestamp()) / 3600)
        recency = 0.5 ** (age_h / 18)
        i["score"] = round((1 + 1.2 * (i["coverage"] - 1)) * (0.4 + recency) * CATEGORY_WEIGHT.get(i["category"], 1.0)
                           + (0.15 if i.get("image") else 0) + (0.2 if i.get("official") else 0), 3)


# ---- Official counts read straight from an agency page --------------------------------------------------------------

CDC_MEASLES_RE = re.compile(r"As of ([A-Z][a-z]+ \d{1,2}, \d{4}),\s*([\d,]+)\s+confirmed\*{0,2}\s+measles cases", re.I)


def parse_cdc_measles(html):
    """The year-to-date US measles count CDC states on its measles page, e.g. {'cases': 6039, 'as_of': '2026-11-24'}. None if absent."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or ""))
    m = CDC_MEASLES_RE.search(text)
    if not m:
        return None
    try:
        as_of = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None
    return {"cases": int(m.group(2).replace(",", "")), "as_of": as_of}


def apply_official_counts(events, counts):
    """Put an agency's own count on the national US card for that disease, replacing any figure picked from a news report.
    A count picked from a news report for one state is dropped when it is 20% or more of the official national count:
    local stories usually quote the national total ("1,864 cases nationwide"), and it would read as the state's."""
    for e in events:
        if e.get("scope") == "national" and e["country"] == "United States":
            c = counts.get(e["disease"])
            if c:
                e["figures"] = {"cases": c["cases"], "source": c["source"], "official": True, "as_of": c["as_of"], "url": c["url"]}
    for e in events:
        f, c = e.get("figures") or {}, counts.get(e.get("disease"))
        if e.get("scope") == "state" and f and not f.get("official") and c and f.get("cases") and f["cases"] >= 0.2 * c["cases"]:
            f.pop("cases")
            e["figures"] = f if f.get("deaths") else None


def published_guidance(guidance):
    """The disease guidance that may be shown: everything when publish_unreviewed is on, otherwise only entries a reviewer has signed."""
    out = {}
    for name, g in (guidance.get("diseases") or {}).items():
        if guidance.get("publish_unreviewed") or g.get("reviewed"):
            out[name] = {k: g[k] for k in ("prevention", "sick", "clinicians", "links", "reviewed") if g.get(k)}
    return out


def attach_guidance(events, guidance):
    """Flag Confirmed and Corroborated events that have 'What to do' guidance. Returns the guidance map to publish alongside the events."""
    shown = published_guidance(guidance)
    for e in events:
        e["has_guidance"] = bool(e.get("level") in ("Confirmed", "Corroborated") and e.get("disease") in shown)
    return shown


SEASONAL = ("COVID-19", "Influenza", "RSV")
FOODBORNE = ("Salmonella", "Listeria", "E. coli", "Hepatitis A")


def _safe_dt(s):
    """Parse an ISO time; a malformed one counts as very old instead of stopping the run."""
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return datetime(1970, 1, 1, tzinfo=timezone.utc)


def attach_recalls(events, items, now, days=45):
    """Link recalls that name the same germ to foodborne threat cards in the US (national and state cards)."""
    cutoff = now - timedelta(days=days)
    recalls = {}
    for i in items:
        if i.get("kind") != "Recall" or _safe_dt(i.get("published")) < cutoff:
            continue
        d = disease_of(i["title"] + " " + (i.get("summary") or ""))
        if d in FOODBORNE:
            recalls.setdefault(d, []).append({"title": i["title"], "url": i["url"], "source": i["source"], "published": i["published"]})
    for e in events:
        if e.get("country") == "United States" and e.get("disease") in recalls:
            e["recalls"] = sorted(recalls[e["disease"]], key=lambda r: r["published"], reverse=True)[:4]
    return sum(len(v) for v in recalls.values())


def update_history(events, history):
    """Remember, across runs, when each US event was first reported and first reported by an official agency.

    Adds `lead_days` to an event when news or other reports came at least a day before the first official report.
    Returns the updated history (kept in .cache so it survives after an event drops out of the window)."""
    for e in events:
        if e["id"] not in history:
            # Only events we first saw before any agency reported them can earn a lead time.
            history[e["id"]] = {"disease": e["disease"], "country": e.get("country", ""), "state": e.get("state", ""),
                                "seen_before_official": not e.get("first_official")}
        h = history[e["id"]]
        if not h.get("first_report") or (e.get("first_seen") and e["first_seen"] < h["first_report"]):
            h["first_report"], h["first_source"] = e.get("first_seen"), e.get("first_source", "")
        if e.get("first_official") and (not h.get("first_official") or e["first_official"] < h["first_official"]):
            h["first_official"], h["first_official_source"] = e["first_official"], e.get("first_official_source", "")
        h["last_seen"] = e.get("last_seen", "")
        if h.get("first_official") and h.get("seen_before_official") and e["disease"] not in SEASONAL:
            gap = datetime.fromisoformat(h["first_official"]) - datetime.fromisoformat(h["first_report"])
            if gap >= timedelta(days=1):
                e["lead_days"] = gap.days
                e["first_report"] = h["first_report"]
    return history


# Health, insurance, medical and food scams and fraud.
SCAM_WORD_RE = re.compile(r"\b(scam\w*|fraud\w*|counterfeit|fake|bogus|kickbacks?|false claims act|deceptive|impersonat\w+|phishing|"
                          r"illegal online pharmac\w+|tainted|adulterated|unapproved|price[- ]gouging|ponzi|identity theft)\b", re.I)
SCAM_TOPICS = [
    ("Food", re.compile(r"\b(food|honey|olive oil|seafood|meat|grocer\w*|restaurant|baby formula|infant formula|spices?)\b", re.I)),
    ("Drugs and supplements", re.compile(r"\b(drugs?|medications?|medicines?|pharmac\w+|prescriptions?|pills?|ozempic|wegovy|semaglutide|tirzepatide|glp-1|"
                                         r"opioids?|fentanyl|oxycodone|supplements?|vitamins?|weight[- ]loss)\b", re.I)),
    ("Insurance and Medicare", re.compile(r"\b((?:health|medical|dental|vision|disability) insur\w+|health insurers?|medicare|medicaid|affordable care act|obamacare|aca|health insurance marketplace|health plans?|tricare|"
                                          r"medigap|open enrollment)\b", re.I)),
    ("Medical care", re.compile(r"\b(health ?care|medical|hospitals?|clinics?|doctors?|physicians?|nurses?|patients?|dental|dentists?|telehealth|"
                                r"telemedicine|lab tests?|genetic tests?|hospice|home health|nursing homes?|durable medical|ambulance|"
                                r"cancer|diabetes|covid|vaccines?|hhs|cdc|fda)\b", re.I)),
]
NOT_SCAM_RE = re.compile(r"\b(sa health|south africa\w*|sahpra|australia\w*|tga|canad\w+|uk|nhs|britain|ireland|nigeria\w*|kenya\w*|fake (?:news|food delivery)|shooting|murder|homicide|arson|tax (?:fraud|evasion|credits?)|crop insurance|"
                         r"walkthrough|grand theft auto|video games?|trailer|episode|stocks?|crore|lakh)\b", re.I)


def scam_topic(text):
    """'Food', 'Drugs and supplements', 'Insurance and Medicare' or 'Medical care' when the text is about a health-related
    scam or fraud, otherwise ''."""
    if not SCAM_WORD_RE.search(text) or NOT_SCAM_RE.search(text):
        return ""
    for name, rx in SCAM_TOPICS:
        if rx.search(text):
            return name
    return ""


def _snap(e):
    f = e.get("figures") or {}
    return {"level": e.get("level", ""), "reports": e.get("reports", 0), "cases": f.get("cases"), "deaths": f.get("deaths"),
            "fig_official": bool(f.get("official")), "states": sorted(e.get("states") or [])}


def _day(iso):
    return iso[:10]


def track_changes(events, history, now, keep_days=60):
    """Build each event's timeline and its "since yesterday" changes from the history kept across runs.

    history[id] gets: snaps (one per day, the last of that day), last (previous run's snapshot) and log (dated changes:
    label changes, new states, new case counts). Adds e["timeline"] and e["since_yesterday"]."""
    today = now.date().isoformat()
    cutoff = (now - timedelta(days=keep_days)).date().isoformat()
    for e in events:
        h = history.get(e["id"])
        if h is None:
            continue
        cur, last, log = _snap(e), h.get("last"), h.setdefault("log", [])
        stamp = now.isoformat()
        if last:
            if cur["level"] != last.get("level") and cur["level"]:
                log.append({"t": stamp, "text": f"Label changed from {last.get('level') or 'none'} to {cur['level']}"})
            if e.get("scope") != "state":
                for st in cur["states"]:
                    if st not in (last.get("states") or []):
                        log.append({"t": stamp, "text": f"First report from {st}"})
            if cur["cases"] and last.get("cases") and cur["cases"] != last["cases"] and (cur["cases"] > last["cases"] or cur["fig_official"]):
                log.append({"t": stamp, "text": f"Reported cases: {cur['cases']:,} (was {last['cases']:,})"
                            + (" — official figure" if cur["fig_official"] else "")})
            if cur["deaths"] and cur["deaths"] != (last.get("deaths") or 0) and (cur["deaths"] > (last.get("deaths") or 0) or cur["fig_official"]):
                log.append({"t": stamp, "text": f"Reported deaths: {cur['deaths']:,}" + (f" (was {last['deaths']:,})" if last.get("deaths") else "")})
        h["log"] = log[-40:]
        h["last"] = cur
        snaps = h.setdefault("snaps", {})
        snaps[today] = cur
        for d in [d for d in snaps if d < cutoff]:
            del snaps[d]

        # Timeline: first report, first official report, then logged changes.
        tl = []
        if h.get("first_report"):
            tl.append({"t": h["first_report"], "text": "First report" + (f" ({h['first_source']})" if h.get("first_source") else "")})
        if h.get("first_official"):
            tl.append({"t": h["first_official"], "text": "First report from an official agency"
                       + (f" ({h['first_official_source']})" if h.get("first_official_source") else "")})
        tl += [x for x in h["log"]]
        tl.sort(key=lambda x: x["t"])
        e["timeline"] = tl[-12:]

        # Since yesterday: compare with the last snapshot of an earlier day.
        prev_days = sorted(d for d in snaps if d < today)
        prev = snaps[prev_days[-1]] if prev_days else None
        changes = []
        if e.get("new_24h"):
            changes.append(f"{e['new_24h']} new {'report' if e['new_24h'] == 1 else 'reports'} in the last 24 hours")
        if prev:
            if prev.get("level") and prev["level"] != cur["level"]:
                changes.append(f"label changed from {prev['level']} to {cur['level']}")
            new_states = [st for st in cur["states"] if st not in (prev.get("states") or [])] if e.get("scope") != "state" else []
            if new_states:
                changes.append("first reports from " + ", ".join(new_states[:4]) + (" and more" if len(new_states) > 4 else ""))
            if cur["cases"] and prev.get("cases") and cur["cases"] != prev["cases"]:
                changes.append(f"reported cases {cur['cases']:,} (was {prev['cases']:,})")
        e["since_yesterday"] = changes
    return history


# Social and safety risks (US and global): conflict, unrest, strikes, crime, outages, pollution, disasters.
SOCIAL_TOPICS = [
    ("Travel advisory", re.compile(r"\bLevel [34]:", re.I)),
    ("Disasters", re.compile(r"\b(?:orange|red) (?:alert|earthquake|tropical cyclone|flood|drought|volcan\w*|forest fire|wildfire)\b|"
                             r"\b(earthquake|hurricane|typhoon|cyclone|tsunami|flash floods?|flooding|wildfires?|landslide)\b.{0,60}\b(killed|dead|deaths|evacuat\w+|missing|destroyed)\b", re.I)),
    ("Conflict and war", re.compile(r"\b(war|wars|airstrikes?|air strikes?|drone strikes?|missiles?|shelling|armed conflict|ceasefire|offensive|militias?|"
                                    r"insurgents?|rebels?|troops|invasion|bombing|jihadists?|armed groups?|hostages?)\b", re.I)),
    ("Protests and unrest", re.compile(r"\b(protests?|protesters?|riots?|rioters?|unrest|curfew|demonstrat\w+|clashes|tear gas|coup|uprising|state of emergency)\b", re.I)),
    ("Strikes", re.compile(r"\b(strikes?|walkouts?|picket\w*|work stoppage|lockout)\b.{0,80}\b(workers|union|nurses|employees|staff|teachers|drivers|doctors|dockworkers|members)\b|"
                           r"\b(workers|union|nurses|employees|staff|teachers|drivers|doctors|dockworkers)\b.{0,80}\b(strike|walkout|picket\w*)\b", re.I)),
    ("Crime and gang violence", re.compile(r"\b(gangs?|gang violence|cartels?|mass shooting|shootings?|carjack\w+|homicides?|murders?|stabbings?|kidnapp\w+|"
                                           r"armed robbery|crime wave|gunman|gunfire)\b", re.I)),
    ("Outages and cyberattacks", re.compile(r"\b(outages?|systems? (?:are |is |went )?down|cyber ?attacks?|ransomware|blackouts?|power cuts?|service disruption|data breach)\b", re.I)),
    ("Pollution and environment", re.compile(r"\b(air quality|smog|boil water|chemical spill|toxic (?:leak|spill|smoke|fumes)|contaminat\w+|oil spill|"
                                             r"pollut\w+|hazardous (?:materials?|waste)|wildfire smoke|gas leak|sewage spill)\b", re.I)),
]
NOT_SOCIAL_RE = re.compile(r"\b(takes (?:a )?major step|chapter|settle\w*|investors?|stocks?|shares|earnings|benzinga|anniversary|(?:years|months) (?:since|after|ago)|marks? \d+ (?:years|months)|drug war|mourners?|memorial|remember\w*|documentary|video games?|grand theft auto|"
                           r"movie|film|trailer|review|classic cars?|sports?|nfl|nba|mlb|nhl|soccer|football|baseball|basketball|lucky strike|"
                           r"sentenc\w+|pleads?|pleaded|convicted|acquitted|fined|lawsuit|sues|podcast|opinion|op-ed|annual|debrief|on our radar|details on \d{4}|strike(?:s)? a deal|strikes? back|culture war|price war|trade war|war of words|bidding war|war on (?:drugs|cancer))\b", re.I)


def social_topic(text):
    """The kind of social or safety risk a headline describes, or '' if it does not describe a current one."""
    if NOT_SOCIAL_RE.search(text):
        return ""
    for name, rx in SOCIAL_TOPICS:
        if rx.search(text):
            return name
    return ""


HEALTH_IMPACT = {
    "Conflict and war": "Causes injuries and deaths, displaces people, damages hospitals and can trigger disease outbreaks.",
    "Protests and unrest": "Can cause injuries and block access to hospitals, clinics and pharmacies.",
    "Strikes": "Can delay care, appointments and procedures, or disrupt transport to care.",
    "Crime and gang violence": "Causes injuries and trauma, and affects mental health and access to care in the community.",
    "Outages and cyberattacks": "Can disrupt hospitals, pharmacies, 911, medical devices and patient records.",
    "Pollution and environment": "Raises the risk of breathing, stomach and skin illness; boil-water and air alerts protect against it.",
    "Disasters": "Causes injuries, displacement and loss of water, power and medical care.",
    "Travel advisory": "Health care and emergency help may be limited; check before travel.",
}
HEALTH_LINK_RE = re.compile(r"\b(hospitals?|clinics?|patients?|health\w*|medical|nurses?|doctors?|pharmac\w+|911|ambulances?|injur\w+|wounded|casualt\w+|"
                            r"killed|dead|deaths?|water|air quality|smog|toxic|chemical|sewage|evacuat\w+|disease|outbreak|vaccin\w+|care)\b", re.I)


def health_link(text):
    """True when a social-risk headline names a direct health effect (care, injuries, deaths, water, air, toxins)."""
    return bool(HEALTH_LINK_RE.search(text))

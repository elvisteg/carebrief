# Sanivius: US health threat intelligence

Sanivius tracks US health threats as they emerge (outbreaks by state, CDC wastewater signals, recalls, safety notices and health scams) and labels each by how well it is confirmed. Healthcare news gives the context around each threat.

A Python script pulls headlines from free RSS feeds every 30 minutes and writes `site/news.json`.
A static page (`site/index.html`) shows them in tabs: Alerts, Policy, Hospitals, Health Tech, Insurance, Drugs.
There is no server and no database, and hosting on GitHub Pages is free.

## Run it locally

```bash
pip install -r requirements.txt
python fetch_news.py          # writes site/news.json
cd site && python -m http.server 8000
# open http://localhost:8000
```

## Publish it free with GitHub Pages

1. Create a GitHub repository and push this folder to its `main` branch.
2. In the repository: Settings > Pages > Source: **GitHub Actions**.
3. `.github/workflows/update.yml` refreshes and redeploys every 30 minutes. You can also run it from the Actions tab.

## Settings (top of the script in `site/index.html`)

`SITE.name`: the site name. `SITE.newsletterUrl`: your email service's form address.

## Newsletter

1. Make a free account with an email service such as Buttondown, Beehiiv or Mailchimp.
2. Copy the form address from its "embed a signup form" page into `SITE.newsletterUrl`.
3. Check the form's field name matches the `name="email"` input in the page, and adjust it if not.
Until you do this, the Subscribe button shows a "not connected" message.

## "Why it matters" notes

This is your original value, and it also helps with ad approval. Add one line for a story in `site/picks.json`,
using the story's link as the key:

```json
{ "https://example.com/the-story-link": "One or two plain sentences on who is affected and why." }
```

## Tabs and sources

- Edit `feeds.json` to add or remove sources. Each needs a `name`, a default `category` and a `url`.
- `fetch_news.py` also sorts stories into tabs by keywords in the headline (`CATEGORY_RULES`). Edit the rules to suit.
- Several feed addresses were written from memory and not tested. Run `python fetch_news.py` once, then fix or
  remove any source it reports as failed. Failed sources are listed in the update workflow log (they no longer appear on the home page).

## Alerts tab

The Alerts tab gathers recalls, drug and device safety notices and health alerts in one place.

- **Sources:** four feeds in `feeds.json` marked `"category": "Alerts"` (FDA recalls, FDA MedWatch, CDC Health Alert Network,
  WHO Disease Outbreak News). They are kept as alerts (`"fixed": true`) and stay visible for 30 to 60 days (`max_age_days`).
  Any other story whose headline contains words like "recall" or "safety alert" is also moved to Alerts by `CATEGORY_RULES`.
- **Kinds:** each alert has a `kind` (Recall, Drug and device safety, Health alert, Outbreak notice). The tab shows a chip per kind.
- **Filters, sharing and comfort features:** the Alerts tab has a time window (any time, last 24 hours, last 7 days) that applies to both the event board and the alert list, and the event board has disease and country menus plus a Clear filters button. Each event card has a Share button (the phone's share sheet where available, otherwise it copies a link); links look like `sanivius.com/#event=<id>` and open that event, or say it has left the 21-day window. Event ids come from disease plus country, so they stay stable between runs. Link previews on social sites will show the generic site card, because the site is static and has no per-event pages. Dark mode follows the visitor's system setting, with a toggle in the header that is remembered; the "Aa" button cycles text size (normal, large, largest) and is also remembered. There is a loading placeholder and a "Skip to stories" link for keyboard users.
- **US Threat watch (home), watchlist and label help:** the home page opens with a **US Threat watch** strip: only events in the United States, three at a time (starred ones first), with a picker for all 52 jurisdictions (50 states, DC and Puerto Rico). The chosen state is remembered in the visitor's browser. If a state has no reports it says so and warns that coverage varies. "See all" opens the Alerts tab filtered to the US and that state; "See global events" opens the international view. "My watchlist" lets a reader follow diseases, states or countries (Follow button on each card or the sidebar box); matching events and alerts are starred and shown first. Followed terms and a "last visit" time are saved in the visitor's own browser (`localStorage`), so nothing is stored on a server and there is no account. Events newer than the visitor's last visit (a gap of 30 minutes or more starts a new visit) are marked "Updated". "How to read these labels" explains Confirmed, Corroborated, Unconfirmed and the trend words.
- **Top stories ranking:** `cluster_stories()` in `signals.py` folds the same story from several outlets into one (headlines that share most key words, within 3 days, from different outlets; the first to report or the one with a picture stays visible, the rest become `dup_of`). Each story gets `coverage` (how many outlets), `also` (up to 4 other outlets) and a `score` (coverage, freshness with an 18-hour half-life, category weight, official source, picture). The page's top story and "Also trending" come from the score; "Latest" stays newest-first and has a "New since your last visit" toggle. Recalls and outbreak notices are left out of the general feed (they have the Alerts tab, the Threat watch and the sidebar) but still show up in search. Stories without a picture use a compact colour-accent layout instead of an empty image box.
- **Official sources and figures:** besides FDA, CDC Newsroom, CDC Travel Notices, ECDC, UKHSA, PAHO and Africa CDC, the build reads CDC Outbreak Investigations, CDC Food Safety Alerts, CDC MMWR (outbreak reports only, via the `signal` filter), and the Washington, Wisconsin and Hawaii health department newsrooms. Feeds with no dates keep the date they were first seen. Case counts: the national US measles card shows CDC's own count read from its measles page (`parse_cdc_measles`, with the as-of date and a link; the page can change, in which case the news figure is the fallback and the run log says `not found`). For other events a figure comes from the newest official report, else the newest news report, marked \"unverified\"; it never comes from a personal blog or social post, and a national count is never put on a state card. Not found (404, or no feed exists): WHO Disease Outbreak News, CIDRAP, and the Texas, New York, Minnesota, Florida and California health departments. `scripts/probe_feeds.py` and `scripts/inspect_feed.py` (the \"Probe feeds\" workflow) test candidates from GitHub's network.
- **My feed and Save for later:** a "My feed" tab collects every story and event matching what the visitor follows, now including free keywords ("fentanyl", "Lubbock"), shown with a count of new matches since the last visit. Every story card has "Save for later", kept in a Saved list (up to 100), and "Share" (the phone's share sheet where available, otherwise the article link is copied). Both live in the visitor's browser (`localStorage` keys `sanivius.watch`, `sanivius.saved`), so there are no accounts; this is the no-backend step toward a Feedly-style personal feed. Followed states show that state's own cards; followed diseases and countries show the national and country cards.
- **Threat watch (event cards):** at the top of the Alerts tab, `build_events()` in `fetch_news.py` groups outbreak notices and early signals from the last 21 days into one card per disease and country (disease list: `DISEASES`). Each card is labeled **Confirmed** (an official agency reported it; feeds marked `"official": true` in `feeds.json`), **Corroborated** (two or more independent sources, none official) or **Unconfirmed** (one source), plus a trend (New, Rising, Ongoing, Quiet) and the list of reports behind it. The label says how well supported a report is, not how risky it is for a person, and the box says so. It is rule-based, with no AI model and no running cost; the output is `events` in `site/news.json`. Detection lives in `signals.py`: about 190 countries plus aliases (DRC, UK, Ivory Coast...), US states count as United States, a report naming several countries joins each one's card, and case and death counts are pulled from the newest official report (or the newest report, marked unverified). The board can be filtered (Confirmed, New or rising, United States, International). Tests are in `tests/` (`python -m unittest discover -s tests`) and run before every deploy, so a rules change that breaks them stops the build. **US states:** `find_states()` finds states by name, DC, Puerto Rico, postal codes after a place name ("Lubbock, TX") and AP style ("Eddy County, N.M."); a bare "Washington" is ignored because it usually means the capital. Each US event lists the states in its reports, and the Alerts board has a state filter. A national US event also gets **one card per state** (`scope: "state"`), built only from that state's own reports: its label, trend and case figures come from those reports, so a national CDC count is never shown as a state's figure (the card links to the official national notice instead). State cards appear only once a state is picked; by default readers see national and country cards. Cities and counties imply a state (`data/us_places.json`, rebuilt with `scripts/build_places.py`) only when the name points to one state. Known limits: a report that names only a city or county ("Lubbock") gets no state yet, and state coverage depends on which sources report it, so quiet states may just be under-covered. **Google News feeds** (`"publisher": true` in `feeds.json`) credit the real newspaper or station, so two outlets count as independent sources. Also: a report needs a recognised disease; one that names no country gets its own "Location unclear" card; figures are read from headline and snippet text only.
- **Early signals (blogs and local media, worldwide):** the Alerts tab has an "Early signals" box for posts that sound like a possible outbreak or safety problem (keyword filter `SIGNAL_RE` in `fetch_news.py`), from outbreak blogs such as Avian Flu Diary and BNO News, plus health sections of Spanish, Portuguese, French and German outlets and a few others. Every item is labeled **Unverified**, shows its country, and links out. Mark a feed with `"signal": true`, `"lang": "es"` and `"country": "Peru"` in `feeds.json` to add more.
- **Privacy page:** `site/privacy.html` describes what the site really does (no cookies or analytics; Google Fonts and GitHub hosting see visitor IPs). Fill in `[EMAIL SERVICE NAME]`, `[YOUR EMAIL]` and `[DATE]`, and have a lawyer review it before you collect paying customers.
- **Translation:** non-English headlines and snippets are machine-translated to English with the `deep-translator` package (it calls Google Translate's public web endpoint, no key needed). The original headline is shown under the translation, labeled as machine-translated. Results are cached in `.cache/` (kept between runs by `actions/cache`), with at most 200 new translations per run. That endpoint is unofficial and can rate-limit or change; before you rely on it commercially, swap `translate()` for a paid API (Google Cloud Translation, DeepL) and read its terms.
- **Unverified reports:** blog posts can be wrong, so keep the Unverified label and the "check official sources" wording. These feed URLs were written from memory; check the Sources panel for "unavailable" and fix or remove any that fail.
- **Personal blogs and social posts:** tag feeds that sweep many ordinary blogs and people (Mastodon hashtags, WordPress.com and Medium tags, marked `"social": true` in `feeds.json`), plus curated individual newsletters such as Force of Infection. Guardrails: a post must name a disease; first-person and family health posts are skipped; author names are never shown or stored (only a short hash to count distinct authors); a lone post never appears; social posts never raise a label above **Unconfirmed**, so posts from several individuals read "treat as a rumor until a news outlet or agency confirms"; and they only appear as part of an event. Substack and Reddit block automated readers, so they are not used. Check each platform's terms before you build a paid product on this.
- **Voices tab:** clinician and health-policy blogs (KevinMD, The Health Care Blog, Science-Based Medicine, Health Populi, The Incidental Economist). Only headlines and short snippets are shown, each linking to the author's site. These URLs are from memory, so check the Sources panel and remove any that fail, and read each blog's terms before you run ads next to its headlines. **Trending now** counts words and two-word phrases that appear in headlines from at least two different sources in the last 3 days.
- **International outbreaks:** besides WHO, the fetcher reads CDC Travel Health Notices and the ECDC threats feed (both added from memory, so check the Sources panel). Each outbreak item gets a `country` (matched from the headline against the `COUNTRIES` list in `fetch_news.py`); non-US countries show an "International" tag. Outbreak headlines from the regular news feeds are also moved into this section. Add countries or feeds as needed.
- **Medical outbreaks section:** at the top of the Alerts tab, a box lists the newest outbreak notices (the WHO outbreak feed, plus any alert whose headline names an outbreak, epidemic or a named disease such as measles or cholera; see `OUTBREAK_RE` in `site/index.html`). "See all" opens the full list, and an Outbreaks chip does the same. Outbreak items are not repeated in the list below the box.
- **Show only what the agency says.** Do not add your own severity ratings. Link to the original notice.
- **Not covered yet:** problems at a particular hospital (inspections, safety findings). There is no single free feed for this.
  Ideas for later: state health department inspection data, CMS data files, and The Joint Commission or Leapfrog announcements.
  Check each one's terms first. The signup form shows this option as "coming soon".
- **The feed addresses for the four alert sources were written from memory and not tested.** Run the fetcher once and fix any that fail.

### Sending alerts by email

The site is static, so it cannot send email by itself. Each run writes RSS files you can connect to an email service:
`site/alerts.xml` (all alerts) and one file per kind, such as `site/alerts-recall.xml`.
In Buttondown, Mailchimp, MailerLite or a similar service, create an "RSS to email" campaign that points at the file.
Subscribers then get new alerts automatically. Set `SITE_URL` (an environment variable, or the default near the top of `fetch_news.py`) to your real site address.
Put your service's signup form address in `SITE.alertsUrl` in `site/index.html`.

Bug fix note: an earlier version could stop the whole run when one feed failed. That is fixed, and failed feeds are now just marked unavailable.

## Images

Cards show the picture that comes with the feed. When a feed has none, the fetcher opens the newest articles and reads each
page's own preview image (`og:image`). It checks up to 60 pages per run, and the log prints how many stories have an image.
Insecure `http://` image links are upgraded to `https://`, because browsers block them on a secure page.
Some publishers block pictures from other sites, and those cards show a plain coloured block instead.
The pictures belong to the publishers. Show them small, always link to the story, and remove a source's pictures if asked.

## Before you earn money from it

- Check each publisher's feed terms. Government sources (CDC, FDA, HHS, CMS) are the safest. Trade publications and
  KFF Health News have their own terms, so confirm that showing headlines and snippets with links is allowed commercially.
- Show only headlines and short snippets, and always link to the original.
- Ad networks can reject sites made only of other publishers' headlines. Your notes, the newsletter and a clear About page help.
- The site runs no ads. Revenue ideas to consider instead: a paid daily threat digest for professionals, or a paid subscription.
- Keep the disclaimer: this is news, not medical or legal advice.

## Feed health and translation (checked against live runs)

- Every run logs one line per feed (items kept, items in the feed, newest date) and, for a failure, the reason (`HTTP 404`, `HTTP 403`, "an HTML page, not a feed"). The Sources panel on the site shows "unavailable" (hover for the reason) or "none recent". To test candidate URLs from GitHub's network, run **Actions > Probe feeds** and edit `scripts/probe_feeds.py`.
- Removed after live checks: WHO Disease Outbreak News, CMS, ProMED (all HTTP 404), HHS and Healthcare IT News (HTTP 403, the sites refuse automated readers, so they are not worked around), CDC HAN (valid but empty), Outbreak News Today and G1 (stale for months). WHO's own outbreak feed needs a new URL; add one here when you find it.
- The bot identifies itself honestly as SaniviusBot with a link to the About page. If a site blocks it, drop the feed rather than disguise the bot.
- **Privacy page:** `site/privacy.html` describes what the site really does (no cookies or analytics; Google Fonts and GitHub hosting see visitor IPs). Fill in `[EMAIL SERVICE NAME]`, `[YOUR EMAIL]` and `[DATE]`, and have a lawyer review it before you collect paying customers.
- **Translation:** the free Google endpoint is rate-limited from GitHub's servers, so Spanish, French and German feeds return nothing without a key. Create a free DeepL API account (500,000 characters a month), copy the key, and add it in the repo under Settings > Secrets and variables > Actions as `DEEPL_API_KEY`. The fetcher uses it automatically.

## "What to do" guidance on Confirmed threats

`data/guidance.json` holds short prevention, "if you are sick or exposed" and clinician bullets per disease, each summarised from the CDC page linked beside it. `data/state_health.json` gives the state health department link shown on state cards. The section appears on Confirmed and Corroborated threat cards, never on Unconfirmed ones. Corroborated cards say the report is not yet confirmed by an official agency.

It is shown with a "not yet reviewed by a clinician" label (`publish_unreviewed` is `true`). To mark a disease as reviewed, put `{"by": "Name, MD", "on": "YYYY-MM-DD"}` in a disease's `reviewed` field; set `publish_unreviewed` to `false` to hide anything unreviewed. The "Probe feeds" workflow checks that every link still opens.

## Threat watch signals beyond the news

- **Wastewater (`wastewater.py`).** Weekly CDC sewage-testing data from data.cdc.gov: activity levels for COVID-19, influenza A and RSV (`atcp-73re`; a state's level is the median of its sites' categories, plus how many sites are High or Very High and the trend against the week before), and detections for measles (`akvg-8vrb`, wild-type only), mpox (`xpxn-rzgz`, mpox-specific tests only, clade I flagged) and H5 bird flu (`mtpu-urpp`, noted that it can come from animals or milk) over the last 21 days. Fetched at most every 6 hours and cached in `.cache/wastewater.json`. Shown as a "Wastewater" panel in the Threat watch (national or the chosen state) and as a line on matching US threat cards.
- **Early warning lead time.** `.cache/event_history.json` remembers when each event was first reported and first reported by an official agency. A card says "the first reports came N days before the first official notice" only if we first saw the event before any agency reported it, the gap is at least a day, and it is not a seasonal virus (COVID-19, flu, RSV). This builds a track record over time.
- **Linked recalls.** Recalls from the last 45 days that name Salmonella, Listeria, E. coli or hepatitis A are listed on the matching US threat cards.

## Scam and fraud alerts

Alerts include a "Scam and fraud" type covering health, insurance and Medicare, medical care, drugs and supplements, and food. Sources: FTC consumer alerts and consumer-protection releases, Justice Department and FBI press releases, FDA press releases, and four Google News searches (Medicare and insurance fraud, health care fraud cases, counterfeit medicines, food fraud). Agency feeds cover all kinds of crime, so `scam_topic()` in `signals.py` keeps only items that pair a scam or fraud word with a health, insurance, drug or food word, and tags each with its topic. HHS-OIG consumer alerts and USDA FSIS recalls have no feed we can read yet (no RSS / blocks automated requests).

## Social and safety risks

Alerts include a "Social risk" type, framed as social and environmental determinants of health (shown under "Social and environmental"; items with a direct health link, plus all pollution and disaster alerts, also appear in "All alerts"; each item has a `impact` note from `HEALTH_IMPACT`): conflict and war, protests and unrest, strikes, crime and gang violence, outages and cyberattacks, pollution, disasters and travel advisories, US and global. Sources: State Department travel advisories (`require` Level 3/4), GDACS (`require` orange/red), and six Google News searches. `social_topic()` in `signals.py` classifies headlines and drops anniversaries, court news, opinion, podcasts and sports. Social items get a US state only when it is named. The map has a "Social risks" layer.

## County and city ("My area")

`data/us_local.json` (built by the "Build local data" workflow from Census population estimates and gazetteer, `scripts/build_local.py`) lists every county and every incorporated city with 2,500+ people, mapped to its counties. `local.py` tags reports with the counties and cities they name (`find_local`) and writes `site/local/XX.json` per state with each county's CDC ER visit levels (NSSP county rows) and the wastewater sites that serve it (NWSS `counties_served`). The page loads the state's file on demand and shows ER visits, wastewater sites and local reports for the chosen county or city.

## Natural hazards

`hazards.py` adds a "Natural hazard" alert type: National Weather Service active alerts (grouped per state and event, with counties from SAME FIPS codes), GDACS events (global), InciWeb wildfires, and six news searches. Each item has `status` (Confirmed = official warning/advisory or declared disaster, Possible = official watch, Unconfirmed = news only) and `risk` (High = NWS Severe/Extreme, GDACS orange/red, or news naming deaths/evacuations/emergencies; otherwise Low), plus a health `impact` note. The map has a "Weather and hazards" layer and "My area" lists NWS alerts for the chosen county. The old GDACS RSS feed under social risks was replaced by this.

## Install as an app

Sanivius is a progressive web app: `site/manifest.webmanifest`, icons in `site/icons/` (drawn by `scripts/make_icons.py`), and `site/sw.js`, a service worker that keeps the last pages and data for offline use (network first for pages and JSON, saved copy first for icons). An "Install app" button sits in the header on every visit (hidden once installed): it opens the browser's install prompt where supported, or step-by-step instructions for iPhone, Android, Safari and other browsers. Phone visitors also see a one-time "Install Sanivius" hint (Android install prompt, or iPhone "Share → Add to Home Screen" steps); the About page has instructions. Bump `CACHE` in `sw.js` to force all devices to refresh their saved copies.

## Provider and facility safety

`providers.py` adds a "Provider safety" alert type. Official data: CMS nursing home penalties (`g6vv-u9sr`) and immediate-jeopardy health citations (`r5ix-sfxw`, scope/severity J/K/L) from data.cms.gov for the last 6 months; fines of $50,000+ and IJ citations from the last 4 months become alerts, and every flagged nursing home is written into `site/local/XX.json` under its county. News: five Google News searches classified by `provider_news()` into topics (discipline and licenses, malpractice, facility violations, patient data breaches, unsafe or unlicensed practice) and a status (Official action, Allegation, Reported incident). US only.

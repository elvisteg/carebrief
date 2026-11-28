# CareBrief (working name): US healthcare news aggregator

A Python script pulls headlines from free RSS feeds every 30 minutes and writes `site/news.json`.
A static page (`site/index.html`) shows them in tabs: Policy, Hospitals, Health Tech, Insurance, Drugs.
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

`SITE.name`: the site name. `SITE.newsletterUrl`: your email service's form address. `SITE.contact`: the address shown in the Advertise box.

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
  remove any source it reports as failed. The sidebar also marks sources as unavailable.

## Before you earn money from it

- Check each publisher's feed terms. Government sources (CDC, FDA, HHS, CMS) are the safest. Trade publications and
  KFF Health News have their own terms, so confirm that showing headlines and snippets with links is allowed commercially.
- Show only headlines and short snippets, and always link to the original.
- Ad networks can reject sites made only of other publishers' headlines. Your notes, the newsletter and a clear About page help.
- Sponsorships and the newsletter will usually earn more than display ads. Fill in the Advertise box with a real contact.
- Keep the disclaimer: this is news, not medical or legal advice.

"""Send one "you're unsubscribed" email to people who left the daily briefing.

Runs every 30 minutes with the data update. Brevo's unsubscribe form either blocks the address from marketing
email or removes it from the briefing list; both count. Each person is emailed once: afterwards the contact gets
the attribute UNSUB_CONFIRMED (the date) in Brevo, so later runs skip them. Confirmations go out as a transactional
email (one message to one person), which Brevo sends even to addresses that are blocked from marketing.

Needs BREVO_API_KEY. Never prints email addresses in full.
"""
import html as _html
import sys
from datetime import datetime, timedelta, timezone

import briefing
from briefing import LIST_ID, SENDER, SITE, brevo

ATTR = "UNSUB_CONFIRMED"
LOOKBACK_HOURS = 48
MAX_PER_RUN = 40  # stay well inside the free plan's 300 emails a day


def masked(email):
    name, _, dom = email.partition("@")
    return (name[:1] + "***@" + dom) if dom else "***"


def is_unsubscribed(c):
    return bool(c.get("emailBlacklisted")) or LIST_ID in (c.get("listUnsubscribed") or [])


def recent_contacts(since, call=brevo):
    out, offset = [], 0
    stamp = since.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    while True:
        st, d = call("GET", f"/contacts?limit=500&offset={offset}&modifiedSince={stamp}")
        if st != 200:
            raise RuntimeError(f"Brevo contacts: HTTP {st}")
        batch = d.get("contacts", [])
        out += batch
        if len(batch) < 500:
            return out
        offset += 500


def to_confirm(contacts):
    return [c for c in contacts if c.get("email") and is_unsubscribed(c) and not (c.get("attributes") or {}).get(ATTR)]


def message(email):
    signup = SITE + "#alert-signup"
    subject = "You're unsubscribed from the Sanivius daily briefing"
    html = (
        '<div style="font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;font-size:16px;line-height:1.5;color:#0E1A2B;max-width:560px;margin:0 auto;padding:24px">'
        '<p style="font-size:20px;font-weight:700;margin:0 0 12px">You\'re unsubscribed</p>'
        f'<p style="margin:0 0 12px">We won\'t send any more daily briefings to <b>{_html.escape(email)}</b>. One that was already scheduled may still arrive today.</p>'
        '<p style="margin:0 0 12px">You can still check alerts for your state any time at '
        f'<a href="{SITE}" style="color:#1F5FCC">sanivius.com</a>.</p>'
        '<p style="margin:0 0 12px">Didn\'t mean to unsubscribe, or want different topics? '
        f'<a href="{signup}" style="color:#1F5FCC">Sign up again</a>.</p>'
        '<p style="margin:20px 0 0;font-size:13px;color:#586577">This is the only email about it; you don\'t need to do anything. '
        'Questions: <a href="mailto:hello@sanivius.com" style="color:#586577">hello@sanivius.com</a></p></div>')
    text = (f"You're unsubscribed.\n\nWe won't send any more daily briefings to {email}. One that was already scheduled may still arrive today.\n\n"
            f"You can still check alerts any time at {SITE}\nDidn't mean to unsubscribe? Sign up again: {signup}\n\n"
            "This is the only email about it. Questions: hello@sanivius.com")
    return subject, html, text


def ensure_attribute(call=brevo):
    st, _ = call("POST", f"/contacts/attributes/normal/{ATTR}", {"type": "text"})
    return st in (200, 201, 204, 400)  # 400: already exists


def run(now=None, call=brevo, dry=False):
    now = now or datetime.now(timezone.utc)
    if not briefing.api_key():
        print("Unsubscribe confirmations: BREVO_API_KEY not set, skipped")
        return 0
    ensure_attribute(call)
    people = to_confirm(recent_contacts(now - timedelta(hours=LOOKBACK_HOURS), call))[:MAX_PER_RUN]
    sent = 0
    for c in people:
        email = c["email"]
        subject, html, text = message(email)
        if dry:
            print(f"  would confirm {masked(email)}"); continue
        st, d = call("POST", "/smtp/email", {"sender": SENDER, "to": [{"email": email}], "subject": subject,
                                             "htmlContent": html, "textContent": text, "tags": ["unsubscribe-confirmation"]})
        if st >= 300:
            print(f"  confirmation to {masked(email)} failed: HTTP {st} {str(d)[:120]}")
            continue
        call("PUT", "/contacts/" + briefing.urllib.parse.quote(email), {"attributes": {ATTR: now.strftime("%Y-%m-%d %H:%M UTC")}})
        sent += 1
        print(f"  confirmed {masked(email)}")
    print(f"Unsubscribe confirmations: {sent} sent ({len(people)} to send)")
    return sent


if __name__ == "__main__":
    run(dry="--dry-run" in sys.argv)

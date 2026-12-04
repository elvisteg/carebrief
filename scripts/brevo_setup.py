"""One-time Brevo setup, run from the "Brevo setup" workflow. Never prints the API key.

- checks the account and plan
- creates the subscriber list "Sanivius daily briefing" and the contact fields STATE, AREA, TOPICS, INSTANT
- registers sanivius.com as a sending domain and prints the DNS records to add
- lists senders
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.brevo.com/v3"
import re

_RAW = os.environ.get("BREVO_API_KEY", "")
_M = re.search(r"xkeysib-[A-Za-z0-9-]{20,}", _RAW)
KEY = _M.group(0) if _M else _RAW.strip()
KEY_NOTE = ("" if not _RAW else "the secret holds only the key" if _RAW.strip() == KEY
            else "found a Brevo key inside a longer secret; it is better to save just the key" if _M
            else "the secret does not contain a Brevo API key (they start with xkeysib-)")
DOMAIN = "sanivius.com"
LIST_NAME = "Sanivius daily briefing"


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"api-key": KEY, "accept": "application/json", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw[:300].decode("utf-8", "replace")}


def main():
    if not KEY:
        print("BREVO_API_KEY is not set or not visible to this workflow.")
        sys.exit(1)
    print(f"Secret check: {KEY_NOTE}; {len(_RAW.splitlines())} line(s)")
    if "\n" in KEY or not KEY.startswith("xkeysib-"):
        print("Stopping: save only the API key (one line, starting with xkeysib-) as BREVO_API_KEY.")
        sys.exit(1)
    st, acct = call("GET", "/account")
    if st != 200:
        print(f"Key check failed: HTTP {st} {acct}")
        sys.exit(1)
    plans = [f"{p.get('type')} ({p.get('credits', '?')} {p.get('creditsType', '')})" for p in acct.get("plan", [])]
    print(f"Key works. Account: {acct.get('companyName') or '(no company name)'}; plan: {', '.join(plans)}")

    # List
    st, folders = call("GET", "/contacts/folders?limit=50")
    folder_id = (folders.get("folders") or [{}])[0].get("id")
    if not folder_id:
        st, f = call("POST", "/contacts/folders", {"name": "Sanivius"})
        folder_id = f.get("id")
    st, lists = call("GET", "/contacts/lists?limit=50")
    lst = next((l for l in lists.get("lists", []) if l.get("name") == LIST_NAME), None)
    if not lst:
        st, lst = call("POST", "/contacts/lists", {"name": LIST_NAME, "folderId": folder_id})
        print(f"Created list '{LIST_NAME}': HTTP {st} id={lst.get('id')}")
    else:
        print(f"List '{LIST_NAME}' exists: id={lst.get('id')}, {lst.get('uniqueSubscribers', 0)} subscribers")

    # Attributes
    st, attrs = call("GET", "/contacts/attributes")
    have = {a.get("name") for a in attrs.get("attributes", [])}
    for name in ("STATE", "AREA", "TOPICS", "INSTANT"):
        if name in have:
            print(f"Field {name} exists")
            continue
        st, r = call("POST", f"/contacts/attributes/normal/{name}", {"type": "text"})
        print(f"Created field {name}: HTTP {st} {r if st >= 300 else ''}")

    # Domain
    st, doms = call("GET", "/senders/domains")
    dom = next((d for d in doms.get("domains", []) if d.get("domain_name") == DOMAIN), None)
    if not dom:
        st, r = call("POST", "/senders/domains", {"name": DOMAIN})
        print(f"Registered domain {DOMAIN}: HTTP {st}")
    st, r = call("PUT", f"/senders/domains/{DOMAIN}/authenticate")  # ask Brevo to re-check the DNS records now
    print(f"Asked Brevo to check DNS: HTTP {st} {r if isinstance(r, dict) and r.get('message') else ''}")
    st, d = call("GET", f"/senders/domains/{DOMAIN}")
    print(f"Domain {DOMAIN}: authenticated={d.get('authenticated')} verified={d.get('verified')}")
    recs = d.get("dns_records") or {}
    print("DNS records to add at your domain provider:")
    for k, v in recs.items():
        if isinstance(v, dict):
            print(f"  [{k}] type={v.get('type')} host={v.get('host_name')} value={v.get('value')} ok={v.get('status')}")

    # Senders: add alerts@sanivius.com once the domain is authenticated
    st, s = call("GET", "/senders")
    if d.get("authenticated") and not any(x.get("email") == "alerts@" + DOMAIN for x in s.get("senders", [])):
        st2, r = call("POST", "/senders", {"name": "Sanivius", "email": "alerts@" + DOMAIN})
        print(f"Created sender alerts@{DOMAIN}: HTTP {st2} {r}")
        st, s = call("GET", "/senders")
    for x in s.get("senders", []):
        print(f"Sender: {x.get('name')} <{x.get('email')}> active={x.get('active')}")

    # Subscribers and sign-up activity (emails masked: only the first letter and the domain are printed)
    def mask(e):
        u, _, dom = (e or "").partition("@")
        return (u[:1] + "***@" + dom) if dom else "***"
    st, lists = call("GET", "/contacts/lists?limit=50")
    for l in lists.get("lists", []):
        print(f"List #{l.get('id')} {l.get('name')!r}: {l.get('uniqueSubscribers', l.get('totalSubscribers'))} subscriber(s)")
    st, cs = call("GET", "/contacts?limit=10&sort=desc")
    for c in cs.get("contacts", []):
        a = c.get("attributes") or {}
        print(f"  contact {mask(c.get('email'))} lists={c.get('listIds')} created={c.get('createdAt', '')[:16]} "
              f"STATE={a.get('STATE')!r} AREA={a.get('AREA')!r} TOPICS={a.get('TOPICS')!r} blacklisted={c.get('emailBlacklisted')}")
    st, t = call("GET", "/smtp/templates?limit=50")
    for x in t.get("templates", []):  # Brevo's confirmation emails should come from the Sanivius domain, not Gmail
        if x.get("tag") in ("optin", "final_confirmation", "simple_confirmation", "followup") and x.get("sender", {}).get("email") != "alerts@" + DOMAIN:
            st2, r = call("PUT", f"/smtp/templates/{x['id']}", {"sender": {"name": "Sanivius", "email": "alerts@" + DOMAIN}})
            print(f"Template #{x['id']}: sender set to alerts@{DOMAIN} (HTTP {st2}{' ' + str(r) if st2 >= 300 else ''})")
    st, t = call("GET", "/smtp/templates?limit=50")
    for x in t.get("templates", []):
        print(f"Template #{x.get('id')} {x.get('name')!r} active={x.get('isActive')} tag={x.get('tag')!r} sender={x.get('sender', {}).get('email')}")
    # transactional sends in the last 7 days
    st, ev = call("GET", "/smtp/statistics/aggregatedReport?days=7")
    print("Last 7 days email stats:", {k: ev.get(k) for k in ("requests", "delivered", "hardBounces", "softBounces", "opens", "clicks", "spamReports", "blocked")})


if __name__ == "__main__":
    main()

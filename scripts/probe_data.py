"""Look at CDC open-data datasets from GitHub's network: columns, sample rows, latest dates."""
import json
import urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read()

def search(q):
    try:
        st, body = get("https://api.us.socrata.com/api/catalog/v1?domains=data.cdc.gov&limit=25&q=" + q)
        for r in json.loads(body)["results"]:
            res = r["resource"]
            print(f"   {res['id']}  {res['name'][:90]}  updated {res.get('data_updated_at','')[:10]}")
    except Exception as e:
        print("   ERR", e)

import urllib.parse
def q(ds, soql):
    st, body = get(f"https://data.cdc.gov/resource/{ds}.json?" + urllib.parse.urlencode({"$query": soql}))
    return json.loads(body)
def show(title, ds, soql):
    print("##", title)
    try:
        for r in q(ds, soql)[:8]: print("   ", json.dumps(r)[:500])
    except Exception as e:
        print("   ERR", e)
def head(url, n=600):
    print("## GET", url)
    try:
        st, body = get(url)
        print("  ", st, len(body), "bytes")
        if url.endswith(".zip"):
            import io, zipfile
            z = zipfile.ZipFile(io.BytesIO(body)); name = z.namelist()[0]; txt = z.read(name).decode("latin-1")
            print("   file", name); print("   ", txt[:n].replace("\n", " / "))
        else:
            print("   ", body[:n].decode("latin-1").replace("\n", " / "))
    except Exception as e:
        print("   ERR", e)
import urllib.request, collections
def raw(url, accept="*/*"):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)", "Accept": accept})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read()
for u in ["https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/warning-letters/rss.xml",
          "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/medwatch/rss.xml",
          "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/g6vv-u9sr",
          "https://data.cms.gov/provider-data/api/1/datastore/query/g6vv-u9sr/0?limit=2&sort=pnlty_date&sort-order=desc",
          "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items?show-reference-ids=false",
          "https://ocrportal.hhs.gov/ocr/breach/breach_report.jsf"]:
    try:
        st, body = raw(u); print("## GET", u[:100], st, len(body)//1024, "KB")
        txt = body.decode("utf-8", "replace")
        if "metastore/schemas/dataset/items?" in u:
            j = json.loads(body); hits = [(d.get("identifier"), d.get("title")) for d in j if any(w in (d.get("title") or "").lower() for w in ("penalt", "deficien", "inspection", "citation", "health deficiencies", "enforcement"))]
            print("   datasets:", hits[:20])
        else:
            print("   ", txt[:900].replace("\n", " "))
    except Exception as e:
        print("## ERR", u[:100], e)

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

for ds in ["akvg-8vrb", "xpxn-rzgz", "mtpu-urpp"]:
    for url in [f"https://data.cdc.gov/resource/{ds}.json?$limit=2&$order=:id",
                f"https://data.cdc.gov/api/views/{ds}.json"]:
        print("## GET", url)
        try:
            st, body = get(url)
            if "/views/" in url:
                j = json.loads(body); print("   ", j.get("name"), "|", (j.get("description") or "")[:600].replace("\n", " "))
                print("    cols:", [c["fieldName"] for c in j.get("columns", [])])
            else:
                print("  ", st, body[:1400].decode("utf8", "replace"))
        except Exception as e:
            print("   ERR", e)
    for col in ["sample_collect_date", "week_end", "date_updated"]:
        try:
            st, body = get(f"https://data.cdc.gov/resource/{ds}.json?$select=max({col})")
            print("   max", col, body.decode()[:120])
        except Exception:
            pass

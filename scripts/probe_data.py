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

for q in ["wastewater", "wastewater%20state", "H5%20wastewater", "mpox%20wastewater", "measles%20wastewater", "recall"]:
    print("## search", q); search(q)

for ds in ["atcp-73re"]:
    for url in [f"https://data.cdc.gov/resource/{ds}.json?$limit=3&$order=:id",
                f"https://data.cdc.gov/resource/{ds}.json?$select=max(week_end)",
                f"https://data.cdc.gov/resource/{ds}.json?$limit=3"]:
        print("## GET", url)
        try:
            st, body = get(url); print("  ", st, body[:1500].decode("utf8", "replace"))
        except Exception as e:
            print("   ERR", e)

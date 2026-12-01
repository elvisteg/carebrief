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
for term in ["NSSP emergency department", "emergency department visits respiratory", "NHSN hospital respiratory", "hospital respiratory data jurisdiction", "respiratory illness activity level"]:
    print("## search", term); search(urllib.parse.quote(term))

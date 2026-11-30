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
for ds in ["akvg-8vrb", "xpxn-rzgz", "mtpu-urpp"]:
    print("## targets", ds)
    for r in q(ds, "SELECT pcr_target, pcr_gene_target_agg, pcr_target_detect, count(*) WHERE sample_collect_date > '2026-11-01' GROUP BY pcr_target, pcr_gene_target_agg, pcr_target_detect"):
        print("   ", r)
    print("## states with detections since Nov 1", ds)
    print("   ", q(ds, "SELECT state_territory, count(*) WHERE sample_collect_date > '2026-11-01' AND pcr_target_detect='yes' GROUP BY state_territory"))
print("## atcp targets/categories")
for r in q("atcp-73re", "SELECT pathogen_target, site_wval_category, count(*) WHERE week_end='2026-11-21' GROUP BY pathogen_target, site_wval_category"):
    print("   ", r)
print("## atcp weeks"); print("   ", q("atcp-73re", "SELECT week_end, count(*) WHERE week_end > '2026-10-20' GROUP BY week_end ORDER BY week_end"))
print("## atcp source values"); print("   ", q("atcp-73re", "SELECT source, count(*) WHERE week_end='2026-11-21' GROUP BY source"))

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
        for r in q(ds, soql)[:12]: print("   ", json.dumps(r)[:600])
    except Exception as e:
        print("   ERR", e)
show("hosp latest weeks", "vdzy-6i9v", "SELECT weekendingdate, count(*) GROUP BY weekendingdate ORDER BY weekendingdate DESC LIMIT 3")
show("hosp OH/USA latest", "vdzy-6i9v", "SELECT * WHERE jurisdiction in ('OH','USA','Ohio','United States') ORDER BY weekendingdate DESC LIMIT 3")
show("hosp jurisdictions", "vdzy-6i9v", "SELECT jurisdiction, count(*) GROUP BY jurisdiction ORDER BY jurisdiction LIMIT 70")
show("hosp levels", "vdzy-6i9v", "SELECT totalconfc19newadmper100klevel, count(*) GROUP BY totalconfc19newadmper100klevel")
show("ed latest weeks", "rdmq-nq56", "SELECT week_end, count(*) GROUP BY week_end ORDER BY week_end DESC LIMIT 3")
show("ed state rows Ohio", "rdmq-nq56", "SELECT * WHERE geography='Ohio' ORDER BY week_end DESC LIMIT 3")
show("ed county values", "rdmq-nq56", "SELECT county, count(*) GROUP BY county ORDER BY count(*) DESC LIMIT 5")
show("ed levels/trends", "rdmq-nq56", "SELECT ed_flu_level, ed_trends_influenza, count(*) GROUP BY ed_flu_level, ed_trends_influenza")
show("ari latest", "f3zz-zga5", "SELECT * ORDER BY week_end DESC LIMIT 4")
show("ari labels", "f3zz-zga5", "SELECT label, count(*) GROUP BY label")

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
def raw(url, accept="application/geo+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com; contact via site)", "Accept": accept})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read()
try:
    st, body = raw("https://api.weather.gov/alerts/active?status=actual")
    j = json.loads(body); feats = j["features"]
    print("## NWS active", st, len(body)//1024, "KB", len(feats), "alerts")
    c = collections.Counter(f["properties"]["event"] for f in feats); print("   events:", c.most_common(40))
    c2 = collections.Counter((f["properties"]["severity"], f["properties"]["certainty"], f["properties"]["urgency"]) for f in feats); print("   sev/cert/urg:", c2.most_common(12))
    p0 = feats[0]["properties"]; print("   keys:", list(p0.keys()))
    print("   sample:", json.dumps({k: p0[k] for k in ("event","headline","areaDesc","severity","certainty","urgency","messageType","effective","expires","senderName")})[:700])
    print("   geocode:", json.dumps(p0.get("geocode"))[:300])
except Exception as e:
    print("## NWS ERR", e)
for u in ["https://inciweb.wildfire.gov/incidents/rss.xml",
          "https://usdmdataservices.unl.edu/api/StateStatistics/GetDroughtSeverityStatisticsByAreaPercent?aoi=TX&startdate=11/1/2026&enddate=12/1/2026&statisticsType=1",
          "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=EQ;TC;FL;VO;DR;WF&alertlevel=Green;Orange;Red&fromdate=2026-11-20&todate=2026-12-01"]:
    try:
        st, body = raw(u, "*/*"); print("## GET", u[:90], st, len(body)//1024, "KB"); print("   ", body[:700].decode("utf-8","replace").replace("\n"," "))
    except Exception as e:
        print("## ERR", u[:90], e)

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
for u in ["https://www2.census.gov/geo/docs/maps-data/data/rel2020/place/tab20_place20_county20_natl.txt",
          "https://www2.census.gov/geo/docs/maps-data/data/rel2020/place/tab20_place20_county20_st48.txt",
          "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_counties_national.zip",
          "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_place_national.zip",
          "https://www2.census.gov/programs-surveys/popest/datasets/2020-2023/cities/totals/sub-est2023.csv"]:
    head(u)
show("ed county rows", "rdmq-nq56", "SELECT geography, county, fips, ed_flu_level, ed_trends_influenza, ed_covid_level, ed_rsv_level WHERE week_end = '2026-11-21T00:00:00.000' AND county != 'All' LIMIT 5")
show("ed county count", "rdmq-nq56", "SELECT count(*) WHERE week_end = '2026-11-21T00:00:00.000' AND county != 'All'")
try:
    st, body = get("https://data.cdc.gov/api/views/atcp-73re.json"); j = json.loads(body); print("## atcp cols", [c["fieldName"] for c in j["columns"]])
    st, body = get("https://data.cdc.gov/api/views/rdmq-nq56.json"); j = json.loads(body); print("## ed cols", [c["fieldName"] for c in j["columns"]])
except Exception as e:
    print("ERR", e)
show("atcp sample", "atcp-73re", "SELECT * WHERE week_end = '2026-11-21T00:00:00.000' LIMIT 2")

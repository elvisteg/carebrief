"""Probe recall sources from GitHub's network."""
import json, urllib.request, urllib.parse

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Sanivius/1.0 (+https://sanivius.com)", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read()

def head(url, n=900):
    print("## GET", url)
    try:
        st, body = get(url)
        print("  ", st, len(body), "bytes")
        print("   ", body[:n].decode("utf-8", "replace").replace("\n", " / "))
    except Exception as e:
        print("   ERR", e)

head("https://www.cpsc.gov/Newsroom/CPSC-RSS-Feed/Recalls-RSS")
head("https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart=2026-11-15", 2500)
head("https://www.fsis.usda.gov/fsis-content/rss/recalls.xml")
q = urllib.parse.urlencode({"$query": "SELECT * ORDER BY report_received_date DESC LIMIT 3"})
head("https://datahub.transportation.gov/resource/6axg-epim.json?" + q, 3000)
head("https://api.nhtsa.gov/recalls/recallsByVehicle?make=ford&model=f-150&modelYear=2024", 400)

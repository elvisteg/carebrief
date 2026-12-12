"""Accuracy audit: print how live stories are classified, so wrong labels and duplicates can be spotted."""
import json, re, urllib.request, collections
req = urllib.request.Request("https://sanivius.com/news.json?nocache=1", headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
d = json.loads(urllib.request.urlopen(req, timeout=60).read())
items = d["items"]
print("## items", len(items), "events", len(d.get("events", [])), "generated", d.get("generated_at"))
alerts = [i for i in items if i.get("category") == "Alerts"]
print("## alerts by kind", collections.Counter(i.get("kind") for i in alerts).most_common())
for kind in ["Outbreak notice", "Early signal", "Recall", "Public safety", "Major event", "Social risk", "Care access", "Provider safety", "Natural hazard", "Insurance and Medicare", "Fraud and scams", "Drug shortage"]:
    rows = [i for i in alerts if i.get("kind") == kind][:45]
    if not rows: continue
    print(f"\n## KIND {kind} ({len([i for i in alerts if i.get('kind') == kind])})")
    for i in rows:
        print(f"  [{i.get('risk','')[:1]}] {i['title'][:110]} | {i.get('source','')[:25]} | st={','.join(i.get('states', [])[:3])} c={','.join(i.get('countries', [])[:2])}")
print("\n## OTHER KINDS", collections.Counter(i.get("kind") for i in alerts if i.get("kind") not in ("Outbreak notice","Early signal","Recall","Public safety","Major event","Social risk","Care access","Provider safety","Natural hazard")).most_common())
for i in [i for i in alerts if i.get("kind") not in ("Outbreak notice","Early signal","Recall","Public safety","Major event","Social risk","Care access","Provider safety","Natural hazard")][:40]:
    print(f"  ({i.get('kind')}) {i['title'][:110]} | {i.get('source','')[:25]}")
print("\n## EVENTS")
for e in d.get("events", [])[:60]:
    print(f"  {e.get('disease')} | {e.get('scope')} {e.get('state') or e.get('country')} | {e.get('level')} {e.get('trend')} | n={e.get('count') or len(e.get('items', []))}")
w = lambda t: set(x for x in re.findall(r"[a-z]{4,}", t.lower()))
print("\n## LIKELY DUPLICATES among alerts (>=4 shared words, both shown)")
seen = 0
for a in range(len(alerts)):
    for b in range(a + 1, len(alerts)):
        A, B = alerts[a], alerts[b]
        if A.get("dup_of") or B.get("dup_of"): continue
        if len(w(A["title"]) & w(B["title"])) >= 4:
            print(f"  - {A['title'][:90]}\n    {B['title'][:90]}"); seen += 1
            if seen > 40: break
    if seen > 40: break
print("\n## NEWS sample of non-US-looking titles")
for i in items[:600]:
    if re.search(r"\b(NHS|UK|Britain|England|India|Australia|Nigeria|Kenya|China|Europe|EU|Africa|Philippines|Pakistan|Brazil|Ontario|Canada)\b", i["title"]):
        print(f"  {i['title'][:110]} | {i.get('source','')[:25]} | c={i.get('countries')}")

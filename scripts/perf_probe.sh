#!/usr/bin/env bash
# Lighthouse (mobile, simulated slow 4G) on Sanivius and comparable public sites. Writes perf/summary.json.
set -u
mkdir -p perf
URLS=(
  "sanivius|https://sanivius.com/"
  "phapp|https://ph.app/"
  "foodsafety_recalls|https://www.foodsafety.gov/recalls-and-outbreaks"
  "cdc_resp|https://www.cdc.gov/respiratory-viruses/data/index.html"
  "sickweather|https://www.sickweather.com/"
  "healthmap|https://www.healthmap.org/en/"
)
for u in "${URLS[@]}"; do
  name="${u%%|*}"; url="${u#*|}"
  for r in 1 2 3; do  # three runs per site; the summary keeps the median by performance score
    npx -y lighthouse@12 "$url" --quiet --chrome-flags="--headless=new --no-sandbox" --only-categories=performance,accessibility,best-practices,seo \
      --output=json --output-path="perf/$name.r$r.json" --max-wait-for-load=60000 || echo "{}" > "perf/$name.r$r.json"
  done
  python3 - "$name" <<'PY'
import json,sys,shutil
n=sys.argv[1]; runs=[]
for r in (1,2,3):
    try:
        d=json.load(open(f'perf/{n}.r{r}.json')); runs.append(((d['categories']['performance']['score'] or 0), r))
    except Exception: pass
if runs:
    runs.sort(); shutil.copy(f'perf/{n}.r{runs[len(runs)//2][1]}.json', f'perf/{n}.json')
else:
    open(f'perf/{n}.json','w').write('{}')
PY
done
python3 - <<'PY'
import json,glob,os
out={}
for f in sorted(glob.glob('perf/*.json')):
    n=os.path.basename(f)[:-5]
    if n=='summary' or '.r' in n: continue
    try: d=json.load(open(f))
    except Exception: continue
    if not d.get('audits'): out[n]={'error':'no result'}; continue
    a=d['audits']; c=d['categories']
    g=lambda k: a.get(k,{}).get('numericValue')
    items=a.get('resource-summary',{}).get('details',{}).get('items',[])
    rs={i['resourceType']:{'kb':round(i['transferSize']/1024),'n':i['requestCount']} for i in items}
    out[n]={'score':{k:round((v.get('score') or 0)*100) for k,v in c.items()},
            'fcp_s':round((g('first-contentful-paint') or 0)/1000,2),'lcp_s':round((g('largest-contentful-paint') or 0)/1000,2),
            'tbt_ms':round(g('total-blocking-time') or 0),'cls':round(g('cumulative-layout-shift') or 0,3),'si_s':round((g('speed-index') or 0)/1000,2),
            'tti_s':round((g('interactive') or 0)/1000,2),'resources':rs,
            'opportunities':[(k,a[k].get('displayValue','')) for k in a if a[k].get('details',{}).get('type')=='opportunity' and (a[k].get('score') or 1)<0.9][:10]}
json.dump(out,open('perf/summary.json','w'),indent=1)
print(json.dumps(out,indent=1))
PY

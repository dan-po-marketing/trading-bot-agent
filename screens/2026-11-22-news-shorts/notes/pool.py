# Count the broad arm's candidate pool, Jul 1 - Nov 14 2026: original 8-Ks with a pre-registered negative item,
# listed on NYSE/Nasdaq/NYSE American, close >= $1 and 20-day median dollar volume >= $1M before the filing.
# Counts only; computes no post-filing return.
import json, urllib.request, urllib.parse, time, re, statistics as st, datetime as dt
UA={'User-Agent':'lab-research-probe/1.0'}
import urllib.error
def get(u):
    for a in range(3):
        try:
            time.sleep(0.12); return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
        except urllib.error.HTTPError as ex:
            if ex.code in (400,401,403,404): raise
            err=ex; time.sleep(2*(a+1))
        except Exception as ex:
            err=ex; time.sleep(2*(a+1))
    raise err
ITEMS={'1.03','2.04','2.06','3.01','4.01','4.02'}
seen={}
for q in ['"Item 1.03"','"Item 2.04"','"Item 2.06"','"Item 3.01"','"Item 4.01"','"Item 4.02"','"substantial doubt"']:
    frm=0
    while True:
        u='https://efts.sec.gov/LATEST/search-index?'+urllib.parse.urlencode(dict(q=q,forms='8-K',dateRange='custom',startdt='2026-07-01',enddt='2026-11-14',**({'from':frm} if frm else {})))
        hs=get(u)['hits']['hits']
        if not hs: break
        for h in hs:
            s=h['_source']
            if s.get('form')!='8-K': continue
            its=set(s.get('items') or [])
            neg=its&ITEMS or ({'going_concern'} if q=='"substantial doubt"' else set())
            if not neg: continue
            m=re.search(r'\(([A-Z]{1,5}(?:-[A-Z])?)(?:,|\))', ' '.join(s['display_names']))
            key=s['adsh']
            if key not in seen: seen[key]=dict(t=m.group(1) if m else None, d=s['file_date'], neg=sorted(neg))
            else: seen[key]['neg']=sorted(set(seen[key]['neg'])|neg)
        frm+=100
        if frm>=3000: break
json.dump(seen,open('seen.json','w'))
print('original 8-Ks with a negative item:', len(seen), ' with ticker:', sum(1 for v in seen.values() if v['t']))
cache={}
def meta(t):
    if t in cache: return cache[t]
    try:
        r=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1780272000&period2=1795000000&interval=1d')['chart']['result'][0]
        q=r['indicators']['quote'][0]
        rows=[(dt.datetime.utcfromtimestamp(a).date().isoformat(),c,v) for a,c,v in zip(r['timestamp'],q['close'],q['volume']) if c is not None and v is not None]
        cache[t]=(r['meta'].get('exchangeName'), rows)
    except Exception: cache[t]=(None,None)
    return cache[t]
from collections import Counter
ex=Counter(); kept=[]; noprice=0
from concurrent.futures import ThreadPoolExecutor
tick=sorted({v['t'] for v in seen.values() if v['t']})
with ThreadPoolExecutor(8) as pool: list(pool.map(meta,tick))
for k,v in seen.items():
    if not v['t']: continue
    e,rows=meta(v['t']); ex[e]+=1
    if not rows: noprice+=1; continue
    pre=[(d,c,vol) for d,c,vol in rows if d<v['d']][-20:]
    if len(pre)<10: continue
    if e not in ('NMS','NYQ','NGM','NCM','ASE','PCX','NAS','NYS','BTS'): continue
    if pre[-1][1]<1 or st.median(c*vol for _,c,vol in pre)<1e6: continue
    kept.append(dict(v,adsh=k))
print('exchanges', ex.most_common(10)); print('no price data', noprice)
print('kept (listed, >=$1, >=$1M/day):', len(kept))
c=Counter(i for x in kept for i in x['neg']); print('items among kept', c)
m=Counter(x['d'][:7] for x in kept); print('by month', sorted(m.items()))
json.dump(kept, open('pool.json','w'))

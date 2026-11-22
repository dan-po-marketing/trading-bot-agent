# Event-window sd of 5-day abnormal returns (stock minus SPY), from PRE-window events (Jan-Jun 2026),
# used only to size the power calculation. Not the screen sample.
import json, urllib.request, urllib.parse, time, random, re, statistics as st, datetime as dt
UA={'User-Agent':'lab-research-probe/1.0'}
def get(u):
    time.sleep(0.12)
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
def fts(q, frm=0):
    u='https://efts.sec.gov/LATEST/search-index?'+urllib.parse.urlencode(dict(q=q,forms='8-K',dateRange='custom',startdt='2026-01-05',enddt='2026-06-15',**({'from':frm} if frm else {})))
    return get(u)['hits']['hits']
cache={}
def bars(t):
    if t in cache: return cache[t]
    u=f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1767225600&period2=1783000000&interval=1d'
    try:
        r=get(u)['chart']['result'][0]
        ts=r['timestamp']; o=r['indicators']['quote'][0]['open']; c=r['indicators']['quote'][0]['close']
        rows=[(dt.datetime.utcfromtimestamp(a).date().isoformat(),x,y) for a,x,y in zip(ts,o,c) if x and y]
    except Exception: rows=None
    cache[t]=rows; return rows
spy=bars('SPY'); spyd={d:(o,c) for d,o,c in spy}
def ar(t, filed, H=5):
    b=bars(t)
    if not b: return None
    idx=[i for i,(d,o,c) in enumerate(b) if d>filed]   # next session after filing date (conservative)
    if not idx or idx[0]+H>=len(b): return None
    i=idx[0]; d0,o0,_=b[i]; d1,o1,_=b[i+H]
    if d0 not in spyd or d1 not in spyd: return None
    r=-(o1/o0-1); m=-(spyd[d1][0]/spyd[d0][0]-1)
    return r-m  # short minus short-SPY
random.seed(7)
broad=[]
for q in ['"Item 3.01"','"Item 4.01"','"Item 4.02"','"Item 2.04"','"Item 1.03"','"substantial doubt"']:
    for frm in (0,100):
        try: hs=fts(q,frm)
        except Exception: continue
        for h in hs:
            s=h['_source']; m=re.search(r'\(([A-Z]{1,5})(?:,|\))', ' '.join(s['display_names']))
            if m: broad.append((m.group(1), s['file_date']))
broad=list(dict.fromkeys(broad)); random.shuffle(broad)
vals=[]
for t,d in broad[:220]:
    v=ar(t,d)
    if v is not None and abs(v)<5: vals.append(v)
def summ(name,v):
    v=sorted(v); n=len(v)
    print(name,'n',n,'sd %.3f'%st.pstdev(v),'MAD-sd %.3f'%(1.4826*st.median([abs(x-st.median(v)) for x in v])),'p5 %.3f p95 %.3f'%(v[int(.05*n)],v[int(.95*n)]))
summ('broad negative-item 8-Ks, 5d abnormal short',vals)
walt="NVDA GOOGL AAPL META MSFT TSLA AMZN MU INTC CRCL NBIS AMD COIN MSTR HOOD DELL ORCL PLTR MRVL CRWV IBM TTWO MRNA RKLB AVGO GME NOW QCOM WDC".split()
wv=[]
for t in walt:
    h=get('https://efts.sec.gov/LATEST/search-index?keysTyped='+t)['hits']['hits']
    h=[x for x in h if t in (x['_source'].get('tickers') or '').split(', ')] or h
    r=get(f"https://data.sec.gov/submissions/CIK{h[0]['_id'].zfill(10)}.json")['filings']['recent']
    for f,d in zip(r['form'],r['filingDate']):
        if f=='8-K' and '2026-01-05'<=d<='2026-06-15':
            v=ar(t,d)
            if v is not None: wv.append(v)
summ('Walt names, all 8-Ks, 5d abnormal short',wv)

import json, urllib.request, urllib.parse, time
from collections import Counter
UA={'User-Agent':'lab-research-probe/1.0'}
def get(u):
    time.sleep(0.15)
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
names="NVDA GOOGL AAPL META MSFT TSLA AMZN MU INTC CRCL NBIS AMD BMNR COIN MSTR HOOD IREN CBRS DELL ORCL PLTR SNDK LITE MRVL CRWV IBM TTWO MRNA RKLB BE AVGO AAOI GME NOW GEV QCOM WDC BABA TSM ASML ARM".split()
tot=Counter(); per={}; forms=Counter()
for t in names:
    try:
        h=get('https://efts.sec.gov/LATEST/search-index?keysTyped='+t)['hits']['hits']
        h=[x for x in h if t in (x['_source'].get('tickers') or '').split(', ')] or h
        cik=h[0]['_id'].zfill(10)
        s=get(f'https://data.sec.gov/submissions/CIK{cik}.json')
        r=s['filings']['recent']
        n=0; its=Counter()
        for f,d,acc,items in zip(r['form'],r['filingDate'],r['acceptanceDateTime'],r['items']):
            if '2026-07-01'<=d<='2026-11-21':
                forms[f]+=1
                if f in('8-K','6-K'):
                    n+=1
                    for i in (items or '').split(','):
                        if i: its[i]+=1
        per[t]=n; tot.update(its)
    except Exception as ex:
        per[t]=f'ERR {ex}'
print(per)
print('8-K/6-K total', sum(v for v in per.values() if isinstance(v,int)))
print('items', tot.most_common(25))
print('forms', forms.most_common(12))

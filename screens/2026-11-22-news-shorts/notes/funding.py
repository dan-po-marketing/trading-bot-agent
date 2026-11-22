import json, urllib.request, time, statistics as st
UA={'User-Agent':'lab-probe/1.0'}
now=int(time.time()); start=now-30*86400
for sym,mid in [('NVDA',110),('TSLA',112),('MSTR',122),('COIN',109),('PLTR',111),('AMD',138),('SPY',128)]:
    u=f'https://mainnet.zklighter.elliot.ai/api/v1/fundings?market_id={mid}&resolution=1h&start_timestamp={start}&end_timestamp={now}&count_back=800'
    try:
        d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
        f=d.get('fundings') or []
        rates=[float(x['rate'])*(1 if x.get('direction','long')=='long' else -1) for x in f]
        if f: print(sym, len(f), 'keys', list(f[0].keys()), 'mean hourly %.5f%%'%(st.mean(rates)), 'APR %.1f%%'%(st.mean(rates)*24*365), 'sample', f[0])
        else: print(sym, str(d)[:300])
    except Exception as ex: print(sym,'ERR',ex)
    time.sleep(0.3)

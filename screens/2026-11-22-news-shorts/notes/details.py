import json, sys, time, urllib.request
obs=json.load(open(sys.argv[1]))['order_books']
stocks="SPY QQQ IWM SOXL EWY NVDA GOOGL AAPL META MSFT TSLA AMZN BABA MU INTC CRCL STRC NBIS AMD BMNR COIN MSTR HOOD IREN CBRS DELL ORCL PLTR SNDK LITE MRVL TSM CRWV IBM TTWO MRNA RKLB BE AVGO AAOI ASML GME NOW GEV ARM QCOM WDC SPCX".split()
ids={o['symbol']:o['market_id'] for o in obs if o['market_type']=='perp' and o['status']=='active'}
out=[]
for s in stocks:
    if s not in ids: print('missing',s); continue
    u=f"https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails?market_id={ids[s]}"
    req=urllib.request.Request(u, headers={'User-Agent':'lab-probe/1.0'})
    d=json.load(urllib.request.urlopen(req, timeout=30))['order_book_details'][0]
    mc=d.get('market_config',{})
    out.append(dict(sym=s, id=ids[s], imf=d['min_initial_margin_fraction'], mmf=d['maintenance_margin_fraction'], vol=round(d['daily_quote_token_volume']/1e6,2), oi=round(float(d['open_interest_usd'])/1e6,2), hours=mc.get('trading_hours'), created=d['created_at'], cfg={k:v for k,v in mc.items() if k not in('insurance_fund_account_index',)}))
    time.sleep(0.3)
json.dump(out, open('stock_details.json','w'), indent=1)
for r in out: print(r['sym'], r['id'], 'maxlev', round(10000/r['imf'],1), 'mm%', r['mmf']/100, 'vol$M', r['vol'], 'oi$M', r['oi'], 'hours', repr(r['hours']), time.strftime('%Y-%m-%d', time.gmtime(int(r['created'])/1000)))
print(json.dumps(out[0]['cfg']))

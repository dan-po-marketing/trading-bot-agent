"""Scan GDELT 2.0 GKG 15-minute files (keyless static files on Google Cloud, also reachable from GitHub runners
per the same host) for headlines naming a universe company. Idempotent: done files are recorded in SQLite.
Usage: news_scan.py DB START END [WORKERS]   (START/END as YYYYMMDDHHMM, UTC)"""
import sys, re, io, zipfile, sqlite3, html, time, datetime as dt, ssl, urllib.request, concurrent.futures as cf
import certifi
sys.path.insert(0, __import__("os").path.dirname(__file__))
from universe import build
U = build()
A2T = {}
for t, v in U.items():
    for a in v["aliases"]:
        A2T.setdefault(a, set()).add(t)
RX = re.compile(r"(?<![\w-])(" + "|".join(re.escape(a) for a in sorted(A2T, key=len, reverse=True)) + r")(?![\w-])")
CTX = ssl.create_default_context(cafile=certifi.where())
def fetch(ts):
    url = f"https://data.gdeltproject.org/gdeltv2/{ts}.gkg.csv.zip"
    for a in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lab-research-probe/1.0"}), timeout=120, context=CTX).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404: return ts, "missing", 0, []
            if a == 3: return ts, f"http{e.code}", 0, []
        except Exception as e:
            if a == 3: return ts, "err", 0, []
        time.sleep(2 * 2 ** a)
    z = zipfile.ZipFile(io.BytesIO(b))
    raw = z.read(z.namelist()[0]).decode("utf-8", "replace")
    out, n = [], 0
    for line in raw.split("\n"):
        f = line.split("\t")
        if len(f) < 27: continue
        n += 1
        m = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", f[26])
        if not m: continue
        title = html.unescape(m.group(1)).strip()
        hits = set(RX.findall(title))
        if not hits: continue
        pm = re.search(r"<PAGE_PRECISEPUBTIMESTAMP>(\d{14})</PAGE_PRECISEPUBTIMESTAMP>", f[26])
        try: tone = float(f[15].split(",")[0])
        except ValueError: tone = None
        for t in {t for h in hits for t in A2T[h]}:
            out.append((ts, pm.group(1) if pm else None, f[3], f[4], title, tone, t))
    return ts, "ok", n, out
def main():
    db, start, end = sys.argv[1], sys.argv[2], sys.argv[3]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 16
    con = sqlite3.connect(db)
    con.execute("create table if not exists done(ts text primary key, status text, nrows int)")
    con.execute("create table if not exists art(ts text, pub text, domain text, url text, title text, tone real, ticker text, unique(ticker, url))")
    done = {r[0] for r in con.execute("select ts from done where status in ('ok','missing')")}
    t0 = dt.datetime.strptime(start, "%Y%m%d%H%M"); t1 = dt.datetime.strptime(end, "%Y%m%d%H%M")
    todo = []
    while t0 <= t1:
        ts = t0.strftime("%Y%m%d%H%M%S")
        if ts not in done: todo.append(ts)
        t0 += dt.timedelta(minutes=15)
    print(f"{len(todo)} files to scan, {len(U)} names", flush=True)
    st = time.time(); k = 0
    with cf.ThreadPoolExecutor(workers) as ex:
        for ts, status, n, rows in ex.map(fetch, todo):
            con.executemany("insert or ignore into art values (?,?,?,?,?,?,?)", rows)
            con.execute("insert or replace into done values (?,?,?)", (ts, status, n))
            k += 1
            if k % 200 == 0 or k == len(todo):
                con.commit()
                print(f"{k}/{len(todo)} {time.time()-st:.0f}s last {ts} {status}", flush=True)
    con.commit()
    print("statuses:", con.execute("select status, count(*) from done group by status").fetchall(), flush=True)
if __name__ == "__main__":
    main()

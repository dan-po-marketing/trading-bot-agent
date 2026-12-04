"""Capital-free check on all 7,267 eligible wallets (>= 60 days history, >= 40 H1 fills): does dollar profit persist
from H1 to H2? Uses only out/pnl.json (no requests)."""
import json
import statistics as st
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
T1 = 1791072000


def rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0] * len(xs)
    for k, i in enumerate(o):
        r[i] = k
    return r


def main():
    P = json.load(open(OUT / "pnl.json"))
    el, cf = [], 0
    for w, s in P["pnl"].items():
        if "error" in s or s["tc"][0] is None or s["first_ts"] > T1 or s["tc"][60] - s["tc"][0] < 40:
            continue
        e = s["econ"]
        if None in (e[0], e[60], e[120]):
            continue
        cf += any(c is not None for c in s["cashflow"])
        el.append((e[60] - e[0], e[120] - e[60]))
    n = len(el)
    a, b = rank([x[0] for x in el]), rank([x[1] for x in el])
    ma, mb = st.mean(a), st.mean(b)
    rho = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (
        sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
    pos = [x for x in el if x[0] > 0]
    neg = [x for x in el if x[0] <= 0]
    top = sorted(el)[int(.9 * n):]
    out = {"n": n, "with_cashflow_data": cf, "h1_pos_share": len(pos) / n,
           "h2_pos_given_h1_pos": sum(x[1] > 0 for x in pos) / len(pos),
           "h2_pos_given_h1_nonpos": sum(x[1] > 0 for x in neg) / len(neg), "spearman": rho,
           "top_decile_h1_median": st.median(x[0] for x in top), "top_decile_h2_median": st.median(x[1] for x in top),
           "top_decile_h2_pos": sum(x[1] > 0 for x in top) / len(top),
           "median_h1": st.median(x[0] for x in el), "median_h2": st.median(x[1] for x in el)}
    json.dump(out, open(OUT / "dollar_persistence.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

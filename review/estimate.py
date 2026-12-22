"""Reviewer's own matched DiD, matched-set rule, placebo inference (independent of project code)."""
import json, numpy as np, pandas as pd, statsmodels.api as sm
R = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/"
o1 = pd.read_csv(R + "review/rv_o1.csv"); o2 = pd.read_csv(R + "review/rv_o2.csv")
# compare with project panels
p1 = pd.read_csv(R + "data/derived/o1_monthly.csv.gz")
mg = o1.merge(p1, left_on=["district", "month"], right_on=["district", "period"], how="inner")
print("O1 panel cells differing (dedup):", (mg.dedup != mg.rat_dedup).sum(), "of", len(mg),
      " max abs diff", (mg.dedup - mg.rat_dedup).abs().max(), " raw diffs", (mg.raw != mg.rat_raw).sum())
p2 = pd.read_csv(R + "data/derived/o2_quarterly_a6.csv.gz")
mg2 = o2.merge(p2, left_on=["district", "q"], right_on=["district", "period"], how="outer").fillna(0)
mg2 = mg2[mg2.q.astype(str) >= "2015-03"]
print("O2 cells differing:", ((mg2.n_x != mg2.n_y) | (mg2.y_x != mg2.y_y)).sum(), "of", len(mg2))

M = lambda a, b: [str(p) for p in pd.period_range(a, b, freq="M")]
def yo(df, d, ms, c): return df[(df.district == d) & df.month.isin(ms)][c].sum()
cur, prev = M("2025-06", "2026-05"), M("2024-06", "2025-05")
for c in ["dedup", "raw"]:
    a, b = yo(o1, "MN09", cur, c), yo(o1, "MN09", prev, c)
    print(c, a, b, round(a / b - 1, 4))

PRE, POST = M("2022-06", "2024-10"), M("2025-06", "2026-05")
ADJ = {"MN09", "MN07", "MN10", "MN12"}
W1 = o1.pivot(index="month", columns="district", values="dedup")

def pool1(W, pre, extra=()):
    m = W.loc[pre].mean()
    return sorted(d for d in W.columns if d not in ADJ and d not in extra and m[d] >= 10)

def match(W, tgt, donors, pre, share=False, k=10):
    x = W.loc[pre, [tgt] + donors]
    lx = np.log(x.clip(lower=0.01)) if share else np.log(x + 1)
    lx = lx - lx.mean()
    r = np.sqrt(((lx[donors].sub(lx[tgt], axis=0)) ** 2).mean())
    return list(r.sort_values(kind="stable").index[:k]), r

def did(long, tgt, ctrl, pre, post, per, binom=False):
    d = long[long.district.isin([tgt] + ctrl) & long[per].isin(pre + post)].copy()
    X = pd.concat([pd.get_dummies(d.district, drop_first=True, dtype=float),
                   pd.get_dummies(d[per], drop_first=True, dtype=float)], axis=1)
    X["T"] = ((d.district == tgt) & d[per].isin(post)).astype(float)
    X = sm.add_constant(X)
    if binom:
        endog = np.column_stack([d.y, d.n - d.y]); fam = sm.families.Binomial()
    else:
        endog = d.y.values; fam = sm.families.Poisson()
    return sm.GLM(endog, X, family=fam).fit().params["T"]

P1 = pool1(W1, PRE)
mset, rm = match(W1, "MN09", P1, PRE)
proj = json.load(open(R + "outputs/matched_set.json"))
print("pool same:", P1 == proj["O1_pool"], len(P1), " matched:", mset, " same set:", set(mset) == set(proj["O1_matched"]))
print("next closest:", list(rm.sort_values().index[10:13]), rm.sort_values().values[8:13].round(4))
L1 = o1.rename(columns={"dedup": "y"})
b = did(L1, "MN09", mset, PRE, POST, "month")
print("O1 beta", b, np.exp(b) - 1)
pl = {}
for p in P1:
    m_, _ = match(W1, p, [d for d in P1 if d != p], PRE)
    pl[p] = did(L1, p, m_, PRE, POST, "month")
pb = np.array(list(pl.values()))
q05, q95 = np.quantile(pb, [.05, .95])
print("O1 placebo N", len(pb), "p", (1 + (pb <= b).sum()) / (len(pb) + 1), "range", np.exp(b - q95) - 1, np.exp(b - q05) - 1)
pj = json.load(open(R + "outputs/results.json"))
diffs = max(abs(pl[k] - pj["O1"]["placebo_betas"][k]) for k in pl)
print("max |placebo beta diff| vs project", diffs)
# matched set YoY
mm = o1[o1.district.isin(mset)]
print("matched yoy", mm[mm.month.isin(cur)].dedup.sum() / mm[mm.month.isin(prev)].dedup.sum() - 1)

# ---------------- O2
Q = lambda a, b: [str(p) for p in pd.period_range(a, b, freq="M")[::3]]
PREQ, POSTQ = Q("2022-06", "2024-06"), Q("2025-06", "2026-03")
o2 = o2.rename(columns={"q": "per"})
Wn = o2.pivot(index="per", columns="district", values="n").fillna(0)
Ws = (o2.pivot(index="per", columns="district", values="y") / Wn.where(Wn > 0))
mn = Wn.loc[PREQ].min()
P2 = sorted(d for d in Wn.columns if d not in ADJ and mn[d] >= 30)
print("O2 pool same:", P2 == proj["O2_pool"], len(P2))
m2, _ = match(Ws, "MN09", P2, PREQ, share=True)
print("O2 matched", m2, set(m2) == set(proj["O2_matched"]))
x = o2[(o2.district == "MN09") & o2.per.isin(PREQ)]
print("MN09 pre share", x.y.sum() / x.n.sum())
b2 = did(o2, "MN09", m2, PREQ, POSTQ, "per", binom=True)
pl2 = {}
for p in P2:
    mm_, _ = match(Ws, p, [d for d in P2 if d != p], PREQ, share=True)
    pl2[p] = did(o2, p, mm_, PREQ, POSTQ, "per", binom=True)
pb2 = np.array(list(pl2.values())); q05, q95 = np.quantile(pb2, [.05, .95])
print("O2 beta", b2, np.exp(b2) - 1, "p", (1 + (pb2 <= b2).sum()) / (len(pb2) + 1), "range", np.exp(b2 - q95) - 1, np.exp(b2 - q05) - 1)
# volume
Lv = o2.assign(y=o2.n)
bv = did(Lv, "MN09", match(Wn, "MN09", P2, PREQ)[0], PREQ, POSTQ, "per")
print("volume beta", bv, np.exp(bv) - 1)
# negative control input counts
nc = pd.read_csv(R + "data/raw/sr311_negcontrols.csv")
nc["m"] = nc.month.str[:7]
x = nc[(nc.community_board == "09 MANHATTAN") & (nc.complaint_type == "Noise - Residential")].set_index("m").n
print("MN09 noise: Jun22-May23", x[M("2022-06", "2023-05")].sum(), "Jun23-May24", x[M("2023-06", "2024-05")].sum(),
      "Jun24-May25", x[M("2024-06", "2025-05")].sum(), "Jun25-May26", x[M("2025-06", "2026-05")].sum())
cw = nc[nc.complaint_type == "Noise - Residential"].groupby("m").n.sum()
print("city noise same windows", [cw[M(a, b)].sum() for a, b in [("2022-06", "2023-05"), ("2023-06", "2024-05"), ("2024-06", "2025-05"), ("2025-06", "2026-05")]])
print(x[M("2024-01","2026-06")].to_string())

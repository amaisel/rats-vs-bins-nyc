"""Reviewer's own matched DiD, matched-set rule, placebo inference (independent of project code)."""
import json, numpy as np, pandas as pd, statsmodels.api as sm
R = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/"
o1 = pd.read_csv(R + "review/rv_o1.csv"); o2 = pd.read_csv(R + "review/rv_o2.csv")

M = lambda a, b: [str(p) for p in pd.period_range(a, b, freq='M')]
ADJ = {'MN09', 'MN07', 'MN10', 'MN12'}
W1 = o1.pivot(index='month', columns='district', values='dedup')
L1 = o1.rename(columns={'dedup': 'y'})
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


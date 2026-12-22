"""Shared helpers for the West Harlem bins analysis (see docs/analysis-plan.md, tag plan-v3)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize

TREATED = "MN09"
ADJACENT = ("MN07", "MN10", "MN12")
N_MATCH = 10

# ---------------------------------------------------------------- addresses

_SUFFIX = {
    "STREET": "ST", "AVENUE": "AVE", "PLACE": "PL", "BOULEVARD": "BLVD",
    "WEST": "W", "EAST": "E", "NORTH": "N", "SOUTH": "S",
}


def normalize_address(addr: object) -> str:
    """Plan section 4, O1: upper case, no punctuation, collapsed spaces, short suffixes,
    no leading zeros on house numbers. Returns '' for missing input."""
    if addr is None or (isinstance(addr, float) and np.isnan(addr)):
        return ""
    s = re.sub(r"[^\w\s-]", " ", str(addr).upper())
    s = re.sub(r"\s+", " ", s).strip()
    words = [_SUFFIX.get(w, w) for w in s.split(" ")] if s else []
    if words and re.fullmatch(r"\d+(-\d+)?", words[0]):
        words[0] = "-".join(p.lstrip("0") or "0" for p in words[0].split("-"))
    return " ".join(words)


def location_key(addr: object, lat: object, lon: object) -> str:
    a = normalize_address(addr)
    if a:
        return "A:" + a
    try:
        la, lo = float(lat), float(lon)
    except (TypeError, ValueError):
        return ""
    if np.isnan(la) or np.isnan(lo):
        return ""
    return f"P:{la:.4f},{lo:.4f}"


# ---------------------------------------------------------------- periods

def quarter_start(months: pd.Series | pd.PeriodIndex, anchor_month: int) -> pd.Series:
    """Map monthly Periods to the first month of the 3-month block that starts at
    anchor_month (6 = pilot-aligned Jun-Aug, Sep-Nov, Dec-Feb, Mar-May; 1 = calendar)."""
    m = pd.PeriodIndex(months, freq="M")
    off = (m.month - anchor_month) % 3
    return pd.Series(m - off.astype(int), index=getattr(months, "index", None))


def month_range(start: str, end: str) -> pd.PeriodIndex:
    return pd.period_range(start, end, freq="M")


def drop_covid(months: pd.PeriodIndex) -> pd.PeriodIndex:
    return months[(months < pd.Period("2020-03", "M")) | (months > pd.Period("2021-12", "M"))]


def fake_windows(start: str, quarterly: bool = False) -> tuple[pd.PeriodIndex, pd.PeriodIndex]:
    """Plan section 6: pre = S-36..S-8, gap = S-7..S-1, post = S..S+11 (months).
    COVID months (Mar 2020-Dec 2021) are removed from pre. For quarterly outcomes the
    caller maps months to quarters anchored at S's month; straddling quarters are dropped
    by `quarters_fully_inside`."""
    s = pd.Period(start, "M")
    pre = drop_covid(pd.period_range(s - 36, s - 8, freq="M"))
    post = pd.period_range(s, s + 11, freq="M")
    return pre, post


def quarters_fully_inside(months: pd.PeriodIndex, anchor_month: int) -> pd.PeriodIndex:
    q = quarter_start(months, anchor_month)
    counts = q.value_counts()
    return pd.PeriodIndex(sorted(counts[counts == 3].index), freq="M")


# ---------------------------------------------------------------- matching

def demeaned_log(wide: pd.DataFrame, periods: pd.PeriodIndex, kind: str) -> pd.DataFrame:
    """wide: index=period, columns=district. kind 'count' -> log(y+1); 'share' -> log(max(y,0.01))."""
    x = wide.loc[wide.index.isin(periods)]
    lx = np.log(x + 1) if kind == "count" else np.log(x.clip(lower=0.01))
    return lx - lx.mean()


def choose_matched(wide: pd.DataFrame, target: str, donors: list[str], pre: pd.PeriodIndex,
                   kind: str, k: int = N_MATCH) -> list[str]:
    d = demeaned_log(wide[[target, *donors]], pre, kind)
    rmse = np.sqrt(((d[donors].sub(d[target], axis=0)) ** 2).mean())
    return list(rmse.sort_values(kind="mergesort").index[:k])


# ---------------------------------------------------------------- estimators

def did_beta(long: pd.DataFrame, target: str, controls: list[str], pre: pd.PeriodIndex,
             post: pd.PeriodIndex, family: str = "poisson", period_col: str = "period") -> float:
    """Poisson (y) or binomial (y successes of n) regression with unit and period fixed
    effects and one indicator for `target` in post periods. Returns beta (log scale)."""
    df = long[long["district"].isin([target, *controls]) &
              long[period_col].isin(pre.union(post))].copy()
    df["treat"] = ((df["district"] == target) & df[period_col].isin(post)).astype(float)
    X = pd.get_dummies(df[["district", period_col]].astype(str), drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    X["treat"] = df["treat"].values
    if family == "poisson":
        model = sm.GLM(df["y"].values, X.values, family=sm.families.Poisson())
    else:
        endog = np.column_stack([df["y"].values, (df["n"] - df["y"]).values])
        model = sm.GLM(endog, X.values, family=sm.families.Binomial())
    res = model.fit()
    return float(res.params[-1])


def did_beta_se(long: pd.DataFrame, target: str, controls: list[str], pre: pd.PeriodIndex,
                post: pd.PeriodIndex, family: str = "poisson",
                period_col: str = "period") -> tuple[float, float]:
    """Same model, also returning the model-based SE (within-district noise only)."""
    df = long[long["district"].isin([target, *controls]) &
              long[period_col].isin(pre.union(post))].copy()
    df["treat"] = ((df["district"] == target) & df[period_col].isin(post)).astype(float)
    X = pd.get_dummies(df[["district", period_col]].astype(str), drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    X["treat"] = df["treat"].values
    if family == "poisson":
        res = sm.GLM(df["y"].values, X.values, family=sm.families.Poisson()).fit(scale="X2")
    else:
        endog = np.column_stack([df["y"].values, (df["n"] - df["y"]).values])
        res = sm.GLM(endog, X.values, family=sm.families.Binomial()).fit(scale="X2")
    return float(res.params[-1]), float(res.bse[-1])


def synth_gap(wide: pd.DataFrame, target: str, donors: list[str], pre: pd.PeriodIndex,
              post: pd.PeriodIndex, kind: str) -> float:
    """Synthetic control on demeaned log series (means taken over pre). Returns mean post gap."""
    lx = np.log(wide + 1) if kind == "count" else np.log(wide.clip(lower=0.01))
    lx = lx[[target, *donors]]
    lx = lx - lx.loc[lx.index.isin(pre)].mean()
    a = lx.loc[lx.index.isin(pre), donors].values
    b = lx.loc[lx.index.isin(pre), target].values
    k = len(donors)
    obj = lambda w: float(((a @ w - b) ** 2).sum())
    res = minimize(obj, np.full(k, 1 / k), method="SLSQP", bounds=[(0, 1)] * k,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}])
    w = res.x
    p = lx.loc[lx.index.isin(post)]
    return float((p[target].values - p[donors].values @ w).mean())


# ---------------------------------------------------------------- placebo inference

@dataclass
class Inference:
    beta: float
    placebo: dict[str, float]
    p_one_sided: float = field(init=False)
    lo: float = field(init=False)
    hi: float = field(init=False)

    def __post_init__(self) -> None:
        pb = np.array(list(self.placebo.values()))
        self.p_one_sided = (1 + int((pb <= self.beta).sum())) / (len(pb) + 1)
        q05, q95 = np.quantile(pb, [0.05, 0.95])
        self.lo, self.hi = self.beta - q95, self.beta - q05

    @property
    def effect(self) -> float:
        return float(np.exp(self.beta) - 1)

    @property
    def range_pct(self) -> tuple[float, float]:
        return float(np.exp(self.lo) - 1), float(np.exp(self.hi) - 1)


def run_with_placebos(long: pd.DataFrame, wide: pd.DataFrame, pool: list[str], pre: pd.PeriodIndex,
                      post: pd.PeriodIndex, kind: str, family: str, target: str = TREATED,
                      period_col: str = "period") -> tuple[Inference, dict[str, list[str]]]:
    """Primary matched DiD for `target` plus a placebo run for every unit in `pool`
    (each with a fresh matched set from pool minus itself; `target` is never a donor)."""
    assert target not in pool
    matched = {target: choose_matched(wide, target, pool, pre, kind)}
    beta = did_beta(long, target, matched[target], pre, post, family, period_col)
    placebo = {}
    for p in pool:
        others = [d for d in pool if d != p]
        matched[p] = choose_matched(wide, p, others, pre, kind)
        placebo[p] = did_beta(long, p, matched[p], pre, post, family, period_col)
    return Inference(beta, placebo), matched


def mde(placebo_betas: np.ndarray) -> dict[str, float]:
    """Plan section 7: effect (log scale) needed for 50% / 80% power at one-sided 0.05."""
    q05, med, q80 = np.quantile(placebo_betas, [0.05, 0.5, 0.8])
    out = {"log_50": q05 - med, "log_80": q05 - q80, "sd": float(np.std(placebo_betas, ddof=1))}
    out["pct_50"] = float(np.exp(out["log_50"]) - 1)
    out["pct_80"] = float(np.exp(out["log_80"]) - 1)
    return out


# ---------------------------------------------------------------- decision rule

def classify(effect_beta: float, p: float, fake_betas_clean: list[float],
             negctl: list[tuple[float, float]], pretrend_outside: int,
             volume_guard_fired: bool = False) -> str:
    """Plan section 8. negctl: list of (beta_nc, placebo p) for the true negative controls."""
    pct = np.exp(effect_beta) - 1
    if pct >= -0.05:
        return "no sign of a reduction"
    conditions = [
        p <= 0.05,
        all(effect_beta < fb for fb in fake_betas_clean),
        all(pn > 0.20 and abs(bn) < 0.5 * abs(effect_beta) for bn, pn in negctl),
        pretrend_outside <= 1,
        not volume_guard_fired,
    ]
    return "evidence of a reduction" if all(conditions) else \
        "consistent with a reduction but not distinguishable from what would have happened anyway"

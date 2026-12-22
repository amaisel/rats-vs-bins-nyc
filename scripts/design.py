"""Windows, donor screens and the generic matched-DiD-with-placebos run (plan sections 2, 5, 6)."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ratlib as R  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
DER = ROOT / "data/derived"
COVID = (pd.Period("2020-03", "M"), pd.Period("2021-12", "M"))
REAL_START = "2025-06"
RMZ2017_FALLBACK = ["MN01", "MN02", "MN03", "BK03", "BK04"] + [f"BX{i:02d}" for i in range(1, 8)]


def _touches_covid(qstart: pd.Period) -> bool:
    return any(COVID[0] <= qstart + i <= COVID[1] for i in range(3))


def windows(start: str, quarterly: bool) -> tuple[pd.PeriodIndex, pd.PeriodIndex]:
    """Real or fake design: monthly pre S-36..S-8 (COVID months removed), post S..S+11;
    quarterly (anchored at S's month) 9 pre quarters starting S-36, 4 post quarters."""
    s = pd.Period(start, "M")
    if not quarterly:
        return R.fake_windows(start)
    pre = pd.PeriodIndex([s - 36 + 3 * k for k in range(9)], freq="M")
    pre = pd.PeriodIndex([q for q in pre if not _touches_covid(q)], freq="M")
    post = pd.PeriodIndex([s + 3 * k for k in range(4)], freq="M")
    return pre, post


# ---------------------------------------------------------------- panels

def load_o1(col: str = "rat_dedup") -> pd.DataFrame:
    df = pd.read_csv(DER / "o1_monthly.csv.gz")
    df["period"] = pd.PeriodIndex(df["period"], freq="M")
    return df.assign(y=df[col])[["district", "period", "y"]]


def load_negctl(col: str) -> pd.DataFrame:
    df = pd.read_csv(DER / "negcontrols_monthly.csv.gz")
    df["period"] = pd.PeriodIndex(df["period"], freq="M")
    return df.assign(y=df[col].fillna(0))[["district", "period", "y"]]


def load_o2(anchor: int, volume: bool = False) -> pd.DataFrame:
    df = pd.read_csv(DER / f"o2_quarterly_a{anchor}.csv.gz")
    df["period"] = pd.PeriodIndex(df["period"], freq="M")
    if volume:
        return df.assign(y=df["n"])[["district", "period", "y"]]
    return df[["district", "period", "y", "n"]]


def wide_of(long: pd.DataFrame, share: bool) -> pd.DataFrame:
    if share:
        w = long.assign(s=long["y"] / long["n"].where(long["n"] > 0))
        return w.pivot(index="period", columns="district", values="s")
    return long.pivot(index="period", columns="district", values="y")


# ---------------------------------------------------------------- donor screens

def pool_o1(o1: pd.DataFrame, pre: pd.PeriodIndex, exclude: tuple[str, ...] = ()) -> list[str]:
    m = o1[o1["period"].isin(pre)].groupby("district")["y"].mean()
    drop = {R.TREATED, *R.ADJACENT, *exclude}
    return sorted(d for d, v in m.items() if v >= 10 and d not in drop)


def pool_o2(o2: pd.DataFrame, pre: pd.PeriodIndex, exclude: tuple[str, ...] = ()) -> list[str]:
    m = o2[o2["period"].isin(pre)].groupby("district")["n"].min()
    drop = {R.TREATED, *R.ADJACENT, *exclude}
    return sorted(d for d, v in m.items() if v >= 30 and d not in drop)


# ---------------------------------------------------------------- generic run

def run(long: pd.DataFrame, pool: list[str], pre: pd.PeriodIndex, post: pd.PeriodIndex,
        family: str, share: bool, target: str = R.TREATED) -> dict:
    wide = wide_of(long, share)
    kind = "share" if share else "count"
    inf, matched = R.run_with_placebos(long, wide, pool, pre, post, kind, family, target=target)
    _, se = R.did_beta_se(long, target, matched[target], pre, post, family)
    return {"beta": inf.beta, "effect": inf.effect, "range90": inf.range_pct,
            "p_one_sided": inf.p_one_sided, "n_placebos": len(inf.placebo),
            "model_se_within_district_only": se, "matched": matched[target],
            "placebo_betas": inf.placebo, "_matched_all": matched}


def run_all_donors(long: pd.DataFrame, pool: list[str], pre, post, family: str,
                   target: str = R.TREATED) -> dict:
    beta = R.did_beta(long, target, pool, pre, post, family)
    placebo = {p: R.did_beta(long, p, [d for d in pool if d != p], pre, post, family) for p in pool}
    inf = R.Inference(beta, placebo)
    return {"beta": beta, "effect": inf.effect, "range90": inf.range_pct, "p_one_sided": inf.p_one_sided}


def run_synth(long: pd.DataFrame, pool: list[str], pre, post, share: bool,
              target: str = R.TREATED) -> dict:
    wide = wide_of(long, share)
    kind = "share" if share else "count"
    gap = R.synth_gap(wide, target, pool, pre, post, kind)
    placebo = {p: R.synth_gap(wide, p, [d for d in pool if d != p], pre, post, kind) for p in pool}
    inf = R.Inference(gap, placebo)
    return {"beta": gap, "effect": inf.effect, "range90": inf.range_pct, "p_one_sided": inf.p_one_sided}


def noise_scaled_p(long: pd.DataFrame, res: dict, pre, post, share: bool) -> float:
    """Secondary p: each unit's beta divided by the RMS of its demeaned log gap to its
    matched set over the pre-period."""
    wide = wide_of(long, share)
    kind = "share" if share else "count"
    lx = np.log(wide + 1) if kind == "count" else np.log(wide.clip(lower=0.01))
    pre_mask = lx.index.isin(pre)

    def scale(u: str) -> float:
        m = res["_matched_all"][u]
        g = lx.loc[pre_mask, u] - lx.loc[pre_mask, m].mean(axis=1)
        return float(np.sqrt(((g - g.mean()) ** 2).mean()))

    t = res["beta"] / scale(R.TREATED)
    pl = np.array([b / scale(u) for u, b in res["placebo_betas"].items()])
    return float((1 + (pl <= t).sum()) / (len(pl) + 1))


def event_study(long: pd.DataFrame, target: str, controls: list[str], months_from: str,
                months_to: str, ref: str, family: str, anchor: int = 6,
                quarterly_input: bool = False) -> dict[str, float]:
    """One coefficient per pilot-aligned quarter (relative to `ref`) for `target`."""
    span = pd.period_range(months_from, months_to, freq="M")
    df = long[long["district"].isin([target, *controls]) & long["period"].isin(span)].copy()
    q = df["period"] if quarterly_input else R.quarter_start(df["period"].reset_index(drop=True), anchor).values
    df["q"] = q
    X = pd.get_dummies(df[["district", "period"]].astype(str), drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    qs = [p for p in sorted(pd.unique(df["q"])) if str(p) != ref]
    for p in qs:
        X[f"ev_{p}"] = ((df["district"] == target) & (df["q"] == p)).astype(float).values
    if family == "poisson":
        res = sm.GLM(df["y"].values, X.values, family=sm.families.Poisson()).fit()
    else:
        endog = np.column_stack([df["y"].values, (df["n"] - df["y"]).values])
        res = sm.GLM(endog, X.values, family=sm.families.Binomial()).fit()
    params = pd.Series(res.params, index=X.columns)
    return {str(p): float(params[f"ev_{p}"]) for p in qs}

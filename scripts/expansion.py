"""Estimator for the multi-district bin expansion (docs/expansion-plan.md).

Each newly served district is compared with donor districts that do not have the bins. Its effect is

    beta = log(T_post / T_pre) - log(C_post / C_pre)

where T is the district's count and C the summed count of its matched donors. This is exactly the
Poisson difference-in-differences estimate with district and month fixed effects used in the West
Harlem study (tests/test_expansion.py checks that). The overall effect is a weighted mean of betas.

`load` refuses to return any month after a district's first bins unless `unblind=True`.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ratlib as R  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
PANEL = ROOT / "data/derived/expansion_o1_monthly.csv.gz"
ADJ = ROOT / "data/derived/district_neighbours.json"
BLIND_FROM = pd.Period("2026-10", "M")  # Brooklyn 2's first residential bin: October 29, 2026
EXCLUDED = [(pd.Period("2020-03", "M"), pd.Period("2021-12", "M")),  # pandemic
            (pd.Period("2025-09", "M"), pd.Period("2026-07", "M"))]  # 311 app not carrying rat reports (scripts/app_gap.py)
WAVES = {1: ["BK02"], 2: ["BX02", "BX05", "QN02"], 3: ["MN02", "BK08", "SI01"]}
TREATED = [d for w in WAVES.values() for d in w]
SEEN = "MN09"
N_MATCH = 10
MIN_MEAN = 10  # reports a month in the pre-period, as in the West Harlem plan


def load(col: str, unblind: bool = False, path: pathlib.Path | None = None) -> pd.DataFrame:
    df = pd.read_csv(path or PANEL)
    df["period"] = pd.PeriodIndex(df["period"], freq="M")
    if not unblind and (df["period"] >= BLIND_FROM).any():
        raise RuntimeError(f"panel holds months from {BLIND_FROM} on; the plan keeps them unseen until the analysis date")
    return df.pivot(index="period", columns="district", values=col).astype(float)


def neighbours() -> dict[str, list[str]]:
    return json.loads(ADJ.read_text())


def windows(start: str, n_post: int = 12) -> tuple[pd.PeriodIndex, pd.PeriodIndex]:
    """Same shape as the West Harlem study: 29 pre months ending 8 months before `start`,
    a 7-month gap, then the first `n_post` usable months. EXCLUDED months are left out of both; the
    pre-period gets shorter, the post-period runs later."""
    s = pd.Period(start, "M")
    pre = pd.period_range(s - 36, s - 8, freq="M")
    post = pd.period_range(s, s + n_post + 59, freq="M")
    for a, b in EXCLUDED:
        pre, post = pre[(pre < a) | (pre > b)], post[(post < a) | (post > b)]
    return pre, post[:n_post]


class Window:
    """Numpy view of one start date, so thousands of placebo sets run quickly."""

    def __init__(self, wide: pd.DataFrame, start: str, n_post: int) -> None:
        pre, post = windows(start, n_post)
        missing = pre.union(post).difference(wide.index)
        if len(missing):
            raise ValueError(f"panel lacks {len(missing)} months needed for a start of {start}")
        a = wide.loc[pre].values
        lx = np.log(a + 1)
        self.col = {d: i for i, d in enumerate(wide.columns)}
        self.lx, self.mean = lx - lx.mean(axis=0), a.mean(axis=0)
        self.pre, self.post = a.sum(axis=0), wide.loc[post].values.sum(axis=0)

    def beta(self, target: str, pool: list[str], k: int | None = N_MATCH) -> tuple[float, list[str], float]:
        """Returns beta, the donors used, and the target's mean monthly pre-period count."""
        t = self.col[target]
        j = np.array([self.col[d] for d in pool if self.mean[self.col[d]] >= MIN_MEAN], dtype=int)
        if not len(j):
            raise ValueError(f"no donors for {target}")
        if k is not None and len(j) > k:
            rmse = np.sqrt(((self.lx[:, j] - self.lx[:, [t]]) ** 2).mean(axis=0))
            j = j[np.argsort(rmse, kind="mergesort")[:k]]
        beta = np.log(self.post[t] / self.pre[t]) - np.log(self.post[j].sum() / self.pre[j].sum())
        names = list(self.col)
        return float(beta), [names[i] for i in j], float(self.mean[t])


def overall(wide: pd.DataFrame, starts: dict[str, str], pool: list[str], adj: dict[str, list[str]],
            n_post: int = 12, k: int | None = N_MATCH, weight: str = "equal",
            cache: dict[str, Window] | None = None, strict: bool = False) -> tuple[float, dict[str, float]]:
    """Weighted mean effect over the districts in `starts` ({district: first post month}).
    Served districts are never donors, and a district's own neighbours are never its donors.
    `strict` also drops the neighbours of every other served district."""
    cache = {} if cache is None else cache
    betas, w = {}, []
    for d, s in starts.items():
        if s not in cache:
            cache[s] = Window(wide, s, n_post)
        near = {n for x in (starts if strict else [d]) for n in adj[x]}
        drop = set(starts) | near
        b, _, m = cache[s].beta(d, [p for p in pool if p not in drop], k)
        betas[d] = b
        w.append({"equal": 1.0, "sqrt": np.sqrt(m)}[weight])
    return float(np.average(list(betas.values()), weights=w)), betas


def placebo_draws(wide, start_list: list[str], pool: list[str], adj, n_draws: int, seed: int, detail: bool = False,
                  **kw) -> np.ndarray:
    """Null distribution: random sets of districts without bins, given the real start pattern.
    `detail` returns each district's estimate (draws x districts) instead of the overall ones."""
    rng = np.random.default_rng(seed)
    out, cache = np.empty((n_draws, len(start_list)) if detail else n_draws), {}
    for i in range(n_draws):
        fake = list(rng.choice(pool, len(start_list), replace=False))
        b, each = overall(wide, dict(zip(fake, start_list)), pool, adj, cache=cache, **kw)
        out[i] = list(each.values()) if detail else b
    return out


def infer(beta: float, null: np.ndarray) -> dict:
    inf = R.Inference(beta, {str(i): v for i, v in enumerate(null)})
    return {"beta": beta, "effect": inf.effect, "range90": inf.range_pct, "p_one_sided": inf.p_one_sided}

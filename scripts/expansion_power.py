"""How small an effect could the expansion study detect? Uses fake start dates only.

Clean: fake waves starting January 2018, July 2018 and January 2019 (data through December 2019).
Recent: September 2023, March 2024 and September 2024 (data through August 2025, the last month
before the 311 app stopped carrying rat reports), a noisier period.
West Harlem and the seven expansion districts are left out of both the fake sets and the donors.
`later rollout` also removes 13 random districts from the pool, standing in for the districts that
will start getting bins in 2028 (51 districts over 2028-2031). `full rule` gives the chance of passing
conditions 1 to 3 of the plan's section 6. `fake dates` is the seven real districts at the clean dates.
Writes outputs/expansion_power.json.
"""
from __future__ import annotations

import itertools
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import expansion as E  # noqa: E402
import ratlib as R  # noqa: E402

DATES = {"clean": ("2018-01", "2018-07", "2019-01"), "recent": ("2023-09", "2024-03", "2024-09")}
SETS = {"1 district": (1, 0, 0), "4 districts": (1, 3, 0), "7 districts": (1, 3, 3)}
DRAWS, RULE_DRAWS, SEED, N_LATER = 1000, 5000, 20261222, 13


def summary(v: np.ndarray, pool: list[str]) -> dict:
    q = R.mde(v)
    return {"drop_needed_50": round(q["pct_50"], 3), "drop_needed_80": round(q["pct_80"], 3),
            "sd_log": round(q["sd"], 3), "median_log": round(float(np.median(v)), 3), "pool": len(pool)}


def full_rule(each: np.ndarray) -> dict[str, float]:
    """each: null estimates, draws x districts. Adds a true drop to every district."""
    null, n = each.mean(axis=1), each.shape[1]
    ref = np.sort(null - np.median(null))
    out = {}
    for drop in (0, .10, .15, .20, .23, .25, .30):
        x = each - np.median(null) + np.log(1 - drop)
        b = x.mean(axis=1)
        p = (1 + np.searchsorted(ref, b, side="right")) / (len(ref) + 1)
        loo = ((x.sum(axis=1, keepdims=True) - x) / (n - 1)).max(axis=1)
        out[f"{drop:.0%}"] = round(float(((p <= .05) & (b < np.log(.95)) & (loo < 0)).mean()), 3)
    return out


def main() -> None:
    adj, out = E.neighbours(), {}
    for era, col in itertools.product(DATES, ("addresses", "reports")):
        dates, wide = DATES[era], E.load(col)
        wide = wide.loc[wide.index <= E.windows(dates[-1])[1].max()]
        pre0 = E.windows(dates[0])[0]
        pool = [d for d in wide.columns if d not in [*E.TREATED, E.SEEN] and wide.loc[pre0, d].mean() >= E.MIN_MEAN]
        for label, ns in SETS.items():
            starts = [d for d, n in zip(dates, ns) for _ in range(n)]
            for k, weight, n_post in itertools.product((10, None), ("equal", "sqrt"), (6, 12)):
                name = f"{era} | {col} | {label} | {'matched 10' if k else 'all donors'} | {weight} | {n_post} months"
                out[name] = summary(E.placebo_draws(wide, starts, pool, adj, DRAWS, SEED, n_post=n_post, k=k, weight=weight), pool)
        for tag, kw in (("strict neighbours", {"strict": True}), ("later rollout", {})):
            starts = [d for d, n in zip(dates, SETS["7 districts"]) for _ in range(n)]
            use = pool
            if tag == "later rollout":
                gone = set(np.random.default_rng(SEED).choice(pool, N_LATER, replace=False))
                use = [d for d in pool if d not in gone]
            out[f"{era} | {col} | 7 districts | matched 10 | equal | 12 months | {tag}"] = summary(
                E.placebo_draws(wide, starts, use, adj, DRAWS, SEED, **kw), use)
        if col == "addresses":
            out[f"{era} | full rule, chance of passing by true drop"] = full_rule(E.placebo_draws(wide, starts, pool, adj, RULE_DRAWS, SEED, detail=True))
        if era == "clean":
            real = dict(zip(E.TREATED, starts))
            b, _ = E.overall(wide, real, pool, adj)
            null = E.placebo_draws(wide, starts, pool, adj, DRAWS, SEED)
            out[f"fake dates | {col} | the seven real districts"] = {k: v for k, v in E.infer(b, null).items() if k != "beta"}
    (E.ROOT / "outputs/expansion_power.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        if "matched 10 | equal | 12 months" in k or "rule" in k or "fake" in k:
            print(k, v)


if __name__ == "__main__":
    main()

"""Checks quoted in the write-ups that the main scripts don't make (deviations 7, 16 and 17).

Reads the committed panels and drops every month after May 2026 on loading.
Outputs: outputs/power_check_recent_descriptive.json, outputs/followup_checks.json, and with
--homes (needs a download) outputs/small_building_share.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import design as D  # noqa: E402
import ratlib as R  # noqa: E402

OUT = D.ROOT / "outputs"
LAST = pd.Period("2026-05", "M")
MN = R.TREATED


def cut(long: pd.DataFrame) -> pd.DataFrame:
    return long[long["period"] <= LAST]


def months(a: str, b: str) -> pd.PeriodIndex:
    return pd.period_range(a, b, freq="M")


def pct(beta: float) -> float:
    return float(np.exp(beta) - 1)


def recent_power(o1: pd.DataFrame, o2: pd.DataFrame, vol: pd.DataFrame) -> dict:
    """The planned power check at the June 2023 and June 2024 fake dates, comparison districts only."""
    out: dict = {"label": "Added after seeing the planned power check (not in plan-v3). Descriptive. Donors only, "
                          "MN09 excluded, recent fake dates; uses no MN09 data after Oct 2024 and no donor data "
                          "after May 2025."}
    for name, long, quarterly, family in (("O1", o1, False, "poisson"), ("O2_share", o2, True, "binomial"),
                                          ("O2_volume", vol, True, "poisson")):
        share = family == "binomial"
        betas = []
        for s in ("2023-06", "2024-06"):
            pre, post = D.windows(s, quarterly)
            lng = long[long["period"] <= post.max()]
            pool = D.pool_o2(o2, pre) if quarterly else D.pool_o1(lng, pre)
            wide = D.wide_of(lng, share)
            for p in pool:
                m = R.choose_matched(wide, p, [d for d in pool if d != p], pre, "share" if share else "count")
                betas.append(R.did_beta(lng, p, m, pre, post, family))
        out[name] = {**R.mde(np.array(betas)), "n": len(betas), "median": float(np.median(betas))}
    return out


def run_up(o1: pd.DataFrame) -> dict:
    """West Harlem in the seven months before the bins, and the narrowing after, with the published districts."""
    pre, post = D.windows(D.REAL_START, False)
    up = months("2024-11", "2025-05")
    pool, wide = D.pool_o1(o1, pre), D.wide_of(o1, False)
    sets = {u: R.choose_matched(wide, u, [d for d in pool if d != u], pre, "count") for u in [MN, *pool]}
    gap = {u: R.did_beta(o1, u, m, pre, up) for u, m in sets.items()}
    after = {u: R.did_beta(o1, u, m, up, post) for u, m in sets.items()}
    spread = R.Inference(after[MN], {p: after[p] for p in pool})
    y = wide.sum(axis=1)
    now = months("2024-12", "2025-05")
    prior = now - 12
    base = {}
    for name, end in (("to_oct_2024", "2024-10"), ("to_mar_2025", "2025-03"), ("to_may_2025", "2025-05")):
        b = months("2022-06", end)
        again = R.choose_matched(wide, MN, D.pool_o1(o1, b), b, "count")
        base[name] = {"published_districts": pct(R.did_beta(o1, MN, sets[MN], b, post)),
                      "districts_chosen_again": pct(R.did_beta(o1, MN, again, b, post))}
    return {"run_up_above_prediction": pct(gap[MN]), "placebo_districts": len(pool),
            "placebos_at_least_as_high": sum(gap[p] >= gap[MN] for p in pool),
            "narrowing_after": pct(after[MN]), "narrowing_after_range90": spread.range_pct,
            "narrowing_after_p_one_sided": spread.p_one_sided,
            "placebos_narrowing_at_least_as_much": sum(after[p] <= after[MN] for p in pool),
            "effect_by_baseline": base,
            "dec_2024_to_may_2025_vs_year_before": {
                "west_harlem": [int(wide.loc[now, MN].sum()), int(wide.loc[prior, MN].sum())],
                "west_harlem_by_month": {str(m): [int(wide.loc[m, MN]), int(wide.loc[m - 12, MN])] for m in now},
                "city": [int(y[now].sum()), int(y[prior].sum())]}}


def odd_quarter(o2: pd.DataFrame) -> dict:
    """The inspection estimate without September to November 2022."""
    pre, post = D.windows(D.REAL_START, True)
    q = pd.Period("2022-09", "M")
    row = o2[(o2["district"] == MN) & (o2["period"] == q)].iloc[0]
    kept = pre[pre != q]
    main = R.choose_matched(D.wide_of(o2, True), MN, D.pool_o2(o2, pre), pre, "share")
    again = D.run(o2, D.pool_o2(o2, kept), kept, post, "binomial", True)
    return {"quarter": "2022-09 to 2022-11", "west_harlem_share": float(row["y"] / row["n"]),
            "west_harlem_properties": int(row["n"]),
            "odds_all_quarters": pct(R.did_beta(o2, MN, main, pre, post, "binomial")),
            "odds_without_it_published_districts": pct(R.did_beta(o2, MN, main, kept, post, "binomial")),
            "odds_without_it_districts_chosen_again": again["effect"], "p_chosen_again": again["p_one_sided"]}


def homes() -> dict:
    """Share of homes in 1 to 9 unit buildings, West Harlem against its matched districts (plan section 2)."""
    import fetch as F
    q = {"$select": "cd,sum(unitsres) as units,sum(case(unitsres<10,unitsres,true,0)) as small",
         "$group": "cd", "$limit": "200"}
    df = pd.DataFrame(F.get(f"{F.BASE}/resource/{F.PLUTO}.json", q).json()).dropna(subset="cd")
    df = df.set_index("cd").astype(float)
    code = {"MN": "1", "BX": "2", "BK": "3", "QN": "4", "SI": "5"}
    share = lambda ds: float(df.loc[ds, "small"].sum() / df.loc[ds, "units"].sum())
    m = json.loads((OUT / "matched_set.json").read_text())["O1_matched"]
    each = {d: share([code[d[:2]] + d[2:]]) for d in [MN, *m]}
    return {"pluto_rows_updated_at": F.rows_updated_at(F.PLUTO), "west_harlem": each[MN],
            "matched_combined": share([code[d[:2]] + d[2:] for d in m]), "by_district": each}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--homes", action="store_true", help="only the building-size check, from live PLUTO")
    if ap.parse_args().homes:
        files = {"small_building_share.json": homes()}
    else:
        o1, o2, vol = cut(D.load_o1()), cut(D.load_o2(6)), cut(D.load_o2(6, volume=True))
        files = {"power_check_recent_descriptive.json": recent_power(o1, o2, vol),
                 "followup_checks.json": {"run_up": run_up(o1), "inspections_without_odd_quarter": odd_quarter(o2)}}
    for name, d in files.items():
        (OUT / name).write_text(json.dumps(d, indent=2))
        print(json.dumps(d, indent=2))


if __name__ == "__main__":
    main()

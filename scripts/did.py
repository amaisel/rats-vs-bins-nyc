"""Main estimates (plan sections 6 and 8). Run only after outputs/power_check.json and
outputs/matched_set.json are committed (`python3 scripts/did.py --matched-only` writes the latter
using pre-period data only)."""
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
PUBLIC_DATA_END = pd.Period(R.PUBLIC_THROUGH, "M")


def strip(res: dict) -> dict:
    return {k: v for k, v in res.items() if not k.startswith("_")}


def matched_only() -> None:
    pre_m, _ = D.windows(D.REAL_START, False)
    pre_q, _ = D.windows(D.REAL_START, True)
    o1 = D.load_o1()
    o2 = D.load_o2(6)
    p1 = D.pool_o1(o1[o1["period"].isin(pre_m)], pre_m)
    p2 = D.pool_o2(o2[o2["period"].isin(pre_q)], pre_q)
    w1 = D.wide_of(o1[o1["period"].isin(pre_m)], False)
    w2 = D.wide_of(o2[o2["period"].isin(pre_q)], True)
    out = {"O1_pool": p1, "O1_matched": R.choose_matched(w1, R.TREATED, p1, pre_m, "count"),
           "O2_pool": p2, "O2_matched": R.choose_matched(w2, R.TREATED, p2, pre_q, "share"),
           "note": "Chosen from pre-period data only (June 2022 to October 2024; inspections June 2022 to August 2024)."}
    (OUT / "matched_set.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


def placebo_band_events(long, pool, matched_all, family, quarterly_input, anchor=6) -> tuple[dict, dict]:
    kw = dict(months_from="2022-06", months_to="2026-05", ref="2024-06", family=family,
              anchor=anchor, quarterly_input=quarterly_input)
    mn = D.event_study(long, R.TREATED, matched_all[R.TREATED], **kw)
    pl = {p: D.event_study(long, p, matched_all[p], **kw) for p in pool}
    band = {q: (float(np.quantile([pl[p][q] for p in pool], .05)),
                float(np.quantile([pl[p][q] for p in pool], .95))) for q in mn}
    return mn, band


def pretrend_outside(mn: dict, band: dict) -> int:
    named = ["2023-06", "2023-09", "2023-12", "2024-03"]
    return sum(not (band[q][0] <= mn[q] <= band[q][1]) for q in named)


def main() -> None:
    res: dict = {}
    o1 = D.load_o1()
    last = o1["period"].max()
    pre_m, post_m = D.windows(D.REAL_START, False)
    pre_q, post_q = D.windows(D.REAL_START, True)
    res["data_last_month"] = str(last)

    # ------------------------------------------------ O1 primary
    pool1 = D.pool_o1(o1, pre_m)
    r = D.run(o1, pool1, pre_m, post_m, "poisson", False)
    r["p_noise_scaled"] = D.noise_scaled_p(o1, r, pre_m, post_m, False)
    mn_ev, band = placebo_band_events(o1, pool1, r["_matched_all"], "poisson", False)
    r["event_study"] = {"mn09": mn_ev, "placebo_band90": band}
    r["pretrend_outside"] = pretrend_outside(mn_ev, band)
    res["O1"] = r
    # clean fake dates for MN09
    fakes = {}
    for s in ["2018-01", "2019-01", "2022-06", "2023-06", "2024-06"]:
        pre, post = D.windows(s, False)
        lng = o1[o1["period"] <= post.max()]
        pool = D.pool_o1(lng, pre)
        m = R.choose_matched(D.wide_of(lng, False), R.TREATED, pool, pre, "count")
        fakes[s] = R.did_beta(lng, R.TREATED, m, pre, post, "poisson")
    res["O1_fake_dates_beta"] = fakes
    s5f = {}
    for s in ["2018-01", "2019-01"]:
        pre, post = D.windows(s, False)
        lng = o1[o1["period"] <= post.max()]
        pool = D.pool_o1(lng, pre, tuple(D.RMZ2017_FALLBACK))
        m = R.choose_matched(D.wide_of(lng, False), R.TREATED, pool, pre, "count")
        s5f[s] = R.did_beta(lng, R.TREATED, m, pre, post, "poisson")
    res["O1_S5_fake_dates_beta_no_2017_RMZ_donors"] = s5f
    # negative controls
    agree = json.loads((OUT / "data_checks.json").read_text())["field_polygon_agreement"]
    ok = {d for d, v in agree.items() if v >= 0.95}
    negs = {}
    for col in ["noise_res", "heat"]:
        nc = D.load_negctl(col)
        pool = [d for d in pool1 if d in ok]
        if R.TREATED in ok:
            x = D.run(nc, pool, pre_m, post_m, "poisson", False)
            negs[col] = strip(x)
    mouse = D.load_o1("mouse_dedup")
    negs["mouse_near_negative"] = strip(D.run(mouse, pool1, pre_m, post_m, "poisson", False))
    res["negative_controls"] = negs
    # secondary
    res["O1_all_donors"] = D.run_all_donors(o1, pool1, pre_m, post_m, "poisson")
    res["O1_synth"] = D.run_synth(o1, pool1, pre_m, post_m, False)
    if last > PUBLIC_DATA_END:
        ext_end = last - 2  # Allow two complete months of reporting lag.
        ext_m = pd.period_range(D.REAL_START, ext_end, freq="M")
        pool_ext = [d for d in pool1 if not (d == "BK02" and ext_end >= pd.Period("2026-09", "M"))]
        res["extended_post_end"] = str(ext_end)
        res["O1_extended_post"] = strip(D.run(o1, pool_ext, pre_m, ext_m, "poisson", False))
    res["O1_vs_MN11_only"] = R.did_beta(o1, R.TREATED, ["MN11"], pre_m, post_m, "poisson")
    # sensitivities
    s1 = pd.period_range("2022-06", "2025-03", freq="M")
    res["O1_S1_pre_to_Mar2025"] = strip(D.run(o1, D.pool_o1(o1, s1), s1, post_m, "poisson", False))
    s2 = pd.period_range("2016-01", "2019-12", freq="M").union(pre_m)
    res["O1_S2_long_pre"] = strip(D.run(o1, D.pool_o1(o1, s2), s2, post_m, "poisson", False))
    raw = D.load_o1("rat_raw")
    res["O1_S4_raw_counts"] = strip(D.run(raw, D.pool_o1(o1, pre_m), pre_m, post_m, "poisson", False))
    rmz = tuple(D.RMZ2017_FALLBACK)
    res["O1_S5_no_2017_RMZ_donors"] = strip(D.run(o1, D.pool_o1(o1, pre_m, rmz), pre_m, post_m, "poisson", False))
    res["O1_secondary_all_rodent"] = strip(D.run(D.load_o1("rodent_all_dedup"), pool1, pre_m, post_m, "poisson", False))
    res["O1_secondary_cond_attract"] = strip(D.run(D.load_o1("cond_attract_dedup"), pool1, pre_m, post_m, "poisson", False))
    s3p = D.DER / "o1_monthly_s3.csv.gz"
    if s3p.exists():
        s3 = pd.read_csv(s3p)
        s3["period"] = pd.PeriodIndex(s3["period"], freq="M")
        s3 = s3.assign(y=s3["rat_dedup"])[["district", "period", "y"]]
        res["O1_S3_no_hamilton_heights"] = strip(D.run(s3, pool1, pre_m, post_m, "poisson", False))
    # spillover
    res["O1_spillover"] = {a: strip(D.run(o1, pool1, pre_m, post_m, "poisson", False, target=a))
                           for a in R.ADJACENT}
    # DSNY naive replication
    def yoy(col):
        x = D.load_o1(col)
        a = x[(x.district == R.TREATED) & x.period.isin(pd.period_range("2025-06", "2026-05", freq="M"))].y.sum()
        b = x[(x.district == R.TREATED) & x.period.isin(pd.period_range("2024-06", "2025-05", freq="M"))].y.sum()
        m = r["matched"]
        ca = x[x.district.isin(m) & x.period.isin(pd.period_range("2025-06", "2026-05", freq="M"))].y.sum()
        cb = x[x.district.isin(m) & x.period.isin(pd.period_range("2024-06", "2025-05", freq="M"))].y.sum()
        return {"mn09_this_year": int(a), "mn09_prior_year": int(b), "mn09_yoy": a / b - 1,
                "matched_yoy": ca / cb - 1}
    res["naive_yoy"] = {"dedup": yoy("rat_dedup"), "raw": yoy("rat_raw")}
    # regression to the mean context
    yr = o1.assign(year=o1.period.dt.year).groupby(["district", "year"]).y.sum().unstack()
    res["rtm_context"] = {"mn09_2016_2019_mean": float(yr.loc[R.TREATED, [2016, 2017, 2018, 2019]].mean()),
                          "mn09_2024": float(yr.loc[R.TREATED, 2024]),
                          "mn09_rank_2024_of_59": int(yr[2024].rank(ascending=False)[R.TREATED])}

    # ------------------------------------------------ O2 primary + volume guard
    o2 = D.load_o2(6)
    vol = D.load_o2(6, volume=True)
    pool2 = D.pool_o2(o2, pre_q)
    r2 = D.run(o2, pool2, pre_q, post_q, "binomial", True)
    r2["p_noise_scaled"] = D.noise_scaled_p(o2, r2, pre_q, post_q, True)
    mn_ev2, band2 = placebo_band_events(o2, pool2, r2["_matched_all"], "binomial", True)
    r2["event_study"] = {"mn09": mn_ev2, "placebo_band90": band2}
    r2["pretrend_outside"] = pretrend_outside(mn_ev2, band2)
    pre_share = (o2[(o2.district == R.TREATED) & o2.period.isin(pre_q)].y.sum()
                 / o2[(o2.district == R.TREATED) & o2.period.isin(pre_q)].n.sum())
    odds = pre_share / (1 - pre_share) * np.exp(r2["beta"])
    r2["mn09_pre_share"] = float(pre_share)
    r2["implied_post_share"] = float(odds / (1 + odds))
    res["O2"] = r2
    rv = D.run(vol, pool2, pre_q, post_q, "poisson", False)
    pv = np.array(list(rv["placebo_betas"].values()))
    rv["guard_fired"] = bool(rv["beta"] < np.quantile(pv, .05) or rv["beta"] > np.quantile(pv, .95))
    res["O2_volume"] = rv
    o2c = D.load_o2(1)
    fakes2 = {}
    for s in ["2018-01", "2019-01"]:
        pre, post = D.windows(s, True)
        lng = o2c[o2c["period"] <= post.max()]
        pool = D.pool_o2(lng, pre)
        m = R.choose_matched(D.wide_of(lng, True), R.TREATED, pool, pre, "share")
        fakes2[s] = R.did_beta(lng, R.TREATED, m, pre, post, "binomial")
    for s in ["2022-06", "2023-06", "2024-06"]:
        pre, post = D.windows(s, True)
        lng = o2[o2["period"] <= post.max()]
        pool = D.pool_o2(lng, pre)
        m = R.choose_matched(D.wide_of(lng, True), R.TREATED, pool, pre, "share")
        fakes2[s] = R.did_beta(lng, R.TREATED, m, pre, post, "binomial")
    res["O2_fake_dates_beta"] = fakes2
    s5f2 = {}
    for s in ["2018-01", "2019-01"]:
        pre, post = D.windows(s, True)
        lng = o2c[o2c["period"] <= post.max()]
        pool = D.pool_o2(lng, pre, tuple(D.RMZ2017_FALLBACK))
        m = R.choose_matched(D.wide_of(lng, True), R.TREATED, pool, pre, "share")
        s5f2[s] = R.did_beta(lng, R.TREATED, m, pre, post, "binomial")
    res["O2_S5_fake_dates_beta_no_2017_RMZ_donors"] = s5f2
    res["O2_all_donors"] = D.run_all_donors(o2, pool2, pre_q, post_q, "binomial")
    res["O2_synth"] = D.run_synth(o2, pool2, pre_q, post_q, True)
    s1q = pd.period_range("2022-06", "2024-12", freq="M")[::3]
    res["O2_S1_pre_to_Feb2025"] = strip(D.run(o2, D.pool_o2(o2, s1q), s1q, post_q, "binomial", True))
    s2q = pd.PeriodIndex(list(pd.period_range("2016-03", "2019-09", freq="M")[::3]) + list(pre_q), freq="M")
    res["O2_S2_long_pre"] = strip(D.run(o2, D.pool_o2(o2, s2q), s2q, post_q, "binomial", True))
    res["O2_S5_no_2017_RMZ_donors"] = strip(D.run(o2, D.pool_o2(o2, pre_q, rmz), pre_q, post_q, "binomial", True))
    s3q = D.DER / "o2_quarterly_a6_s3.csv.gz"
    if s3q.exists():
        x = pd.read_csv(s3q)
        x["period"] = pd.PeriodIndex(x["period"], freq="M")
        res["O2_S3_no_hamilton_heights"] = strip(D.run(x[["district", "period", "y", "n"]], pool2, pre_q,
                                                       post_q, "binomial", True))
    # Planned secondary: properties with active rat signs (count). Lots per district are constant,
    # so a per-1,000-lots rate is absorbed by the district fixed effect.
    cnt = o2[["district", "period", "y"]]
    res["O2_secondary_rat_activity_property_count"] = strip(D.run(cnt, pool2, pre_q, post_q, "poisson", False))
    pp = D.DER / "o2_quarterly_a6_preinspected.csv.gz"
    if pp.exists():  # run after other results were seen (deviation 11)
        x = pd.read_csv(pp)
        x["period"] = pd.PeriodIndex(x["period"], freq="M")
        x = x[["district", "period", "y", "n"]]
        res["O2_secondary_preinspected_properties"] = strip(D.run(x, D.pool_o2(x, pre_q), pre_q, post_q,
                                                                  "binomial", True))
    res["O2_vs_MN11_only"] = R.did_beta(o2, R.TREATED, ["MN11"], pre_q, post_q, "binomial")

    # ------------------------------------------------ classification (plan section 8)
    neg_true = [(negs[c]["beta"], _neg_p(negs[c])) for c in ("noise_res", "heat") if c in negs]
    if not neg_true and "mouse_near_negative" in negs:
        neg_true = [(negs["mouse_near_negative"]["beta"], _neg_p(negs["mouse_near_negative"]))]
    res["O1_verdict"] = R.classify(r["beta"], r["p_one_sided"], [fakes["2018-01"], fakes["2019-01"]],
                                   neg_true, r["pretrend_outside"])
    res["O2_verdict"] = R.classify(r2["beta"], r2["p_one_sided"], [fakes2["2018-01"], fakes2["2019-01"]],
                                   neg_true, r2["pretrend_outside"], rv["guard_fired"])
    for k in ("O1", "O2", "O2_volume"):
        res[k] = strip(res[k])
    (OUT / "results.json").write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps({k: res[k] for k in ("O1_verdict", "O2_verdict")}, indent=2))


def _neg_p(x: dict) -> float:
    """Placebo p for a negative control. Plan: p > 0.20 is required, and a reporting drop
    would show as a *reduction*, so this is the one-sided reduction p."""
    return x["p_one_sided"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--matched-only", action="store_true")
    a = ap.parse_args()
    matched_only() if a.matched_only else main()

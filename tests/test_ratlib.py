import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import ratlib as R  # noqa: E402


def test_normalize_address():
    assert R.normalize_address("0525 West 147th Street") == "525 W 147TH ST"
    assert R.normalize_address("525  W. 147TH ST") == "525 W 147TH ST"
    assert R.normalize_address(None) == ""
    assert R.normalize_address(float("nan")) == ""
    assert R.normalize_address("12-04 Amsterdam Avenue") == "12 04 AMSTERDAM AVE"


def test_location_key_fallback():
    assert R.location_key("", "40.82612345", "-73.9467") == "P:40.8261,-73.9467"
    assert R.location_key(None, None, None) == ""
    assert R.location_key("1 Broadway", 1, 2).startswith("A:")


def test_pilot_quarters():
    m = pd.Series(pd.period_range("2025-01", "2025-12", freq="M"))
    q = R.quarter_start(m, 6)
    got = dict(zip(m.astype(str), q.astype(str)))
    assert got["2025-01"] == "2024-12"
    assert got["2025-02"] == "2024-12"
    assert got["2025-05"] == "2025-03"
    assert got["2025-06"] == got["2025-08"] == "2025-06"
    assert got["2025-11"] == "2025-09"
    assert got["2025-12"] == "2025-12"
    qc = R.quarter_start(m, 1)
    assert set(qc.astype(str)) == {"2025-01", "2025-04", "2025-07", "2025-10"}


def test_fake_windows_shape():
    pre, post = R.fake_windows("2018-01")
    assert str(pre[0]) == "2015-01" and str(pre[-1]) == "2017-05" and len(pre) == 29
    assert str(post[0]) == "2018-01" and str(post[-1]) == "2018-12"
    pre, post = R.fake_windows("2025-06")  # real design shape
    assert str(pre[0]) == "2022-06" and str(pre[-1]) == "2024-10" and len(pre) == 29
    pre, _ = R.fake_windows("2023-06")
    assert str(pre[0]) == "2022-01"  # covid months removed


def _synthetic(effect: float, n_districts: int = 45, seed: int = 0):
    rng = np.random.default_rng(seed)
    months = pd.period_range("2022-06", "2026-05", freq="M")
    names = ["MN09"] + [f"D{i:02d}" for i in range(n_districts)]
    level = {d: rng.uniform(3, 5) for d in names}
    season = np.sin(2 * np.pi * months.month / 12) * 0.4
    shock = rng.normal(0, 0.05, len(months))
    rows = []
    post = months >= pd.Period("2025-06", "M")
    for d in names:
        dev = rng.normal(0, 0.12, len(months))
        mu = np.exp(level[d] + season + shock + dev + (np.log1p(effect) * post if d == "MN09" else 0))
        y = rng.poisson(mu)
        rows += [{"district": d, "period": m, "y": v} for m, v in zip(months, y)]
    long = pd.DataFrame(rows)
    wide = long.pivot(index="period", columns="district", values="y")
    pre = pd.period_range("2022-06", "2024-10", freq="M")
    postp = pd.period_range("2025-06", "2026-05", freq="M")
    return long, wide, [n for n in names if n != "MN09"], pre, postp


def test_did_recovers_effect_and_placebo_inference():
    long, wide, pool, pre, post = _synthetic(-0.30)
    inf, matched = R.run_with_placebos(long, wide, pool, pre, post, "count", "poisson")
    assert len(matched["MN09"]) == 10 and "MN09" not in sum(matched.values(), [])[10:]
    assert abs(inf.effect - (-0.30)) < 0.08
    assert inf.p_one_sided <= 0.05
    lo, hi = inf.range_pct
    assert lo < inf.effect < hi and hi < 0


def test_null_effect_not_significant():
    long, wide, pool, pre, post = _synthetic(0.0, seed=3)
    inf, _ = R.run_with_placebos(long, wide, pool, pre, post, "count", "poisson")
    assert abs(inf.effect) < 0.12
    assert inf.p_one_sided > 0.05


def test_binomial_did():
    rng = np.random.default_rng(1)
    q = pd.period_range("2022-06", "2026-03", freq="M")[::3]
    rows = []
    for d in ["MN09"] + [f"D{i}" for i in range(12)]:
        base = rng.uniform(-1.2, -0.6)
        for i, p in enumerate(q):
            n = 2000
            logit = base + (np.log(0.6) if d == "MN09" and p >= pd.Period("2025-06", "M") else 0)
            rows.append({"district": d, "period": p, "n": n, "y": rng.binomial(n, 1 / (1 + np.exp(-logit)))})
    long = pd.DataFrame(rows)
    pre = pd.PeriodIndex([p for p in q if p <= pd.Period("2024-06", "M")], freq="M")
    post = pd.PeriodIndex([p for p in q if p >= pd.Period("2025-06", "M")], freq="M")
    b = R.did_beta(long, "MN09", [f"D{i}" for i in range(12)], pre, post, family="binomial")
    assert abs(b - np.log(0.6)) < 0.15


def test_synth_gap_recovers():
    long, wide, pool, pre, post = _synthetic(-0.30, seed=5)
    g = R.synth_gap(wide, "MN09", pool, pre, post, "count")
    assert abs(g - np.log(0.7)) < 0.12


def test_classify():
    b = np.log(0.75)
    assert R.classify(b, 0.02, [-0.05, 0.03], [(0.01, 0.6)], 0) == "evidence of a reduction"
    assert R.classify(b, 0.09, [-0.05], [(0.01, 0.6)], 0).startswith("consistent")
    assert R.classify(b, 0.02, [-0.05], [(-0.2, 0.6)], 0).startswith("consistent")  # neg ctl too big
    assert R.classify(np.log(0.97), 0.01, [], [], 0) == "no sign of a reduction"
    assert R.classify(b, 0.02, [-0.05], [], 2).startswith("consistent")


def test_mde_normal_multipliers():
    rng = np.random.default_rng(0)
    out = R.mde(rng.normal(0, 0.1, 200000))
    assert abs(out["log_50"] / 0.1 + 1.645) < 0.03
    assert abs(out["log_80"] / 0.1 + 2.49) < 0.04

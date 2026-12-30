"""End-to-end smoke test of power_check.py and did.py on synthetic derived panels."""
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import design as D  # noqa: E402
import did  # noqa: E402
import power_check  # noqa: E402
import ratlib as R  # noqa: E402

BOROS = ["MN"] * 12 + ["BX"] * 12 + ["BK"] * 18 + ["QN"] * 14 + ["SI"] * 3


def _names():
    out, c = [], {}
    for b in BOROS:
        c[b] = c.get(b, 0) + 1
        out.append(f"{b}{c[b]:02d}")
    return out


def _make(der: pathlib.Path, effect: float, seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    names = _names()
    months = pd.period_range("2015-01", "2026-08", freq="M")
    season = 0.4 * np.sin(2 * np.pi * months.month / 12)
    shock = rng.normal(0, .05, len(months))
    post = months >= pd.Period("2025-06", "M")
    rows, nc_rows = [], []
    for d in names:
        lvl = rng.uniform(2.5, 5)
        dev = rng.normal(0, .1, len(months))
        eff = np.log1p(effect) * post if d == "MN09" else 0
        mu = np.exp(lvl + season + shock + dev + eff)
        rat = rng.poisson(mu)
        for m, v, mm in zip(months, rat, mu):
            rows.append(dict(district=d, period=str(m), rat_dedup=v, rat_raw=int(v * 1.3),
                             rat_dedup_nodupclose=v, mouse_dedup=rng.poisson(mm / 4),
                             rodent_all_dedup=int(v * 1.6), cond_attract_dedup=rng.poisson(mm / 5)))
            nc_rows.append(dict(district=d, period=str(m), noise_res=rng.poisson(200), heat=rng.poisson(150)))
    pd.DataFrame(rows).to_csv(der / "o1_monthly.csv.gz", index=False)
    pd.DataFrame(nc_rows).to_csv(der / "negcontrols_monthly.csv.gz", index=False)
    for anchor in (6, 1):
        q = sorted(set(R.quarter_start(pd.Series(months), anchor)))
        qr = []
        for d in names:
            base = rng.uniform(-1.5, -0.5)
            for p in q:
                n = int(rng.integers(60, 300))
                lg = base + (np.log(1 + effect) if d == "MN09" and p >= pd.Period("2025-06", "M") else 0)
                qr.append(dict(district=d, period=str(p), n=n, y=rng.binomial(n, 1 / (1 + np.exp(-lg)))))
        pd.DataFrame(qr).to_csv(der / f"o2_quarterly_a{anchor}.csv.gz", index=False)


def test_pipeline(tmp_path, monkeypatch):
    der, out = tmp_path / "der", tmp_path / "out"
    der.mkdir()
    out.mkdir()
    _make(der, -0.35)
    (out / "data_checks.json").write_text(json.dumps({"field_polygon_agreement": {n: 0.99 for n in _names()}}))
    monkeypatch.setattr(D, "DER", der)
    monkeypatch.setattr(D, "ROOT", tmp_path)
    (tmp_path / "outputs").mkdir()
    monkeypatch.setattr(did, "OUT", out)
    power_check.main()
    pc = json.loads((tmp_path / "outputs/power_check.json").read_text())
    assert pc["O1_rat_sightings"]["n_placebo_estimates"] > 40
    did.matched_only()
    did.main()
    res = json.loads((out / "results.json").read_text())
    assert abs(res["O1"]["effect"] + 0.35) < 0.1
    assert res["O1"]["p_one_sided"] <= 0.05
    assert res["O1_verdict"] in ("evidence of a reduction",
                                 "consistent with a reduction but not distinguishable from what would have happened anyway")
    assert res["O2"]["effect"] < -0.15
    assert set(res["O1_spillover"]) == {"MN07", "MN10", "MN12"}


def test_west_harlem_rejects_a_late_311_panel(tmp_path, monkeypatch):
    monkeypatch.setattr(did, "OUT", tmp_path)
    monkeypatch.setattr(D, "load_o1", lambda: pd.DataFrame({"period": pd.PeriodIndex(["2026-10"], freq="M")}))
    for analyze in (did.main, did.matched_only):
        with pytest.raises(ValueError, match="West Harlem requires 311 panels through 2026-09"):
            analyze()
    assert not list(tmp_path.iterdir())

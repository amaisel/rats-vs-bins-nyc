"""Expansion estimator, blinding guard and analysis entry point, on synthetic panels."""
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import expansion as E  # noqa: E402
import expansion_did as X  # noqa: E402
import map311  # noqa: E402
import ratlib as R  # noqa: E402

NAMES = E.TREATED + [E.SEEN] + [f"ZZ{i:02d}" for i in range(40)]
ADJ = {d: [] for d in NAMES}
STARTS = dict(zip(E.TREATED, ["2018-01"] + ["2018-07"] * 3 + ["2019-01"] * 3))


def fake(effect: float = 1.0, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = pd.period_range("2015-01", "2019-12", freq="M")
    mu = np.outer(1 + 0.3 * np.sin(np.arange(len(t)) * 2 * np.pi / 12), rng.uniform(40, 120, len(NAMES)))
    w = pd.DataFrame(rng.poisson(mu), index=t, columns=NAMES).astype(float)
    for d, s in STARTS.items():
        w.loc[E.windows(s)[1], d] = np.round(w.loc[E.windows(s)[1], d] * effect)
    return w


def test_beta_equals_poisson_regression():
    w = fake()
    pre, post = E.windows("2018-01")
    b, donors, _ = E.Window(w, "2018-01", 12).beta("BK02", [d for d in NAMES if d.startswith("ZZ")])
    long = w.stack().rename("y").reset_index().set_axis(["period", "district", "y"], axis=1)
    assert len(donors) == 10
    assert b == pytest.approx(R.did_beta(long, "BK02", donors, pre, post), abs=1e-6)


def test_analysis_finds_a_planted_drop_and_not_a_null():
    heat = {"p_one_sided": 0.5}
    hit = X.analyse(fake(0.7), STARTS, ADJ, {}, draws=300)
    assert hit["effect"] == pytest.approx(-0.3, abs=0.05) and hit["p_one_sided"] <= 0.01
    assert X.verdict(hit, heat) == "evidence of a reduction"
    assert "a check failed" in X.verdict(hit, {"p_one_sided": 0.01})
    null = X.analyse(fake(1.0), STARTS, ADJ, {}, draws=300)
    assert abs(null["effect"]) < 0.06 and X.verdict(null, heat) == "no evidence of a reduction"


def test_verdict_needs_five_districts_and_every_leave_one_out():
    r = {"effect": -0.15, "p_one_sided": 0.03, "districts": dict.fromkeys(E.TREATED), "leave_one_out": {"BK02": 0.01}}
    assert "a check failed" in X.verdict(r, {"p_one_sided": 0.5})
    assert X.verdict({**r, "districts": {"BK02": 0}}, {"p_one_sided": 0.5}) == "too few districts for a verdict"


def test_served_later_and_neighbouring_districts_are_not_donors(monkeypatch):
    w, seen, orig = fake(), {}, E.Window.beta

    def spy(self, target, pool, k=10):
        seen.setdefault(target, set()).update(pool)
        return orig(self, target, pool, k)

    monkeypatch.setattr(E.Window, "beta", spy)
    X.analyse(w, STARTS, {**ADJ, "BK02": ["ZZ01"]}, {"ZZ02": "2019-12", "ZZ03": "2020-01"}, draws=1)
    assert not {"ZZ01", "ZZ02", *E.TREATED, E.SEEN} & seen["BK02"]
    assert {"ZZ01", "ZZ03"} <= seen["SI01"] and "ZZ02" not in seen["SI01"]


def test_schedule_must_be_complete():
    raw = {d: {"start": "2027-07"} for d in E.TREATED} | {"later": {}, "excluded_months": []}
    assert X.schedule(raw)[0] == dict.fromkeys(E.TREATED, "2027-07")
    assert list(X.schedule(raw, progress=True)[0]) == ["BK02", "BX02", "BX05", "QN02"]
    assert "SI01" not in X.schedule(raw | {"SI01": {"start": "none"}})[0]
    for bad in ({"later": None}, {"excluded_months": None}, {"SI01": {"start": None}}, {"SI01": {"start": "2029-02"}}):
        with pytest.raises(SystemExit):
            X.schedule(raw | bad)


def test_windows_leave_out_pandemic_and_app_gap(monkeypatch):
    pre, post = E.windows("2027-07")
    assert str(pre.min()) == "2024-07" and str(pre.max()) == "2026-11" and len(pre) == 18
    assert str(post.max()) == "2028-06"
    assert len(E.windows("2027-01")[0]) == 20
    monkeypatch.setattr(E, "EXCLUDED", [*E.EXCLUDED, (pd.Period("2027-08", "M"), pd.Period("2027-09", "M"))])
    post = E.windows("2027-07")[1]
    assert len(post) == 12 and str(post.max()) == "2028-08" and pd.Period("2027-08", "M") not in post


def test_panel_is_blind():
    assert E.load("addresses").index.max() < E.BLIND_FROM


def test_loader_refuses_blinded_months(tmp_path, monkeypatch):
    f = tmp_path / "p.csv.gz"
    pd.DataFrame({"district": ["BK02"], "period": ["2026-10"], "addresses": [1]}).to_csv(f, index=False)
    monkeypatch.setattr(E, "PANEL", f)
    with pytest.raises(RuntimeError):
        E.load("addresses")
    assert len(E.load("addresses", unblind=True)) == 1


def test_map_change_uses_yearly_averages():
    c = pd.DataFrame({y: [100, 100] for y in map311.YEARS}, index=["a", "b"])
    c.loc["b", 2025] = 200
    ch = map311.change(c, pd.Series([5000, 5000], index=["a", "b"]), map311.PEAK, map311.LATE, 1.0)
    assert ch.loc["a", "pct"] == pytest.approx(0) and ch.loc["b", "pct"] == pytest.approx(1, abs=0.01)

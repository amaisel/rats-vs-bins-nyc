"""Analysis for docs/expansion-plan.md.

    python3 scripts/expansion_did.py --unblind              main test, once every start date is set
    python3 scripts/expansion_did.py --unblind --progress   waves 1 and 2 only, no verdict

Both refuse to run until data/expansion_schedule.json is filled in from official city pages:
  start            first month counted, or "none" for a district that had not started by January 2029
  later            {district: month of first residential on-street bin} for every other district that has bins by then
  excluded_months  [[first, last], ...] months in which a 311 channel vanished (plan section 4), or []
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import expansion as E  # noqa: E402

DRAWS, SEED, MIN_DISTRICTS, LAST_START = 5000, 20261222, 5, pd.Period("2029-01", "M")
HEAT = E.ROOT / "data/derived/negcontrols_monthly.csv.gz"


def pools(wide: pd.DataFrame, starts: dict[str, str], later: dict[str, str], n_post: int = 12) -> list[str]:
    """Districts used both as comparisons and for the random sets: never served, not served by the
    end of the last after-period, and large enough before the first start."""
    end = max(E.windows(s, n_post)[1].max() for s in starts.values())
    gone = {d for d, m in later.items() if pd.Period(m, "M") <= end}
    pre = E.windows(min(starts.values()), n_post)[0]
    return [d for d in wide.columns if d not in {*E.TREATED, E.SEEN, *gone} and wide.loc[pre, d].mean() >= E.MIN_MEAN]


def analyse(wide: pd.DataFrame, starts: dict[str, str], adj: dict, later: dict[str, str], draws: int = DRAWS, **kw) -> dict:
    pool = pools(wide, starts, later)
    beta, each = E.overall(wide, starts, pool, adj, **kw)
    res = E.infer(beta, E.placebo_draws(wide, list(starts.values()), pool, adj, draws, SEED, **kw))
    res.update(districts={d: float(np.exp(b) - 1) for d, b in each.items()}, comparison_pool=len(pool))
    res["leave_one_out"] = {d: float(np.exp(np.mean([b for k, b in each.items() if k != d])) - 1) for d in each} if len(each) > 1 else {}
    return res


def verdict(rats: dict, heat: dict) -> str:
    """Plan section 6."""
    if len(rats["districts"]) < MIN_DISTRICTS:
        return "too few districts for a verdict"
    if rats["p_one_sided"] > 0.05:
        return "no evidence of a reduction"
    ok = rats["effect"] < -0.05 and all(v < 0 for v in rats["leave_one_out"].values()) and heat["p_one_sided"] > 0.05
    return "evidence of a reduction" if ok else "reports fell more than chance would explain, but a check failed, so this does not count as evidence that the bins did it"


def schedule(raw: dict, progress: bool = False) -> tuple[dict[str, str], dict[str, str], list]:
    want = [d for w in ((1, 2) if progress else E.WAVES) for d in E.WAVES[w]]
    blank = [k for k in want if raw[k]["start"] is None] + [k for k in ("later", "excluded_months") if raw.get(k) is None]
    if blank:
        raise SystemExit(f"Not yet: data/expansion_schedule.json still has no value for {', '.join(blank)}.")
    starts = {d: raw[d]["start"] for d in want if raw[d]["start"] != "none"}
    late = [d for d, s in starts.items() if pd.Period(s, "M") > LAST_START]
    if late:
        raise SystemExit(f"{', '.join(late)} started after {LAST_START}; the plan drops them, so set start to \"none\".")
    return starts, raw["later"], [tuple(pd.Period(m, "M") for m in span) for span in raw["excluded_months"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--unblind", action="store_true")
    ap.add_argument("--progress", action="store_true")
    a = ap.parse_args()
    starts, later, extra = schedule(json.loads((E.ROOT / "data/expansion_schedule.json").read_text()), a.progress)
    if not a.unblind:
        raise SystemExit("Start dates are set. Pass --unblind to compute the result.")
    E.EXCLUDED.extend(extra)
    adj, out = E.neighbours(), {}
    for col in ("addresses", "reports", "phone_web"):
        out[col] = analyse(E.load(col, unblind=True), starts, adj, later)
    w = E.load("addresses", unblind=True)
    for label, kw in (("all neighbors of served districts dropped", {"strict": True}), ("all donors", {"k": None}), ("weighted by size", {"weight": "sqrt"})):
        out[f"addresses, {label}"] = analyse(w, starts, adj, later, **kw)
    out["heat"] = analyse(E.load("heat", unblind=True, path=HEAT), starts, adj, later)
    if a.progress:
        for r in out.values():
            del r["p_one_sided"], r["leave_one_out"]
    else:
        out["verdict"] = verdict(out["addresses"], out["heat"])
        out["reference: a 23% drop is outside the 90% range"] = bool(out["addresses"]["range90"][0] > -0.23)
    name = "expansion_progress.json" if a.progress else "expansion_results.json"
    (E.ROOT / "outputs" / name).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

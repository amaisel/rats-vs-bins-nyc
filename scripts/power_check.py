"""Plan section 7: detectable effect from clean fake dates only (data through 2019).
Run before scripts/did.py; commit outputs/power_check.json first."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import design as D  # noqa: E402
import ratlib as R  # noqa: E402

CLEAN = ["2018-01", "2019-01"]


def main() -> None:
    out = {}
    o1 = D.load_o1()
    o2 = D.load_o2(anchor=1)
    vol = D.load_o2(anchor=1, volume=True)
    for name, long, quarterly, family, share, screen in [
        ("O1_rat_sightings", o1, False, "poisson", False, "o1"),
        ("O2_rat_activity_share", o2, True, "binomial", True, "o2"),
        ("O2_inspection_volume", vol, True, "poisson", False, "o2"),
    ]:
        betas = []
        for s in CLEAN:
            pre, post = D.windows(s, quarterly)
            assert post.max() < D.pd.Period("2020-01", "M")
            lng = long[long["period"] <= post.max()]
            pool = D.pool_o1(lng, pre) if screen == "o1" else D.pool_o2(o2[o2["period"] <= post.max()], pre)
            wide = D.wide_of(lng, share)
            kind = "share" if share else "count"
            for p in pool:
                m = R.choose_matched(wide, p, [d for d in pool if d != p], pre, kind)
                betas.append(R.did_beta(lng, p, m, pre, post, family))
        b = np.array(betas)
        res = R.mde(b)
        res.update(n_placebo_estimates=len(b), q05=float(np.quantile(b, .05)),
                   median=float(np.median(b)), q80=float(np.quantile(b, .8)),
                   detects_23pct_drop_at_50pct_power=bool(np.log(0.77) <= res["log_50"]),
                   detects_23pct_drop_at_80pct_power=bool(np.log(0.77) <= res["log_80"]))
        out[name] = res
    out["note"] = ("Effects are log-scale shifts needed so that MN09's estimate falls below the 5th "
                   "percentile of placebos with 50%/80% probability. True power is lower because "
                   "the decision rule adds other conditions.")
    p = D.ROOT / "outputs/power_check.json"
    p.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

"""No 311 rat reports came through the mobile app from September 16, 2025 to July 28, 2026 (deviation 14).

Added 2026-12-22, after the West Harlem results were known (docs/deviations.md, entry 12). Measures
the gap, what it does to year-over-year comparisons, and whether it changes the West Harlem estimate.
Input: --src PATH, or data/raw/sr311_rodent_to_2026-09.csv.gz by default. Output: outputs/app_gap.json,
data/derived/o1_channel_monthly.csv.gz (district, period, all, phone_web, app; one per address per day)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_panels as B  # noqa: E402
import design as D  # noqa: E402
import ratlib as R  # noqa: E402

GAP = pd.period_range("2025-09", "2026-07", freq="M")  # months with any days of no app reports
FULL_GAP = pd.period_range("2025-10", "2026-06", freq="M")  # months with none at all


def load(src: pathlib.Path | None = None) -> pd.DataFrame:
    capped = B.RAW / "sr311_rodent_to_2026-09.csv.gz"
    if src is None and capped.exists():
        src = capped
    sr = pd.read_csv(src, dtype=str) if src is not None else B.read("sr311_rodent.csv")
    sr["created"] = pd.to_datetime(sr["created_date"])
    end = pd.Timestamp(R.PUBLIC_THROUGH) + pd.Timedelta(days=1)
    sr = sr[sr["created"] < end].drop_duplicates("unique_key")
    sr["period"] = sr["created"].dt.to_period("M")
    sr["app"] = sr["open_data_channel_type"] == "MOBILE"
    return sr


def panel(sr: pd.DataFrame) -> pd.DataFrame:
    names, geoms = B.load_districts()
    r = sr[sr["descriptor"].fillna("").str.strip().str.lower() == "rat sighting"].copy()
    r["district"] = B.assign(r["latitude"], r["longitude"], names, geoms)
    r["loc"] = [R.location_key(a, x, y) for a, x, y in zip(r["incident_address"], r["latitude"], r["longitude"])]
    r = r[r["district"].notna() & (r["loc"] != "")].copy()
    r["day"] = r["created"].dt.date
    g, key = ["district", "period"], ["district", "loc", "day"]
    out = pd.concat([r.drop_duplicates(key).groupby(g).size().rename("all"),
                     r[~r["app"]].drop_duplicates(key).groupby(g).size().rename("phone_web"),
                     r[r["app"]].drop_duplicates(key).groupby(g).size().rename("app")], axis=1)
    full = pd.MultiIndex.from_product([names, pd.period_range(r["period"].min(), r["period"].max(), freq="M")], names=g)
    return out.reindex(full, fill_value=0).fillna(0).astype(int).reset_index()


def main(src: pathlib.Path | None = None) -> None:
    sr = load(src)
    app = sr.loc[sr["app"], "created"]
    out = {"last_app_report_before_gap": str(app[app < "2026-05-01"].max()),
           "first_app_report_after_gap": str(app[app > "2025-12-01"].min()),
           "app_reports_in_full_gap_months": int(sr[sr["app"] & sr["period"].isin(FULL_GAP)].shape[0])}
    p = panel(sr)
    p.to_csv(D.DER / "o1_channel_monthly.csv.gz", index=False)
    city = p.groupby("period")[["all", "phone_web", "app"]].sum()

    def yoy(frame: pd.DataFrame, col: str, a: str, b: str) -> float:
        now = pd.period_range(a, b, freq="M")
        return round(float(frame.loc[now, col].sum() / frame.loc[now - 12, col].sum() - 1), 3)

    spans = {"pilot year, Jun 2025-May 2026": ("2025-06", "2026-05"), "before the gap, Jun-Aug 2025": ("2025-06", "2025-08"),
             "gap, Oct 2025-Jun 2026": ("2025-10", "2026-06"), "Aug-Sep 2026 against Aug-Sep 2024": None,
             "app back, Aug 2026": ("2026-08", "2026-08")}
    mn = p[p["district"] == R.TREATED].set_index("period")
    matched = json.loads((D.ROOT / "outputs/matched_set.json").read_text())["O1_matched"]
    ms = p[p["district"].isin(matched)].groupby("period")[["all", "phone_web", "app"]].sum()
    out["year_over_year"] = {}
    for k, span in spans.items():
        if span:
            out["year_over_year"][k] = {f"{n} {c}": yoy(f, c, *span) for n, f in (("city", city), ("MN09", mn), ("matched 10", ms))
                                        for c in ("all", "phone_web")}
    late, early = pd.period_range("2026-08", "2026-09", freq="M"), pd.period_range("2024-08", "2024-09", freq="M")
    out["year_over_year"]["Aug-Sep 2026 against Aug-Sep 2024"] = {f"city {c}": round(float(city.loc[late, c].sum() / city.loc[early, c].sum() - 1), 3)
                                                                   for c in ("all", "phone_web")}
    base = pd.period_range("2024-06", "2025-05", freq="M")
    share = p[p["period"].isin(base)].groupby("district")[["app", "all"]].sum()
    share = share["app"] / share["all"]
    out["app_share_before_gap"] = {"city": round(float(city.loc[base, "app"].sum() / city.loc[base, "all"].sum()), 3),
                                   "MN09": round(float(share[R.TREATED]), 3), "matched 10": round(float(ms.loc[base, "app"].sum() / ms.loc[base, "all"].sum()), 3),
                                   "lowest and highest district": [round(float(share.min()), 3), round(float(share.max()), 3)]}

    # West Harlem estimate again with the study's own matched-district method
    pre, post = D.windows(D.REAL_START, False)
    out["west_harlem"] = {}
    for label, col, months in (("all channels, as published", "all", post), ("phone and web only", "phone_web", post),
                               ("all channels, June to August 2025 only", "all", post[:3])):
        long = p.assign(y=p[col])[["district", "period", "y"]]
        r = D.run(long, D.pool_o1(long, pre), pre, months, "poisson", False)
        out["west_harlem"][label] = {k: r[k] for k in ("effect", "range90", "p_one_sided", "n_placebos", "matched")}
    # how much of the lost app volume went to the website, October to June against a year earlier
    rat = sr[sr["descriptor"].fillna("").str.strip().str.lower() == "rat sighting"]
    n = lambda ch, m: int(((rat["open_data_channel_type"] == ch) & rat["period"].isin(m)).sum())
    ago, summer = FULL_GAP - 12, pd.period_range("2025-06", "2025-08", freq="M")
    web, app0, web0 = n("ONLINE", FULL_GAP), n("MOBILE", ago), n("ONLINE", ago)
    trends = {"no trend": 1.0, "same change as phone": n("PHONE", FULL_GAP) / n("PHONE", ago),
              "change in all reports, June to August 2025": sum(n(c, summer) for c in ("ONLINE", "PHONE", "MOBILE")) / sum(n(c, summer - 12) for c in ("ONLINE", "PHONE", "MOBILE"))}
    out["web_substitution"] = {k: round((web - web0 * t) / (app0 * t), 2) for k, t in trends.items()}
    out["monthly_city"] = {str(k): v for k, v in city.loc["2024-06":].to_dict(orient="index").items()}
    (D.ROOT / "outputs/app_gap.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "monthly_city"}, indent=1, default=float))
    print(city.loc["2024-06":].T.to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=pathlib.Path, help="path to the 311 CSV or CSV.gz")
    main(parser.parse_args().src)

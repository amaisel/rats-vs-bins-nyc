"""Monthly 311 rat-sighting panel for the expansion plan, cut off before the first Brooklyn 2 bins.

By default it refuses anything later. At the analysis date (plan section 6): --src FILE --through YYYY-MM.

Input:  data/raw/sr311_rodent_to_2026-09.csv.gz (311 Rodent requests, created before October 2026),
        data/raw/community_districts.geojson
Output: data/derived/expansion_o1_monthly.csv.gz (district, period, reports, addresses, phone_web)
          reports   = one per address per day (the West Harlem study's outcome)
          addresses = different addresses reporting in the month
          phone_web = the same, without reports filed through the mobile app
        data/derived/district_neighbours.json, outputs/expansion_panel_manifest.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_panels as B  # noqa: E402
import expansion as E  # noqa: E402
import ratlib as R  # noqa: E402

SRC = B.RAW / "sr311_rodent_to_2026-09.csv.gz"


def panel(sr: pd.DataFrame, names: list[str], geoms: list, last: pd.Period = E.BLIND_FROM - 1) -> pd.DataFrame:
    sr = sr.drop_duplicates("unique_key")
    sr = sr[sr["descriptor"].fillna("").str.strip().str.lower() == "rat sighting"].copy()
    sr["created"] = pd.to_datetime(sr["created_date"], errors="coerce")
    sr["period"] = sr["created"].dt.to_period("M")
    sr = sr[sr["created"].notna() & (sr["period"] <= last)].copy()
    sr["district"] = B.assign(sr["latitude"], sr["longitude"], names, geoms)
    sr["loc"] = [R.location_key(a, x, y) for a, x, y in zip(sr["incident_address"], sr["latitude"], sr["longitude"])]
    sr = sr[sr["district"].notna() & (sr["loc"] != "")].copy()
    sr["day"] = sr["created"].dt.date
    g = ["district", "period"]
    out = pd.concat([sr.drop_duplicates(["district", "loc", "day"]).groupby(g).size().rename("reports"),
                     sr.drop_duplicates(["district", "period", "loc"]).groupby(g).size().rename("addresses"),
                     sr[sr["open_data_channel_type"] != "MOBILE"].drop_duplicates(["district", "period", "loc"]).groupby(g).size().rename("phone_web")], axis=1)
    full = pd.MultiIndex.from_product([names, pd.period_range(sr["period"].min(), sr["period"].max(), freq="M")], names=g)
    return out.reindex(full).fillna(0).astype(int).reset_index()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=pathlib.Path, default=SRC)
    ap.add_argument("--through", default=str(E.BLIND_FROM - 1), help="last month to keep, YYYY-MM")
    a = ap.parse_args()
    names, geoms = B.load_districts()
    p = panel(pd.read_csv(a.src, dtype=str), names, geoms, pd.Period(a.through, "M"))
    p.to_csv(E.PANEL, index=False)
    # neighbours: district boundaries within 200 feet of each other (NY State Plane feet)
    tr = Transformer.from_crs(4326, 2263, always_xy=True).transform
    to_ft = lambda xy: np.column_stack(tr(xy[:, 0], xy[:, 1]))
    ft = [shapely.transform(g, to_ft).buffer(100) for g in geoms]
    adj = {a: sorted(b for b, gb in zip(names, ft) if b != a and ga.intersects(gb)) for a, ga in zip(names, ft)}
    E.ADJ.write_text(json.dumps(adj, indent=1))
    (E.ROOT / "outputs/expansion_panel_manifest.json").write_text(json.dumps({
        "built": str(pd.Timestamp.today().date()), "source": a.src.name,
        "source_sha256": hashlib.sha256(a.src.read_bytes()).hexdigest(),
        "last_month": str(p["period"].max()),
        "queries": "76ig-c548 (2015-2019) and erm2-nwe9 (2020 on), complaint_type = 'Rodent'",
    }, indent=1))
    print(p[["reports", "addresses"]].sum(), p["period"].max())


if __name__ == "__main__":
    main()

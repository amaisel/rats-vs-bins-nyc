"""Build district panels from data/raw (plan sections 3-4).

Outputs in data/derived/:
  o1_monthly.csv.gz       district, period, rat_dedup, rat_raw, rat_dedup_nodupclose, mouse_dedup,
                          rodent_all_dedup, cond_attract_dedup
  o2_quarterly_a6.csv.gz  district, period(quarter start, pilot-aligned), n (properties), y (rat activity)
  o2_quarterly_a1.csv.gz  same with calendar quarters (for January fake dates)
  negcontrols_monthly.csv.gz  district, period, noise_res, heat
  rows_unplaced.csv       share of rows that could not be placed, by year and dataset
and outputs/data_checks.json (code values, channel mix, field/polygon agreement).
Run: python3 scripts/build_panels.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ratlib as R  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, DER, OUT = ROOT / "data/raw", ROOT / "data/derived", ROOT / "outputs"
BORO = {"1": "MN", "2": "BX", "3": "BK", "4": "QN", "5": "SI"}
RAT_RESULTS = {"failed for rat activity", "failed for rat activity and other reason"}  # deviation 6
BORO_NAME = {"MANHATTAN": "MN", "BRONX": "BX", "BROOKLYN": "BK", "QUEENS": "QN", "STATEN ISLAND": "SI"}


def read(name: str, **kw) -> pd.DataFrame:
    p = RAW / name
    if not p.exists() and (RAW / (name + ".gz")).exists():
        p = RAW / (name + ".gz")
    df = pd.read_csv(p, dtype=str, low_memory=False, **kw)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def load_districts() -> tuple[list[str], list]:
    gj = json.loads((RAW / "community_districts.geojson").read_text())
    names, geoms = [], []
    for f in gj["features"]:
        props = {k.lower(): v for k, v in f["properties"].items()}
        code = str(props.get("borocd") or props.get("boro_cd"))
        code = str(int(float(code)))
        if int(code[1:]) > 18:  # joint interest areas (parks, airports)
            continue
        names.append(f"{BORO[code[0]]}{int(code[1:]):02d}")
        geoms.append(shape(f["geometry"]))
    return names, geoms


def assign(lat: pd.Series, lon: pd.Series, names: list[str], geoms: list) -> pd.Series:
    la = pd.to_numeric(lat, errors="coerce").to_numpy()
    lo = pd.to_numeric(lon, errors="coerce").to_numpy()
    out = np.full(len(la), None, dtype=object)
    ok = ~(np.isnan(la) | np.isnan(lo)) & (la > 40) & (la < 41.1) & (lo > -74.5) & (lo < -73.5)
    pts = shapely.points(lo[ok], la[ok])
    tree = shapely.STRtree(geoms)
    pi, gi = tree.query(pts, predicate="within")
    idx = np.flatnonzero(ok)
    out[idx[pi]] = np.array(names, dtype=object)[gi]
    return pd.Series(out, index=lat.index)


def field_district(cb: pd.Series) -> pd.Series:
    """311 community_board text like '09 MANHATTAN' -> 'MN09'; else None."""
    s = cb.fillna("").str.upper().str.strip()
    num = s.str.extract(r"^(\d{1,2})\s+(.*)$")
    code = num[1].map(BORO_NAME)
    n = pd.to_numeric(num[0], errors="coerce")
    res = code + n.map(lambda x: f"{int(x):02d}" if pd.notna(x) else None)
    return res.where(code.notna() & n.notna() & (n <= 18))


def drop_s3(district: pd.Series, lat: pd.Series, lon: pd.Series, poly) -> pd.Series:
    """Sensitivity S3: points of MN09 inside the Hamilton Heights polygon get no district."""
    la = pd.to_numeric(lat, errors="coerce").to_numpy()
    lo = pd.to_numeric(lon, errors="coerce").to_numpy()
    inside = np.zeros(len(la), dtype=bool)
    ok = ~(np.isnan(la) | np.isnan(lo))
    inside[ok] = shapely.contains_xy(poly, lo[ok], la[ok])
    return district.where(~((district == R.TREATED).to_numpy() & inside))


def main(s3: bool = False, through: str | None = R.PUBLIC_THROUGH) -> None:
    DER.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    names, geoms = load_districts()
    sfx = "_s3" if s3 else ""
    poly = shape(json.loads((ROOT / "data/s3_polygon.geojson").read_text())["features"][0]["geometry"]) if s3 else None
    checks: dict = {"n_districts": len(names)}
    unplaced = []
    end = pd.Timestamp.max
    if through is not None:
        cutoff = pd.Timestamp(through)
        if not cutoff.is_month_end:
            raise ValueError("--through must be the last day of a month because the negative controls are monthly")
        end = cutoff + pd.Timedelta(days=1)

    # ------------------------------------------------------------ 311 rodent
    sr = read("sr311_rodent.csv")
    sr["created"] = pd.to_datetime(sr["created_date"], errors="coerce")
    sr = sr[sr["created"] < end]
    n0 = len(sr)
    sr = sr.drop_duplicates("unique_key")
    checks["sr311_dupe_unique_keys_dropped"] = n0 - len(sr)
    sr["period"] = sr["created"].dt.to_period("M")
    sr["day"] = sr["created"].dt.date
    sr["district"] = assign(sr["latitude"], sr["longitude"], names, geoms)
    if s3:
        sr["district"] = drop_s3(sr["district"], sr["latitude"], sr["longitude"], poly)
    sr["district_field"] = field_district(sr["community_board"])
    sr["year"] = sr["created"].dt.year
    unplaced.append(sr.groupby("year")["district"].apply(lambda s: s.isna().mean()).rename("sr311_rodent"))
    checks["sr311_descriptors"] = sr["descriptor"].value_counts().to_dict()
    checks["sr311_channel_by_year_MN09"] = (
        sr[sr["district"] == R.TREATED].groupby("year")["open_data_channel_type"]
        .value_counts(normalize=True).round(3).unstack(fill_value=0).to_dict(orient="index"))
    placed = sr[sr["district"].notna() & sr["district_field"].notna()]
    agree = (placed["district"] == placed["district_field"]).groupby(placed["district"]).mean()
    checks["field_polygon_agreement"] = agree.round(4).to_dict()
    sr = sr[sr["district"].notna()].copy()
    sr["loc"] = [R.location_key(a, la, lo) for a, la, lo in
                 zip(sr["incident_address"], sr["latitude"], sr["longitude"])]
    dupclose = sr["resolution_description"].fillna("").str.contains("duplicate", case=False)

    def dedup_count(mask: pd.Series, name: str) -> pd.Series:
        # Street addresses are not unique across districts (especially boroughs).
        d = sr[mask & (sr["loc"] != "")].drop_duplicates(["district", "loc", "day"])
        return d.groupby(["district", "period"]).size().rename(name)

    desc = sr["descriptor"].fillna("").str.strip().str.lower()
    rat = desc == "rat sighting"
    parts = [
        dedup_count(rat, "rat_dedup"),
        sr[rat].groupby(["district", "period"]).size().rename("rat_raw"),
        dedup_count(rat & ~dupclose, "rat_dedup_nodupclose"),
        dedup_count(desc == "mouse sighting", "mouse_dedup"),
        dedup_count(pd.Series(True, index=sr.index), "rodent_all_dedup"),
        dedup_count(desc == "condition attracting rodents", "cond_attract_dedup"),
    ]
    months = pd.period_range(sr["period"].min(), sr["period"].max(), freq="M")
    full = pd.MultiIndex.from_product([names, months], names=["district", "period"])
    o1 = pd.concat(parts, axis=1).reindex(full, fill_value=0).fillna(0).astype(int).reset_index()
    o1.to_csv(DER / f"o1_monthly{sfx}.csv.gz", index=False)
    checks["sr311_period_range"] = [str(months[0]), str(months[-1])]

    # ------------------------------------------------------------ negative controls
    nc = read("sr311_negcontrols.csv") if not s3 else pd.DataFrame(
        columns=["community_board", "month", "complaint_type", "n"])
    nc["district"] = field_district(nc["community_board"])
    nc["period"] = pd.to_datetime(nc["month"], errors="coerce").dt.to_period("M")
    nc["n"] = pd.to_numeric(nc["n"], errors="coerce").fillna(0).astype(int)
    nc = nc[nc["district"].notna() & nc["period"].notna()]
    ncw = nc.pivot_table(index=["district", "period"], columns="complaint_type", values="n",
                         aggfunc="sum", fill_value=0)
    ncw = ncw.rename(columns={"Noise - Residential": "noise_res", "HEAT/HOT WATER": "heat"})
    if not s3:
        ncw.reindex(full, fill_value=0).reset_index().to_csv(DER / "negcontrols_monthly.csv.gz", index=False)

    # ------------------------------------------------------------ inspections
    ins = read("inspections.csv")
    ins["date"] = pd.to_datetime(ins["inspection_date"], errors="coerce")
    ins = ins[ins["date"] < end]
    n0 = len(ins)
    ins = ins.drop_duplicates()
    checks["inspection_exact_dupes_dropped"] = n0 - len(ins)
    checks["inspection_types"] = ins["inspection_type"].value_counts().to_dict()
    checks["inspection_results"] = ins["result"].value_counts().to_dict()
    pluto = read("pluto.csv")
    pluto["bbl10"] = pd.to_numeric(pluto["bbl"], errors="coerce").astype("Int64").astype(str)
    pl = pluto.drop_duplicates("bbl10").set_index("bbl10")[["latitude", "longitude"]]
    ins["bbl10"] = pd.to_numeric(ins["bbl"], errors="coerce").astype("Int64").astype(str)
    lat = pd.to_numeric(ins["latitude"], errors="coerce")
    lon = pd.to_numeric(ins["longitude"], errors="coerce")
    miss = lat.isna() | lon.isna() | (lat == 0)
    lat[miss] = pd.to_numeric(ins.loc[miss, "bbl10"].map(pl["latitude"]), errors="coerce")
    lon[miss] = pd.to_numeric(ins.loc[miss, "bbl10"].map(pl["longitude"]), errors="coerce")
    ins["lat"], ins["lon"] = lat, lon
    ins["district"] = assign(lat, lon, names, geoms)
    if s3:
        ins["district"] = drop_s3(ins["district"], lat, lon, poly)
    ins["year"] = ins["date"].dt.year
    unplaced.append(ins.groupby("year")["district"].apply(lambda s: s.isna().mean()).rename("inspections"))
    ins = ins[ins["district"].notna()].copy()
    bbl_ok = ins["bbl10"].str.fullmatch(r"[1-5]\d{9}") & ~ins["bbl10"].str.endswith("00000000")
    bin_s = ins.get("bin", pd.Series("", index=ins.index)).fillna("")
    bin_ok = bin_s.str.fullmatch(r"[1-5]\d{6}") & ~bin_s.str.fullmatch(r"[1-5]000000")
    ins["prop"] = np.where(bbl_ok, "BBL" + ins["bbl10"],
                           np.where(bin_ok, "BIN" + bin_s,
                                    "PT" + ins["lat"].round(5).astype(str) + "," + ins["lon"].round(5).astype(str)))
    checks["inspection_property_key_kind"] = ins["prop"].str[:3].value_counts().to_dict()
    init = ins[ins["inspection_type"].fillna("").str.strip().str.lower() == "initial"].copy()
    init["rat"] = init["result"].fillna("").str.strip().str.lower().isin(RAT_RESULTS)
    init["month"] = init["date"].dt.to_period("M")
    for anchor in (6, 1):
        init["q"] = R.quarter_start(init["month"].reset_index(drop=True), anchor).values
        complete = init[(init["q"] + 3).dt.start_time <= end]
        first = complete.sort_values(["date", "result", "job_id"], kind="mergesort").drop_duplicates(["prop", "q"])
        g = first.groupby(["district", "q"]).agg(n=("rat", "size"), y=("rat", "sum"))
        qs = pd.PeriodIndex(sorted(first["q"].unique()), freq="M")
        g = g.reindex(pd.MultiIndex.from_product([names, qs], names=["district", "q"]), fill_value=0)
        g = g.reset_index().rename(columns={"q": "period"})
        g.to_csv(DER / f"o2_quarterly_a{anchor}{sfx}.csv.gz", index=False)
        if anchor == 6 and not s3:
            # Secondary (plan section 4): only properties that also had an initial inspection in the
            # primary pre-period (pilot quarters June 2022 to August 2024).
            pre_q = pd.period_range("2022-06", "2024-06", freq="M")[::3]
            pre_props = set(first.loc[first["q"].isin(pre_q), "prop"])
            fp = first[first["prop"].isin(pre_props)]
            g2 = fp.groupby(["district", "q"]).agg(n=("rat", "size"), y=("rat", "sum"))
            g2 = g2.reindex(pd.MultiIndex.from_product([names, qs], names=["district", "q"]), fill_value=0)
            g2.reset_index().rename(columns={"q": "period"}).to_csv(
                DER / "o2_quarterly_a6_preinspected.csv.gz", index=False)
            checks["o2_preinspected_properties"] = len(pre_props)

    if s3:
        return
    pd.concat(unplaced, axis=1).to_csv(DER / "rows_unplaced.csv")
    (OUT / "data_checks.json").write_text(json.dumps(checks, indent=2, default=str))
    print(json.dumps({k: v for k, v in checks.items() if not isinstance(v, dict)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--s3", action="store_true")
    date_range = parser.add_mutually_exclusive_group()
    date_range.add_argument("--through", default=R.PUBLIC_THROUGH,
                            help="last included month-end date (YYYY-MM-DD, default: %(default)s)")
    date_range.add_argument("--uncapped", action="store_true", help="use the full input window for the unlocked expansion")
    args = parser.parse_args()
    main(s3=args.s3, through=None if args.uncapped else args.through)

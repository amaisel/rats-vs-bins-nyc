"""Exploratory maps of rat signals by 2020 NTA, 2018 onward (plan section 9). Not for publishing.

Inspections: first initial inspection per property per year; share with rat activity, shrunk
toward the borough-year rate (empirical-Bayes beta-binomial, method of moments); NTA-years with
fewer than 30 inspected properties are hatched.
311: deduplicated rat sightings per 1,000 residential units (PLUTO) -- see docs/deviations.md
(2020 Census NTA population was not available from an allowed source).
Change maps: 2018-2019 vs 2024-2025, log ratio, highlighted only if Benjamini-Hochberg at 10% FDR.
Both input series end on September 30, 2026 to preserve expansion-study blinding.
Outputs: outputs/maps/drafts/*.png and outputs/maps/nta_*.csv
"""
from __future__ import annotations

import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import PatchCollection  # noqa: E402
from matplotlib.patches import Polygon as MPoly  # noqa: E402
from shapely.geometry import shape  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_panels as B  # noqa: E402
import ratlib as R  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "outputs/maps"
YEARS = list(range(2018, 2027))
MAP_END = pd.Timestamp(R.PUBLIC_THROUGH) + pd.Timedelta(days=1)
YEAR_LABELS = {2020: "2020 (COVID)", 2026: "2026 (Jan–Sep)"}
EARLY, LATE = (2018, 2019), (2024, 2025)
MIN_N = 30
RNG = np.random.default_rng(20261222)


def load_ntas() -> tuple[list[str], list, pd.DataFrame]:
    gj = json.loads((RAW / "nta2020.geojson").read_text())
    names, geoms, meta = [], [], []
    for f in gj["features"]:
        p = {k.lower(): v for k, v in f["properties"].items()}
        if str(p.get("ntatype")) != "0":  # parks, cemeteries, airports, etc.
            continue
        names.append(p["nta2020"])
        geoms.append(shape(f["geometry"]))
        meta.append({"nta": p["nta2020"], "name": p["ntaname"], "boro": p["boroname"]})
    return names, geoms, pd.DataFrame(meta).set_index("nta")


def bh(p: np.ndarray, q: float = 0.10) -> np.ndarray:
    p = np.asarray(p, float)
    ok = ~np.isnan(p)
    out = np.zeros(len(p), bool)
    ps = p[ok]
    order = np.argsort(ps)
    m = len(ps)
    thresh = q * np.arange(1, m + 1) / m
    passed = ps[order] <= thresh
    k = np.max(np.nonzero(passed)[0]) + 1 if passed.any() else 0
    sel = np.zeros(m, bool)
    sel[order[:k]] = True
    out[np.flatnonzero(ok)] = sel
    return out


def eb_prior(y: np.ndarray, n: np.ndarray) -> tuple[float, float]:
    """Method-of-moments beta prior from binomial counts (Kleinman-style weighting by n)."""
    keep = n > 0
    y, n = y[keep], n[keep]
    if len(n) < 3:
        m = y.sum() / max(n.sum(), 1)
        return m * 50, (1 - m) * 50
    p = y / n
    m = y.sum() / n.sum()
    s2 = np.sum(n * (p - m) ** 2) / np.sum(n)
    # between-area variance = observed minus expected binomial part
    v = max(s2 - m * (1 - m) * np.mean(1 / n), 1e-6)
    k = max(m * (1 - m) / v - 1, 1.0)
    return m * k, (1 - m) * k


def draw(ax, geoms, values, cmap, norm, hatched=None, highlight=None, title=""):
    patches, cols = [], []
    for i, g in enumerate(geoms):
        polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for pg in polys:
            patches.append(MPoly(np.asarray(pg.exterior.coords), closed=True))
            cols.append(i)
    v = np.asarray(values, float)[cols]
    pc = PatchCollection(patches, cmap=cmap, norm=norm, edgecolor="white", linewidths=0.2)
    pc.set_array(np.ma.masked_invalid(v))
    ax.add_collection(pc)
    if hatched is not None:
        hp = [patches[j] for j, i in enumerate(cols) if hatched[i]]
        ax.add_collection(PatchCollection([MPoly(p.get_xy(), closed=True) for p in hp], facecolor="#dddddd",
                                          edgecolor="#999999", hatch="////", linewidths=0.2))
    if highlight is not None:
        hp = [patches[j] for j, i in enumerate(cols) if highlight[i]]
        ax.add_collection(PatchCollection([MPoly(p.get_xy(), closed=True) for p in hp], facecolor="none",
                                          edgecolor="black", linewidths=0.8))
    ax.set_xlim(-74.26, -73.69)
    ax.set_ylim(40.49, 40.92)
    ax.set_aspect(1 / np.cos(np.radians(40.7)))
    ax.set_axis_off()
    ax.set_title(title, fontsize=9)
    return pc


def sighting_counts(sr: pd.DataFrame, names: list[str], geoms: list) -> pd.DataFrame:
    """Count distinct reporting locations per day within each NTA, by calendar year."""
    sr = sr.drop_duplicates("unique_key")
    sr = sr[sr["descriptor"].fillna("").str.strip().str.lower() == "rat sighting"].copy()
    sr["created"] = pd.to_datetime(sr["created_date"], errors="coerce")
    sr = sr[sr["created"].dt.year.isin(YEARS) & (sr["created"] < MAP_END)]
    sr["nta"] = B.assign(sr["latitude"], sr["longitude"], names, geoms)
    sr = sr[sr["nta"].notna()].copy()
    sr["loc"] = [R.location_key(a, la, lo) for a, la, lo in zip(sr["incident_address"], sr["latitude"], sr["longitude"])]
    sr = sr[sr["loc"] != ""].copy()
    sr["day"] = sr["created"].dt.date
    sr = sr.drop_duplicates(["nta", "loc", "day"])
    c311 = sr.groupby(["nta", sr["created"].dt.year]).size().unstack(fill_value=0).reindex(names, fill_value=0)
    return c311.reindex(columns=YEARS, fill_value=0)


def main() -> None:
    (OUT / "drafts").mkdir(parents=True, exist_ok=True)
    names, geoms, meta = load_ntas()
    notes: dict = {"n_ntas": len(names)}

    # ---------------- residential units per NTA (PLUTO)
    pl = B.read("pluto.csv")
    pl["nta"] = B.assign(pl["latitude"], pl["longitude"], names, geoms)
    units = pd.to_numeric(pl["unitsres"], errors="coerce").fillna(0).groupby(pl["nta"]).sum()
    units = units.reindex(names).fillna(0)

    # ---------------- 311 rat sightings, dedup per location-day
    c311 = sighting_counts(B.read("sr311_rodent.csv"), names, geoms)
    rate311 = c311.div(units.replace(0, np.nan), axis=0) * 1000
    rate311.to_csv(OUT / "nta_311_rate_per_1000_units.csv")

    # quasi-Poisson overdispersion for the change test (NTA x year around NTA mean x year factor)
    sub = c311[list(EARLY) + list(LATE)]
    exp_ = np.outer(sub.mean(axis=1), sub.sum() / sub.sum().mean())
    m = exp_ > 0
    phi = float(np.sum((sub.values[m] - exp_[m]) ** 2 / exp_[m]) / max(m.sum() - sub.shape[0] - sub.shape[1] + 1, 1))
    a = c311[list(EARLY)].sum(axis=1).astype(float)
    b = c311[list(LATE)].sum(axis=1).astype(float)
    lr311 = np.log((b + 0.5) / (a + 0.5))
    se = np.sqrt(phi * (1 / (a + 0.5) + 1 / (b + 0.5)))
    from scipy.stats import norm
    p311 = 2 * norm.sf(np.abs(lr311 / se))
    p311[(a + b) < 10] = np.nan
    hl311 = bh(p311)
    notes["311_overdispersion_phi"] = phi
    notes["311_highlights"] = int(hl311.sum())
    notes["311_expected_false_highlights_at_most"] = round(0.10 * hl311.sum(), 1)

    # ---------------- inspections
    ins = B.read("inspections.csv").drop_duplicates()
    ins = ins[ins["inspection_type"].fillna("").str.strip().str.lower() == "initial"].copy()
    ins["date"] = pd.to_datetime(ins["inspection_date"], errors="coerce")
    ins = ins[ins["date"].dt.year.isin(YEARS) & (ins["date"] < MAP_END)]
    ins["nta"] = B.assign(ins["latitude"], ins["longitude"], names, geoms)
    ins = ins[ins["nta"].notna()].copy()
    bbl = pd.to_numeric(ins["bbl"], errors="coerce").astype("Int64").astype(str)
    ins["prop"] = np.where(bbl.str.fullmatch(r"[1-5]\d{9}"), bbl,
                           pd.to_numeric(ins["latitude"]).round(5).astype(str) + "," +
                           pd.to_numeric(ins["longitude"]).round(5).astype(str))
    ins["year"] = ins["date"].dt.year
    ins["rat"] = ins["result"].fillna("").str.strip().str.lower().isin(B.RAT_RESULTS)
    first = ins.sort_values(["date", "result", "job_id"], kind="mergesort").drop_duplicates(["prop", "year"])
    g = first.groupby(["nta", "year"])["rat"].agg(["size", "sum"])
    n = g["size"].unstack(fill_value=0).reindex(index=names, columns=YEARS, fill_value=0)
    y = g["sum"].unstack(fill_value=0).reindex(index=names, columns=YEARS, fill_value=0)
    boro = meta.loc[names, "boro"].values
    shrunk = pd.DataFrame(np.nan, index=names, columns=YEARS)
    for yr in YEARS:
        for bo in np.unique(boro):
            idx = boro == bo
            al, be = eb_prior(y.loc[idx, yr].values, n.loc[idx, yr].values)
            shrunk.loc[idx, yr] = (y.loc[idx, yr] + al) / (n.loc[idx, yr] + al + be)
    shrunk.to_csv(OUT / "nta_inspection_share_shrunk.csv")
    n.to_csv(OUT / "nta_inspected_properties.csv")
    # change via posterior simulation, periods pooled.
    # Added after the first run (deviation 8): inspections arrive in sweeps, so counts are more
    # variable than binomial. Estimate a dispersion factor phi from year-to-year variation within
    # each period and shrink effective counts by it; also show change relative to the borough.
    chi, df_ = 0.0, 0
    for yrs in (EARLY, LATE):
        nn, yy = n[list(yrs)], y[list(yrs)]
        ok = (nn >= MIN_N).all(axis=1)
        pp = yy[ok].sum(axis=1) / nn[ok].sum(axis=1)
        e = nn[ok].mul(pp, axis=0)
        v = nn[ok].mul(pp * (1 - pp), axis=0)
        m = v > 0
        chi += float((((yy[ok] - e) ** 2 / v)[m]).sum().sum())
        df_ += int(m.sum().sum()) - int(ok.sum())
    phi_ins = max(chi / max(df_, 1), 1.0)
    notes["inspection_overdispersion_phi"] = phi_ins
    nA, yA = n[list(EARLY)].sum(axis=1) / phi_ins, y[list(EARLY)].sum(axis=1) / phi_ins
    nB, yB = n[list(LATE)].sum(axis=1) / phi_ins, y[list(LATE)].sum(axis=1) / phi_ins
    nA_raw, nB_raw = n[list(EARLY)].sum(axis=1), n[list(LATE)].sum(axis=1)
    lr_ins = np.full(len(names), np.nan)
    p_ins = np.full(len(names), np.nan)
    for bo in np.unique(boro):
        idx = np.flatnonzero(boro == bo)
        aA, bA = eb_prior(yA.values[idx], nA.values[idx])
        aB, bB = eb_prior(yB.values[idx], nB.values[idx])
        for i in idx:
            if nA_raw.iloc[i] < MIN_N or nB_raw.iloc[i] < MIN_N:
                continue
            dA = RNG.beta(aA + yA.iloc[i], bA + nA.iloc[i] - yA.iloc[i], 4000)
            dB = RNG.beta(aB + yB.iloc[i], bB + nB.iloc[i] - yB.iloc[i], 4000)
            d = np.log(dB / dA)
            lr_ins[i] = float(np.median(d))
            p_ins[i] = 2 * min((d > 0).mean(), (d < 0).mean())
    hl_ins = bh(p_ins)
    # relative to borough: subtract the borough's pooled log ratio (descriptive, labelled addition)
    bo_lr = {}
    for bo in np.unique(boro):
        idx = boro == bo
        bo_lr[bo] = float(np.log((y.loc[idx, list(LATE)].values.sum() / n.loc[idx, list(LATE)].values.sum()) /
                                 (y.loc[idx, list(EARLY)].values.sum() / n.loc[idx, list(EARLY)].values.sum())))
    lr_ins_rel = lr_ins - np.array([bo_lr[b] for b in boro])
    notes["inspection_borough_log_ratio"] = bo_lr
    notes["inspection_highlights"] = int(hl_ins.sum())
    notes["inspection_expected_false_highlights_at_most"] = round(0.10 * hl_ins.sum(), 1)
    notes["inspection_ntas_with_enough_data_for_change"] = int((~np.isnan(p_ins)).sum())

    pd.DataFrame({"name": meta.loc[names, "name"].values, "boro": boro, "units": units.values,
                  "rat311_2018_19": a.values, "rat311_2024_25": b.values, "log_ratio_311": lr311,
                  "p_311": p311, "bh10_311": hl311, "insp_n_2018_19": nA_raw.values, "insp_n_2024_25": nB_raw.values,
                  "log_ratio_inspection_minus_borough": lr_ins_rel,
                  "log_ratio_inspection": lr_ins, "p_inspection": p_ins, "bh10_inspection": hl_ins},
                 index=names).to_csv(OUT / "nta_change_2018_19_vs_2024_25.csv")

    # ---------------- figures
    from matplotlib.colors import LogNorm, Normalize, TwoSlopeNorm
    fig, axes = plt.subplots(3, 3, figsize=(13, 13))
    norm1 = Normalize(0, float(np.nanpercentile(shrunk.values, 98)))
    for ax, yr in zip(axes.flat, YEARS):
        pc = draw(ax, geoms, shrunk[yr].values, "magma_r", norm1, hatched=(n[yr] < MIN_N).values,
                  title=YEAR_LABELS.get(yr, str(yr)))
    fig.colorbar(pc, ax=axes, shrink=0.5, label="Share of inspected properties with active rat signs (shrunk)")
    fig.suptitle("Initial inspections: first per property per year. Hatched: fewer than 30 properties.\n"
                 "Rat Mitigation Zone sweeps make rates not fully comparable across areas and years. DRAFT")
    fig.savefig(OUT / "drafts/inspections_by_year.png", dpi=110)
    plt.close(fig)

    fig, axes = plt.subplots(3, 3, figsize=(13, 13))
    vals = rate311.values[np.isfinite(rate311.values) & (rate311.values > 0)]
    norm2 = LogNorm(float(np.percentile(vals, 2)), float(np.percentile(vals, 98)))
    for ax, yr in zip(axes.flat, YEARS):
        pc = draw(ax, geoms, rate311[yr].clip(lower=norm2.vmin).values, "viridis_r", norm2,
                  hatched=(units < 200).values,
                  title=YEAR_LABELS.get(yr, str(yr)))
    fig.colorbar(pc, ax=axes, shrink=0.5, label="Rat sightings to 311 per 1,000 homes (deduplicated)")
    fig.suptitle("311 rat sightings by neighbourhood. Hatched: fewer than 200 homes. DRAFT")
    fig.savefig(OUT / "drafts/rat311_by_year.png", dpi=110)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(20, 7))
    nrm = TwoSlopeNorm(0, -1, 1)
    draw(axes[0], geoms, np.clip(lr311, -1, 1), "RdBu_r", nrm, highlight=hl311,
         title=f"311 rat sightings, 2024-25 vs 2018-19 (log ratio)\noutlined: {hl311.sum()} pass FDR 10%")
    draw(axes[1], geoms, np.clip(lr_ins, -1, 1), "RdBu_r", nrm, hatched=np.isnan(lr_ins), highlight=hl_ins,
         title=f"Inspection rat-activity share, 2024-25 vs 2018-19 (log ratio)\noutlined: {hl_ins.sum()} pass FDR 10%;"
               " mostly the citywide rise")
    draw(axes[2], geoms, np.clip(lr_ins_rel, -1, 1), "RdBu_r", nrm, hatched=np.isnan(lr_ins_rel),
         title="Inspection share change minus its borough's change\n(added; descriptive, no test)")
    fig.suptitle("Red = more rat signal, blue = less. Citywide, the inspection failure share rose from about 10% "
                 "to about 20%, which may reflect how inspections are targeted. DRAFT, not for publishing")
    fig.savefig(OUT / "drafts/change_2018_19_vs_2024_25.png", dpi=110)
    plt.close(fig)
    (OUT / "map_notes.json").write_text(json.dumps(notes, indent=2))
    print(json.dumps(notes, indent=2))


if __name__ == "__main__":
    main()

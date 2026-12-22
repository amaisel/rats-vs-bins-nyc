"""Independent recompute of deviation 11: O2 restricted to properties with an initial inspection
in the primary pre-period quarters (Jun 2022 - Aug 2024). Panel construction copied from the earlier
reviewer's panels.py (inspection part); estimator/matching from rv_lib-style code. No project scripts used."""
import json, numpy as np, pandas as pd, shapely, statsmodels.api as sm
from shapely.geometry import shape

R = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/"; RAW = R + "data/raw/"
BORO = {1: "MN", 2: "BX", 3: "BK", 4: "QN", 5: "SI"}
gj = json.load(open(RAW + "community_districts.geojson"))
dist = []
for f in gj["features"]:
    c = int(float(f["properties"]["boro_cd"]))
    if c % 100 <= 18:
        dist.append((f"{BORO[c // 100]}{c % 100:02d}", shape(f["geometry"])))

def pip(lat, lon):
    lat = pd.to_numeric(lat, errors="coerce").to_numpy(float); lon = pd.to_numeric(lon, errors="coerce").to_numpy(float)
    out = np.array([None] * len(lat), dtype=object); ok = np.isfinite(lat) & np.isfinite(lon)
    for name, g in dist:
        shapely.prepare(g); hit = np.zeros(len(lat), bool)
        hit[ok] = shapely.contains_xy(g, lon[ok], lat[ok]); out[hit & (out == None)] = name  # noqa
    return out

ins = pd.read_csv(RAW + "inspections.csv.gz", dtype=str).drop_duplicates()
ins = ins[ins.inspection_type.str.strip() == "Initial"].copy()
ins["t"] = pd.to_datetime(ins.inspection_date, errors="coerce"); ins = ins[ins.t.notna()]
pl = pd.read_csv(RAW + "pluto.csv.gz", dtype=str, usecols=["bbl", "latitude", "longitude"])
pl["b"] = pd.to_numeric(pl.bbl, errors="coerce").dropna().astype("int64").astype(str)
pl = pl.dropna(subset=["b"]).drop_duplicates("b").set_index("b")
ins["b"] = pd.to_numeric(ins.bbl, errors="coerce").astype("Int64").astype(str)
lat = pd.to_numeric(ins.latitude, errors="coerce"); lon = pd.to_numeric(ins.longitude, errors="coerce")
m = lat.isna() | lon.isna() | (lat == 0)
lat[m] = pd.to_numeric(ins.b[m].map(pl.latitude), errors="coerce"); lon[m] = pd.to_numeric(ins.b[m].map(pl.longitude), errors="coerce")
ins["district"] = pip(lat, lon); ins = ins[ins.district.notna()].copy()
good = ins.b.str.fullmatch(r"[1-5]\d{9}") & ~ins.b.str[1:].str.fullmatch(r"0+")
ins["prop"] = np.where(good, ins.b, "X" + ins.bin.fillna("") + lat[ins.index].round(5).astype(str) + lon[ins.index].round(5).astype(str))
ins["rat"] = ins.result.str.strip().isin(["Failed for Rat Activity", "Failed for Rat Activity and Other Reason"])
mo = ins.t.dt.month
qm = mo - ((mo - 6) % 3); qy = ins.t.dt.year - (mo < 3).astype(int); qm = qm.where(qm > 0, qm + 12)
ins["q"] = qy.astype(str) + "-" + qm.astype(int).map("{:02d}".format)
first = ins.sort_values(["t", "rat"]).drop_duplicates(["prop", "q"])

Q = lambda a, b: [str(p) for p in pd.period_range(a, b, freq="M")[::3]]
PREQ, POSTQ = Q("2022-06", "2024-06"), Q("2025-06", "2026-03")
ADJ = {"MN09", "MN07", "MN10", "MN12"}

def panel(fr):
    return fr.groupby(["district", "q"]).agg(n=("rat", "size"), y=("rat", "sum")).reset_index().rename(columns={"q": "per"})

pre_props = set(first.loc[first.q.isin(PREQ), "prop"])
pre_props_bbl = {p for p in pre_props if not p.startswith("X")}
print("pre-period properties (all ids):", len(pre_props), " BBL-keyed only:", len(pre_props_bbl))
full = panel(first); sub = panel(first[first.prop.isin(pre_props)])

def match(W, tgt, donors, pre, k=10):
    x = W.loc[pre, [tgt] + donors]; lx = np.log(x.clip(lower=0.01)); lx = lx - lx.mean()
    r = np.sqrt(((lx[donors].sub(lx[tgt], axis=0)) ** 2).mean())
    return list(r.sort_values(kind="stable").index[:k])

def did(long, tgt, ctrl, pre, post):
    d = long[long.district.isin([tgt] + ctrl) & long.per.isin(pre + post)].copy()
    X = pd.concat([pd.get_dummies(d.district, drop_first=True, dtype=float), pd.get_dummies(d.per, drop_first=True, dtype=float)], axis=1)
    X["T"] = ((d.district == tgt) & d.per.isin(post)).astype(float); X = sm.add_constant(X)
    f = sm.GLM(np.column_stack([d.y, d.n - d.y]), X, family=sm.families.Binomial()).fit()
    return f.params["T"], f.bse["T"]

pj = json.load(open(R + "outputs/results.json"))["O2_secondary_preinspected_properties"]
for name, o2, match_on in [("restricted (match on restricted pre)", sub, sub), ("restricted (match on full pre)", sub, full)]:
    Wn = match_on.pivot(index="per", columns="district", values="n").fillna(0)
    Ws = match_on.pivot(index="per", columns="district", values="y") / Wn.where(Wn > 0)
    mn = Wn.loc[PREQ].min(); P = sorted(d for d in Wn.columns if d not in ADJ and mn[d] >= 30)
    ms = match(Ws, "MN09", P, PREQ)
    b, se = did(o2, "MN09", ms, PREQ, POSTQ)
    pls = {p: did(o2, p, match(Ws, p, [d for d in P if d != p], PREQ), PREQ, POSTQ)[0] for p in P}
    pb = np.array(list(pls.values())); q05, q95 = np.quantile(pb, [.05, .95])
    p = (1 + (pb <= b).sum()) / (len(pb) + 1)
    print(f"\n== {name}: pool {len(P)} matched {ms} same as claimed: {set(ms) == set(pj['matched'])}")
    print(f"beta {b:.4f} effect {np.exp(b)-1:.4f} se {se:.4f} placebos {len(pb)} p {p:.4f} range90 {np.exp(b-q95)-1:.4f} {np.exp(b-q05)-1:.4f}")
    diffs = {k: pls[k] - pj["placebo_betas"].get(k, np.nan) for k in pls}
    print("max |placebo beta diff| vs project:", np.nanmax(np.abs(list(diffs.values()))), " keys equal:", set(pls) == set(pj["placebo_betas"]))
    print("placebo q05 q95", q05, q95, " extremes", sorted(pls.items(), key=lambda kv: kv[1])[:2], sorted(pls.items(), key=lambda kv: kv[1])[-2:])
x = sub[(sub.district == "MN09")]
xp = x[x.per.isin(POSTQ)]; xr = x[x.per.isin(PREQ)]
print("\nMN09 post n y:", xp.n.sum(), xp.y.sum(), " share", xp.y.sum() / xp.n.sum(), " pre n y", xr.n.sum(), xr.y.sum())
f = full[(full.district == "MN09") & full.per.isin(POSTQ)]
print("MN09 post full-panel n y:", f.n.sum(), f.y.sum())
print("pre panel identical full vs restricted:", full[full.per.isin(PREQ)].sort_values(["district","per"]).reset_index(drop=True).equals(sub[sub.per.isin(PREQ)].sort_values(["district","per"]).reset_index(drop=True)))

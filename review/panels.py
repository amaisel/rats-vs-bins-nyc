"""Independent reviewer rebuild of O1 / O2 panels from data/raw (does not import project code)."""
import json, re, sys
import numpy as np, pandas as pd, shapely
from shapely.geometry import shape

RAW = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/" + "data/raw/"
OUT = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/" + "review/"
BORO = {1: "MN", 2: "BX", 3: "BK", 4: "QN", 5: "SI"}

gj = json.load(open(RAW + "community_districts.geojson"))
dist = []
for f in gj["features"]:
    c = int(float(f["properties"]["boro_cd"]))
    if c % 100 <= 18:
        dist.append((f"{BORO[c // 100]}{c % 100:02d}", shape(f["geometry"])))
print("districts", len(dist))

def pip(lat, lon):
    lat = pd.to_numeric(lat, errors="coerce").to_numpy(float)
    lon = pd.to_numeric(lon, errors="coerce").to_numpy(float)
    out = np.array([None] * len(lat), dtype=object)
    ok = np.isfinite(lat) & np.isfinite(lon)
    for name, g in dist:
        shapely.prepare(g)
        hit = np.zeros(len(lat), bool)
        hit[ok] = shapely.contains_xy(g, lon[ok], lat[ok])
        out[hit & (out == None)] = name  # noqa
    return out

SUB = {"STREET": "ST", "AVENUE": "AVE", "PLACE": "PL", "BOULEVARD": "BLVD",
       "WEST": "W", "EAST": "E", "NORTH": "N", "SOUTH": "S"}
def norm(a):
    if not isinstance(a, str):
        return ""
    s = re.sub(r"[^A-Z0-9 ]", "", a.upper())  # punctuation deleted (reviewer choice)
    t = s.split()
    t = [SUB.get(w, w) for w in t]
    if t and t[0].isdigit():
        t[0] = t[0].lstrip("0") or "0"
    return " ".join(t)

# ---------------- 311
sr = pd.read_csv(RAW + "sr311_rodent.csv.gz", dtype=str)
print("311 rows", len(sr), "dupe keys", sr.unique_key.duplicated().sum())
sr = sr.drop_duplicates("unique_key")
sr["t"] = pd.to_datetime(sr.created_date)
sr["district"] = pip(sr.latitude, sr.longitude)
sr["month"] = sr.t.dt.to_period("M")
sr["day"] = sr.t.dt.strftime("%Y-%m-%d")
a = sr.incident_address.map(norm)
la = pd.to_numeric(sr.latitude, errors="coerce").round(4)
lo = pd.to_numeric(sr.longitude, errors="coerce").round(4)
sr["loc"] = np.where(a != "", "A" + a, "P" + la.astype(str) + "," + lo.astype(str))
rat = sr[(sr.descriptor.str.strip() == "Rat Sighting") & sr.district.notna()]
print("rat rows with no addr and no coords (placed):", ((a[rat.index] == "") & la[rat.index].isna()).sum())
raw = rat.groupby(["district", "month"]).size().rename("raw")
ded = rat.drop_duplicates(["loc", "day"]).groupby(["district", "month"]).size().rename("dedup")
mouse = sr[(sr.descriptor.str.strip() == "Mouse Sighting") & sr.district.notna()].drop_duplicates(["loc", "day"]).groupby(["district", "month"]).size().rename("mouse")
months = pd.period_range("2015-01", "2026-12", freq="M")
idx = pd.MultiIndex.from_product([[d for d, _ in dist], months], names=["district", "month"])
o1 = pd.concat([raw, ded, mouse], axis=1).reindex(idx).fillna(0).astype(int).reset_index()
o1.to_csv(OUT + "rv_o1.csv", index=False)

# channel mix check: MN09 vs city
sr["year"] = sr.t.dt.year
ch = sr[sr.descriptor.str.strip() == "Rat Sighting"].assign(mn09=lambda d: d.district == "MN09")
print(ch[ch.year >= 2022].groupby(["mn09", "year"]).open_data_channel_type.value_counts(normalize=True).round(3).unstack())

# ---------------- inspections
ins = pd.read_csv(RAW + "inspections.csv.gz", dtype=str)
n0 = len(ins); ins = ins.drop_duplicates(); print("insp exact dupes", n0 - len(ins))
ins = ins[ins.inspection_type.str.strip() == "Initial"].copy()
ins["t"] = pd.to_datetime(ins.inspection_date, errors="coerce")
ins = ins[ins.t.notna()]
pl = pd.read_csv(RAW + "pluto.csv.gz", dtype=str, usecols=["bbl", "latitude", "longitude"])
pl["b"] = pd.to_numeric(pl.bbl, errors="coerce").dropna().astype("int64").astype(str)
pl = pl.dropna(subset=["b"]).drop_duplicates("b").set_index("b")
ins["b"] = pd.to_numeric(ins.bbl, errors="coerce").astype("Int64").astype(str)
lat = pd.to_numeric(ins.latitude, errors="coerce"); lon = pd.to_numeric(ins.longitude, errors="coerce")
m = lat.isna() | lon.isna() | (lat == 0)
lat[m] = pd.to_numeric(ins.b[m].map(pl.latitude), errors="coerce")
lon[m] = pd.to_numeric(ins.b[m].map(pl.longitude), errors="coerce")
ins["district"] = pip(lat, lon)
ins = ins[ins.district.notna()].copy()
good_bbl = ins.b.str.fullmatch(r"[1-5]\d{9}") & ~ins.b.str[1:].str.fullmatch(r"0+")
ins["prop"] = np.where(good_bbl, ins.b, "X" + ins.bin.fillna("") + lat[ins.index].round(5).astype(str) + lon[ins.index].round(5).astype(str))
ins["rat"] = ins.result.str.strip().isin(["Failed for Rat Activity", "Failed for Rat Activity and Other Reason"])
mo = ins.t.dt.month
qs_month = mo - ((mo - 6) % 3)      # 6,9,12,3 (Dec->12, Jan->12 of prev yr, Feb->12 prev)
qs_year = ins.t.dt.year - (mo < 3).astype(int)  # Jan/Feb belong to previous Dec quarter
qs_month = qs_month.where(qs_month > 0, qs_month + 12)
ins["q"] = qs_year.astype(str) + "-" + qs_month.astype(int).map("{:02d}".format)
first = ins.sort_values(["t", "rat"]).drop_duplicates(["prop", "q"])
o2 = first.groupby(["district", "q"]).agg(n=("rat", "size"), y=("rat", "sum")).reset_index()
o2.to_csv(OUT + "rv_o2.csv", index=False)
print(o2[o2.district == "MN09"].tail(20))

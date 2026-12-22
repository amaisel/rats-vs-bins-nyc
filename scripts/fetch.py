"""Download the raw inputs from NYC Open Data (Socrata). No API key needed.

Usage:  python scripts/fetch.py [--out data/raw] [--since 2015-01-01]

Writes CSV / GeoJSON files plus data/raw/MANIFEST.json (download time, row counts,
queries). Pages through results with $order=:id so pages are stable.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import datetime as dt
import io
import json
import pathlib
import sys
import time

import requests

BASE = "https://data.cityofnewyork.us"
PAGE = 50_000

# Dataset ids. The boundary ids should be checked on first run; if one is wrong,
# fix it here and record the change in docs/deviations.md.
SR311 = "erm2-nwe9"          # 311 Service Requests from 2020 to Present
SR311_OLD = "76ig-c548"      # 311 Service Requests from 2010 to 2019 (split Dec 2025)
INSPECT = "p937-wjvj"        # DOHMH Rodent Inspection
CD_BOUNDS = "5crt-au7u"      # Community Districts (NYC Planning), field boro_cd
NTA2020 = "9nt8-h7nd"        # 2020 Neighborhood Tabulation Areas - verify
CENTERLINE = "inkn-q76z"     # NYC Street Centerline (CSCL) - verify; optional
PLUTO = "64uk-42ks"          # Primary Land Use Tax Lot Output - verify
# Still to add on first run (record ids in docs/deviations.md): DOHMH 2017 Rat
# Mitigation Zone boundaries (plan S5). 2020 Census population by NTA: look up the NYC Planning table on first run and
# record its id and URL in docs/deviations.md (plan section 3, item 4).


def get(url: str, params: dict[str, str], tries: int = 5) -> requests.Response:
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=300)
            if r.status_code == 200:
                return r
            if 400 <= r.status_code < 500 and r.status_code != 429:
                raise RuntimeError(f"HTTP {r.status_code} for {url} {params}: {r.text[:500]}")
            print(f"HTTP {r.status_code} for {url}: {r.text[:200]}", file=sys.stderr)
        except requests.RequestException as e:  # network blip
            print(f"error {e!r}", file=sys.stderr)
        time.sleep(2 ** i * 5)
    raise RuntimeError(f"failed after {tries} tries: {url} {params}")


def rows_updated_at(dataset: str) -> str | None:
    r = get(f"{BASE}/api/views/{dataset}.json", {})
    t = r.json().get("rowsUpdatedAt")
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat() if t else None


def row_count(dataset: str, where: str) -> int:
    r = get(f"{BASE}/resource/{dataset}.json", {"$select": "count(*) AS n", "$where": where})
    return int(r.json()[0]["n"])


def paged_csv(dataset: str, params: dict[str, str], out: pathlib.Path, order: str = ":id",
              append: bool = False) -> int:
    url = f"{BASE}/resource/{dataset}.csv"
    header = None
    if append:
        with out.open() as fh0:
            header = next(csv.reader(fh0), None)
        if header is None:
            raise RuntimeError(f"{out} has no header; the first download returned nothing")
    n, offset = 0, 0
    header_written = append
    with out.open("a" if append else "w", newline="") as fh:
        w = csv.writer(fh)
        while True:
            p = dict(params, **{"$limit": str(PAGE), "$offset": str(offset), "$order": order})
            rows = list(csv.reader(io.StringIO(get(url, p).text)))
            if not rows:
                break
            if not header_written:
                w.writerow(rows[0])
                header_written = True
            elif append and offset == 0 and rows[0] != header:
                raise RuntimeError(f"column mismatch: {rows[0]} vs {header}")
            if len(rows) == 1:
                break
            w.writerows(rows[1:])
            n += len(rows) - 1
            offset += PAGE
            print(f"{dataset}: {n} rows", file=sys.stderr)
            if len(rows) - 1 < PAGE:
                break
    return n


def _fetch_rodent(out: pathlib.Path, since: str, manifest: dict) -> None:
    sr_fields = ("unique_key,created_date,complaint_type,descriptor,incident_address,incident_zip,"
                 "community_board,borough,latitude,longitude,status,resolution_description,"
                 "open_data_channel_type")
    q = {"$select": sr_fields, "$where": f"complaint_type='Rodent' AND created_date >= {since}"}
    f = out / "sr311_rodent.csv"
    before = {d: rows_updated_at(d) for d in (SR311_OLD, SR311)}
    count_before = {d: row_count(d, q["$where"]) for d in (SR311_OLD, SR311)}
    n_old = paged_csv(SR311_OLD, q, f)
    n_new = paged_csv(SR311, q, f, append=True)
    manifest["files"]["sr311_rodent.csv"] = {
        "server_count_before": count_before,
        "server_count_after": {d: row_count(d, q["$where"]) for d in (SR311_OLD, SR311)},
        "datasets": {SR311_OLD: {"rows": n_old, "rowsUpdatedAt": rows_updated_at(SR311_OLD)},
                     SR311: {"rows": n_new, "rowsUpdatedAt": rows_updated_at(SR311)}},
        "rowsUpdatedAt_before": before, "query": q}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--since", default="2015-01-01")
    ap.add_argument("--skip-rodent", action="store_true", help="reuse an existing sr311_rodent.csv")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    since = f"'{a.since}T00:00:00'"
    manifest: dict = {"downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(), "files": {}}

    ap_skip = a.skip_rodent
    if ap_skip and (out / "sr311_rodent.csv").exists():
        manifest["files"]["sr311_rodent.csv"] = {
            "note": "downloaded at the start of an earlier run of this script, which failed later",
            "server_count_now": {d: row_count(d, f"complaint_type='Rodent' AND created_date >= {since}")
                                 for d in (SR311_OLD, SR311)},
            "rowsUpdatedAt_now": {d: rows_updated_at(d) for d in (SR311_OLD, SR311)}}
    else:
        _fetch_rodent(out, since, manifest)

    # Negative controls are used only in the real design (pre-period from June 2022), so they come
    # from the 2020-present dataset only, one request per year (whole-period grouped queries time out).
    f = out / "sr311_negcontrols.csv"
    total, first = 0, True
    for yr in range(2021, dt.date.today().year + 1):
        q = {
            "$select": "community_board, date_trunc_ym(created_date) AS month, complaint_type, count(*) AS n",
            "$where": (f"complaint_type in('Noise - Residential','HEAT/HOT WATER') AND "
                       f"created_date >= '{yr}-01-01T00:00:00' AND created_date < '{yr + 1}-01-01T00:00:00'"),
            "$group": "community_board, date_trunc_ym(created_date), complaint_type",
        }
        total += paged_csv(SR311, q, f, order="community_board, date_trunc_ym(created_date), complaint_type",
                           append=not first)
        first = False
    manifest["files"]["sr311_negcontrols.csv"] = {"dataset": SR311, "years": "2021 onward", "rows": total,
                                                  "rowsUpdatedAt": rows_updated_at(SR311)}

    q = {"$select": "job_id,inspection_type,inspection_date,result,bbl,bin,boro_code,block,lot,"
                    "house_number,street_name,zip_code,borough,latitude,longitude,community_board,nta",
         "$where": f"inspection_date >= {since}"}
    manifest["files"]["inspections.csv"] = {"server_count": row_count(INSPECT, q["$where"]),
        "dataset": INSPECT, "query": q, "rowsUpdatedAt": rows_updated_at(INSPECT),
        "rows": paged_csv(INSPECT, q, out / "inspections.csv")}

    q = {"$select": "bbl,borough,block,lot,cd,address,unitsres,unitstotal,bldgclass,landuse,latitude,longitude"}
    manifest["files"]["pluto.csv"] = {"dataset": PLUTO, "query": q, "rowsUpdatedAt": rows_updated_at(PLUTO),
                                      "rows": paged_csv(PLUTO, q, out / "pluto.csv")}

    # Optional (non-fatal): street centerlines for the S3 Hamilton Heights polygon corners.
    try:
        q = {"$where": "upper(full_street_name) in('BROADWAY','AMSTERDAM AVENUE','WEST 142 STREET',"
                       "'WEST 153 STREET') AND boroughcode='1'", "$limit": "5000"}
        r = get(f"{BASE}/resource/{CENTERLINE}.geojson", q)
        (out / "centerline_s3.geojson").write_bytes(r.content)
        manifest["files"]["centerline_s3.geojson"] = {"dataset": CENTERLINE, "query": q,
                                                      "features": len(r.json().get("features", []))}
    except Exception as e:  # recorded; S3 then needs another source (log a deviation)
        manifest["centerline_error"] = repr(e)

    for name, ds in [("community_districts.geojson", CD_BOUNDS), ("nta2020.geojson", NTA2020)]:
        r = get(f"{BASE}/resource/{ds}.geojson", {"$limit": "5000"})
        (out / name).write_bytes(r.content)
        manifest["files"][name] = {"dataset": ds, "features": len(r.json().get("features", []))}

    for name, meta in manifest["files"].items():
        meta["sha256"] = hashlib.sha256((out / name).read_bytes()).hexdigest()
    with (out / "sr311_rodent.csv").open() as fh:
        r = csv.DictReader(fh)
        dates = [row["created_date"] for row in r if row["created_date"]]
    old = [d for d in dates if d < "2020"]
    new = [d for d in dates if d >= "2020"]
    manifest["files"]["sr311_rodent.csv"]["created_date_range"] = {
        "2010_2019_file_part": [min(old), max(old)] if old else None,
        "2020_present_file_part": [min(new), max(new)] if new else None}
    # Compress the large CSVs to save space in the shared folder (sha256 above is of the plain file).
    import gzip, shutil
    for name in ("sr311_rodent.csv", "inspections.csv", "pluto.csv"):
        with (out / name).open("rb") as src, gzip.open(out / (name + ".gz"), "wb") as dst:
            shutil.copyfileobj(src, dst)
        (out / name).unlink()
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

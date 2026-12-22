"""Download the raw inputs from NYC Open Data (Socrata). No API key needed.

Usage:  python scripts/fetch.py [--out data/raw] [--since 2016-01-01]

Writes CSV / GeoJSON files plus data/raw/MANIFEST.json (download time, row counts,
queries). Pages through results with $order=:id so pages are stable.
"""
from __future__ import annotations

import argparse
import csv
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
SR311 = "erm2-nwe9"          # 311 Service Requests from 2010 to Present
INSPECT = "p937-wjvj"        # DOHMH Rodent Inspection
CD_BOUNDS = "jp9i-3b7y"      # Community Districts (NYC Planning) - verify
NTA2020 = "9nt8-h7nd"        # 2020 Neighborhood Tabulation Areas - verify


def get(url: str, params: dict[str, str], tries: int = 5) -> requests.Response:
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=300)
            if r.status_code == 200:
                return r
            print(f"HTTP {r.status_code} for {url}: {r.text[:200]}", file=sys.stderr)
        except requests.RequestException as e:  # network blip
            print(f"error {e!r}", file=sys.stderr)
        time.sleep(2 ** i * 5)
    raise RuntimeError(f"failed after {tries} tries: {url} {params}")


def paged_csv(dataset: str, params: dict[str, str], out: pathlib.Path) -> int:
    url = f"{BASE}/resource/{dataset}.csv"
    n, offset, header_written = 0, 0, False
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        while True:
            p = dict(params, **{"$limit": str(PAGE), "$offset": str(offset), "$order": ":id"})
            rows = list(csv.reader(io.StringIO(get(url, p).text)))
            if not rows or len(rows) == 1:
                break
            if not header_written:
                w.writerow(rows[0])
                header_written = True
            w.writerows(rows[1:])
            n += len(rows) - 1
            offset += PAGE
            print(f"{dataset}: {n} rows", file=sys.stderr)
            if len(rows) - 1 < PAGE:
                break
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--since", default="2016-01-01")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    since = f"'{a.since}T00:00:00'"
    manifest: dict = {"downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(), "files": {}}

    q = {
        "$select": "unique_key,created_date,complaint_type,descriptor,incident_address,"
                   "incident_zip,community_board,borough,latitude,longitude",
        "$where": f"complaint_type='Rodent' AND created_date >= {since}",
    }
    manifest["files"]["sr311_rodent.csv"] = {"dataset": SR311, "query": q,
                                             "rows": paged_csv(SR311, q, out / "sr311_rodent.csv")}

    q = {
        "$select": "community_board, date_trunc_ym(created_date) AS month, complaint_type, count(*) AS n",
        "$where": f"complaint_type in('Noise - Residential','HEAT/HOT WATER') AND created_date >= {since}",
        "$group": "community_board, month, complaint_type",
    }
    manifest["files"]["sr311_negcontrols.csv"] = {"dataset": SR311, "query": q,
                                                  "rows": paged_csv(SR311, q, out / "sr311_negcontrols.csv")}

    q = {"$where": f"inspection_date >= {since}"}
    manifest["files"]["inspections.csv"] = {"dataset": INSPECT, "query": q,
                                            "rows": paged_csv(INSPECT, q, out / "inspections.csv")}

    for name, ds in [("community_districts.geojson", CD_BOUNDS), ("nta2020.geojson", NTA2020)]:
        r = get(f"{BASE}/resource/{ds}.geojson", {"$limit": "5000"})
        (out / name).write_bytes(r.content)
        manifest["files"][name] = {"dataset": ds, "features": len(r.json().get("features", []))}

    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

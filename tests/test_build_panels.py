import json
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import app_gap  # noqa: E402
import build_panels as B  # noqa: E402


def _square(x0, y0):
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x0 + .01, y0], [x0 + .01, y0 + .01],
                                                 [x0, y0 + .01], [x0, y0]]]}


def test_build_panels_small(tmp_path, monkeypatch):
    raw, der, out = tmp_path / "raw", tmp_path / "der", tmp_path / "out"
    raw.mkdir()
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"BoroCD": 109}, "geometry": _square(-73.95, 40.82)},
        {"type": "Feature", "properties": {"BoroCD": 110}, "geometry": _square(-73.94, 40.82)},
        {"type": "Feature", "properties": {"BoroCD": 308}, "geometry": _square(-73.96, 40.82)},
        {"type": "Feature", "properties": {"BoroCD": 164}, "geometry": _square(-73.93, 40.82)},
    ]}
    (raw / "community_districts.geojson").write_text(json.dumps(gj))
    sr = pd.DataFrame([
        # two rat sightings same address same day -> 1 dedup, 2 raw
        dict(unique_key=1, created_date="2025-06-03T10:00:00", complaint_type="Rodent", descriptor="Rat Sighting",
             incident_address="525 West 147th Street", community_board="09 MANHATTAN", latitude=40.825, longitude=-73.945,
             status="Closed", resolution_description="", open_data_channel_type="PHONE"),
        dict(unique_key=2, created_date="2025-06-03T15:00:00", complaint_type="Rodent", descriptor="Rat Sighting",
             incident_address="525 W 147 ST".replace("147", "147th"), community_board="09 MANHATTAN", latitude=40.825,
             longitude=-73.945, status="Closed", resolution_description="duplicate of an existing request",
             open_data_channel_type="ONLINE"),
        dict(unique_key=2, created_date="2025-06-03T15:00:00", complaint_type="Rodent", descriptor="Rat Sighting",
             incident_address="525 W 147th ST", community_board="09 MANHATTAN", latitude=40.825,
             longitude=-73.945, status="Closed", resolution_description="", open_data_channel_type="ONLINE"),
        # Another borough can have the same normalized street address on the same day.
        dict(unique_key=5, created_date="2025-06-03T12:00:00", complaint_type="Rodent", descriptor="Rat Sighting",
             incident_address="525 W 147th ST", community_board="08 BROOKLYN", latitude=40.825,
             longitude=-73.955, status="Closed", resolution_description="", open_data_channel_type="PHONE"),
        dict(unique_key=3, created_date="2025-07-01T09:00:00", complaint_type="Rodent", descriptor="Mouse Sighting",
             incident_address="", community_board="10 MANHATTAN", latitude=40.825, longitude=-73.935,
             status="Closed", resolution_description="", open_data_channel_type="PHONE"),
        dict(unique_key=4, created_date="2025-07-01T09:00:00", complaint_type="Rodent", descriptor="Rat Sighting",
             incident_address="1 Park", community_board="64 MANHATTAN", latitude=40.825, longitude=-73.925,
             status="Closed", resolution_description="", open_data_channel_type="PHONE"),
    ])
    for key, created in ((6, "2026-09-30T23:59:59"), (7, "2026-10-01T00:00:00")):
        row = sr.iloc[0].copy()
        row["unique_key"] = key
        row["created_date"] = created
        sr.loc[len(sr)] = row
    sr.to_csv(raw / "sr311_rodent.csv", index=False)
    pd.DataFrame([
        dict(community_board="09 MANHATTAN", month="2025-06-01T00:00:00.000",
             complaint_type="Noise - Residential", n=5),
        dict(community_board="09 MANHATTAN", month="2026-10-01T00:00:00.000",
             complaint_type="HEAT/HOT WATER", n=7),
    ]).to_csv(raw / "sr311_negcontrols.csv", index=False)
    ins = pd.DataFrame([
        # property A: two initial inspections in Jun-Aug 2025 quarter; first passed, second rat activity
        dict(JOB_ID="J1", INSPECTION_TYPE="Initial", BBL="1020870001", BIN="1000001", LATITUDE="40.825", LONGITUDE="-73.945",
             INSPECTION_DATE="06/05/2025 10:00:00 AM", RESULT="Passed"),
        dict(JOB_ID="J1", INSPECTION_TYPE="Initial", BBL="1020870001", BIN="1000001", LATITUDE="40.825", LONGITUDE="-73.945",
             INSPECTION_DATE="08/05/2025 10:00:00 AM", RESULT="Failed for Rat Activity"),
        # compliance visit never counts
        dict(JOB_ID="J1", INSPECTION_TYPE="Compliance", BBL="1020870002", BIN="", LATITUDE="40.825", LONGITUDE="-73.945",
             INSPECTION_DATE="06/06/2025 10:00:00 AM", RESULT="Failed for Rat Activity"),
        # property B: no coords, placed via PLUTO
        dict(JOB_ID="J1", INSPECTION_TYPE="INITIAL", BBL="1020870003", BIN="", LATITUDE="", LONGITUDE="",
             INSPECTION_DATE="06/07/2025 10:00:00 AM", RESULT="Failed for Rat Activity"),
    ])
    ins.to_csv(raw / "inspections.csv", index=False)
    pd.DataFrame([dict(bbl="1020870003", latitude="40.826", longitude="-73.946", unitsres="40")]).to_csv(
        raw / "pluto.csv", index=False)
    monkeypatch.setattr(B, "RAW", raw)
    monkeypatch.setattr(B, "DER", der)
    monkeypatch.setattr(B, "OUT", out)
    B.main()

    o1 = pd.read_csv(der / "o1_monthly.csv.gz")
    assert o1.period.max() == "2026-09"
    row = o1[(o1.district == "MN09") & (o1.period == "2025-06")].iloc[0]
    assert row.rat_dedup == 1 and row.rat_raw == 2 and row.rat_dedup_nodupclose == 1
    assert set(o1.district) == {"MN09", "MN10", "BK08"}  # joint interest area 164 excluded
    assert o1[(o1.district == "BK08") & (o1.period == "2025-06")].rat_dedup.iloc[0] == 1
    assert o1[(o1.district == "MN10") & (o1.period == "2025-07")].mouse_dedup.iloc[0] == 1
    o2 = pd.read_csv(der / "o2_quarterly_a6.csv.gz")
    q = o2[(o2.district == "MN09") & (o2.period == "2025-06")].iloc[0]
    assert q.n == 2 and q.y == 1  # A counted once (first = Passed), B = rat activity
    checks = json.loads((out / "data_checks.json").read_text())
    assert checks["sr311_dupe_unique_keys_dropped"] == 1
    assert checks["field_polygon_agreement"]["MN09"] == 1.0
    nc = pd.read_csv(der / "negcontrols_monthly.csv.gz")
    assert nc[(nc.district == "MN09") & (nc.period == "2025-06")].noise_res.iloc[0] == 5
    assert nc.period.max() == "2026-09"

    B.main(through="2025-06-30")
    assert set(pd.read_csv(der / "o1_monthly.csv.gz").period) == {"2025-06"}
    assert pd.read_csv(der / "o2_quarterly_a6.csv.gz").empty  # June–August straddles the cutoff
    assert set(pd.read_csv(der / "o2_quarterly_a1.csv.gz").period) == {"2025-04"}

    B.main(through=None)
    assert pd.read_csv(der / "o1_monthly.csv.gz").period.max() == "2026-10"
    nc = pd.read_csv(der / "negcontrols_monthly.csv.gz")
    assert nc.loc[(nc.district == "MN09") & (nc.period == "2026-10"), "heat"].item() == 7


def test_app_gap_uses_explicit_archive_when_frozen_extract_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "RAW", tmp_path)
    archived = tmp_path / "sr311_rodent.csv"
    frozen = tmp_path / "sr311_rodent_to_2026-09.csv.gz"
    pd.DataFrame([
        dict(unique_key=1, created_date="2026-09-30T23:59:59", open_data_channel_type="MOBILE"),
        dict(unique_key=2, created_date="2026-10-01T00:00:00", open_data_channel_type="MOBILE"),
    ]).to_csv(archived, index=False)
    pd.DataFrame([
        dict(unique_key=3, created_date="2026-09-30T00:00:00", open_data_channel_type="PHONE"),
    ]).to_csv(frozen, index=False)

    assert app_gap.load()["unique_key"].tolist() == ["3"]
    assert app_gap.load(archived)["unique_key"].tolist() == ["1"]

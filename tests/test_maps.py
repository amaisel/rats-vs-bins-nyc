import pathlib
import sys

import pandas as pd
from matplotlib.figure import Figure
from shapely.geometry import box

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import maps  # noqa: E402


def test_same_address_and_day_count_once_per_nta():
    names = ["east", "west"]
    geoms = [box(-73.95, 40.8, -73.9, 40.9), box(-74, 40.8, -73.95, 40.9)]
    rows = pd.DataFrame({
        "unique_key": [1, 2, 3, 4],
        "descriptor": "Rat Sighting",
        "created_date": ["2025-01-01"] * 3 + ["2025-01-02"],
        "latitude": 40.85,
        "longitude": [-73.92, -73.92, -73.98, -73.92],
        "incident_address": ["10 MAIN ST", "10 Main Street", "10 MAIN ST", "10 MAIN ST"],
    })
    for reports in (rows, rows.iloc[::-1]):
        counts = maps.sighting_counts(reports, names, geoms)
        assert counts[2025].to_dict() == {"east": 2, "west": 1}
        assert counts.to_numpy().sum() == 3


def test_draft_maps_stop_after_september_2026(tmp_path, monkeypatch):
    names = ["east", "west"]
    geoms = [box(-73.95, 40.8, -73.9, 40.9), box(-74, 40.8, -73.95, 40.9)]
    meta = pd.DataFrame({"name": names, "boro": ["Manhattan", "Manhattan"]}, index=names)
    dates = ["2018-06-02T12:00:00", "2025-06-02T12:00:00",
             "2026-09-30T23:59:59", "2026-10-01T00:00:00"]
    inputs = {
        "pluto.csv": pd.DataFrame({
            "latitude": [40.85, 40.85], "longitude": [-73.92, -73.98], "unitsres": [1000, 1000],
        }),
        "sr311_rodent.csv": pd.DataFrame({
            "unique_key": [1, 2, 3, 4], "descriptor": "Rat Sighting", "created_date": dates,
            "latitude": 40.85, "longitude": [-73.92, -73.92, -73.92, -73.98],
            "incident_address": "10 MAIN ST",
        }),
        "inspections.csv": pd.DataFrame({
            "job_id": ["a", "b", "c", "d"], "inspection_type": "Initial", "inspection_date": dates,
            "latitude": 40.85, "longitude": [-73.92, -73.92, -73.92, -73.98],
            "result": ["Failed for Rat Activity", "Failed for Rat Activity", "Passed", "Failed for Rat Activity"],
            "bbl": ["1000000001", "1000000001", "1000000001", "1000000002"],
        }),
    }
    monkeypatch.setattr(maps, "load_ntas", lambda: (names, geoms, meta))
    monkeypatch.setattr(maps.B, "read", lambda name: inputs[name].copy())
    monkeypatch.setattr(maps, "OUT", tmp_path)
    monkeypatch.setattr(Figure, "savefig", lambda self, *args, **kwargs: None)

    maps.main()

    rates = pd.read_csv(tmp_path / "nta_311_rate_per_1000_units.csv", index_col=0)
    inspected = pd.read_csv(tmp_path / "nta_inspected_properties.csv", index_col=0)
    assert rates["2026"].to_dict() == {"east": 1, "west": 0}
    assert inspected["2026"].to_dict() == {"east": 1, "west": 0}

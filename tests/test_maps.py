import pathlib
import sys

import pandas as pd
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

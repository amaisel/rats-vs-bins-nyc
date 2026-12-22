"""How much of the reported 34% fall in West Harlem (January to July, 2025 to 2026) is the app gap?

News reports in 2026 said West Harlem's rat sightings fell 34% in the first seven months of the
year. That window sits almost entirely inside the months when the 311 app took no rat reports.
Counts raw 311 rat sightings by channel from NYC Open Data (erm2-nwe9), using 311's own
community_board field, and writes outputs/app_gap_jan_jul.json.

    python3 scripts/app_gap_jan_jul.py     # needs the network; the city can revise its data
"""
from __future__ import annotations

import json
import pathlib

import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"


def by_channel(year: int, board: str | None) -> dict[str, int]:
    where = ("complaint_type='Rodent' AND descriptor='Rat Sighting' AND "
             f"created_date >= '{year}-01-01' AND created_date < '{year}-08-01'")
    if board:
        where += f" AND community_board='{board}'"
    r = requests.get(URL, params={"$select": "open_data_channel_type AS channel, count(*) AS n", "$where": where,
                                  "$group": "open_data_channel_type"}, timeout=170)
    r.raise_for_status()
    return {x["channel"]: int(x["n"]) for x in r.json()}


def main() -> None:
    out = {}
    for name, board in (("west_harlem", "09 MANHATTAN"), ("city", None)):
        a, b = by_channel(2025, board), by_channel(2026, board)
        no_app = [sum(v for k, v in c.items() if k != "MOBILE") for c in (a, b)]
        out[name] = {"jan_jul_2025": a, "jan_jul_2026": b,
                     "change_all": round(sum(b.values()) / sum(a.values()) - 1, 3),
                     "change_without_app": round(no_app[1] / no_app[0] - 1, 3)}
    (ROOT / "outputs/app_gap_jan_jul.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

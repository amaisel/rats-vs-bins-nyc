"""Monthly 311 requests filed through the mobile app, rat complaints against other types, from the
city's public API. Shows that the app kept working while its rodent complaints went missing."""
import json
import pathlib
import urllib.parse
import urllib.request

TYPES = ["Rodent", "Dirty Condition", "Illegal Parking", "Noise - Residential", "Food Establishment"]
URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json?"


def main() -> None:
    names = ",".join(f"'{t}'" for t in TYPES)
    q = {"$select": "complaint_type, date_trunc_ym(created_date) as month, count(*) as n",
         "$where": f"open_data_channel_type='MOBILE' AND complaint_type in ({names}) "
                   "AND created_date >= '2025-06-01' AND created_date < '2026-10-01'",
         "$group": "complaint_type, month", "$limit": "5000"}
    rows = json.load(urllib.request.urlopen(URL + urllib.parse.urlencode(q), timeout=100))
    months = sorted({r["month"][:7] for r in rows})
    out = {t: {m: 0 for m in months} for t in TYPES}
    for r in rows:
        out[r["complaint_type"]][r["month"][:7]] = int(r["n"])
    path = pathlib.Path(__file__).resolve().parents[1] / "outputs/app_other_complaints.json"
    path.write_text(json.dumps(out, indent=1))
    for t in TYPES:
        print(t, list(out[t].values()))


if __name__ == "__main__":
    main()

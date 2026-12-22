# Deviations from the analysis plan (tag plan-v3)

Each entry: date, what changed, why, and whether post-period results had been seen.

1. 2026-12-22, before any data was looked at. Inspection download keeps only the columns the plan uses (the live schema has no job_ticket / approved_date fields). Community district boundaries are dataset 5crt-au7u (field boro_cd). No effect on the analysis.
2. 2026-12-22, before any data was looked at. Maps (section 9) use deduplicated 311 rat sightings per 1,000 residential units (PLUTO `unitsres`) instead of per 10,000 residents: no 2020 Census NTA population table was found on an allowed data source. Residential units is the denominator the bins act on, so it is a reasonable substitute, but it is not the planned one.
3. 2026-12-22, before any data was looked at. The S5 sensitivity uses the fallback district list fixed in the plan (no DOHMH 2017 RMZ boundary file was found on NYC Open Data).

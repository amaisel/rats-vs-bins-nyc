# Deviations from the analysis plan (tag plan-v3)

Each entry: date, what changed, why, and whether post-period results had been seen.

1. 2026-12-22, before any data was looked at. Inspection download keeps only the columns the plan uses (the live schema has no job_ticket / approved_date fields). Community district boundaries are dataset 5crt-au7u (field boro_cd). No effect on the analysis.
2. 2026-12-22, before any data was looked at. Maps (section 9) use deduplicated 311 rat sightings per 1,000 residential units (PLUTO `unitsres`) instead of per 10,000 residents: no 2020 Census NTA population table was found on an allowed data source. Residential units is the denominator the bins act on, so it is a reasonable substitute, but it is not the planned one.
3. 2026-12-22, before any data was looked at. The S5 sensitivity uses the fallback district list fixed in the plan (no DOHMH 2017 RMZ boundary file was found on NYC Open Data).
4. 2026-12-22, before any data was looked at. Negative-control 311 counts come from the 2020-to-present dataset only, from 2021, fetched one year at a time; the whole-period grouped query against the 2010-2019 dataset timed out. The plan uses negative controls only in the real design (pre-period from June 2022), so nothing planned is lost.
5. 2026-12-22, before any outcome was looked at. The centerline query used street names that do not exist in the dataset (it spells them AMSTERDAM AVE, W  142 ST, W  153 ST, with two spaces). The query was fixed and the centerline file downloaded again separately with curl; it is not covered by MANIFEST.json's sha256. The S3 corners are written to data/s3_polygon.geojson.

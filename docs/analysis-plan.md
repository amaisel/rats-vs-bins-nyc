# Analysis plan: West Harlem street bins and rats

Status: v3, 2026-12-22. Written before any 311 or inspection data was downloaded or looked at in this repo. Reviews: `docs/reviews/plan-v1-review.md`, `docs/reviews/plan-v2-review.md`; v3 answers both.
After the third review (ready to freeze), the plan is frozen by the git tag `plan-v3`. Any later change goes in `docs/deviations.md` with the date, the reason, and whether post-period results had been seen.

## 0. This is not a blind analysis

- Alex looked at raw West Harlem rat numbers in an earlier project. That project's draft maps, code and notes (a zip) did not reach this session, so they were not reviewed or reused here.
- DSNY published a headline: 311 rat sightings in Manhattan Community District 9 (MN09) fell 23% from June 2025 to May 2026 compared with the year before, with no comparison area (source 3).
- The city also said, on June 2, 2025, that MN09 had six straight months of fewer rat sightings than a year earlier (source 1), so a decline from about December 2024 is public knowledge.

The session writing this plan has not downloaded or looked at any 311 or inspection data. The plan fixes outcomes, windows, comparison rule, estimator and decision rule in writing so that what we see later cannot steer them.

## 1. Question and estimand

Did containerizing all residential trash in MN09 (West Harlem) reduce rats more than would have happened anyway?

Estimand: the proportional change in each rat outcome in MN09 over the official pilot year (June 2025 to May 2026) relative to a counterfactual built from comparable community districts without the program. Reported as a percent change with a 90% range.

## 2. The intervention (official sources)

- Area: all of Manhattan Community District 9 (sources 1, 2), using NYC Planning's community district boundaries.
- What: about 1,100 locked on-street "Empire Bins" assigned to individual buildings, emptied by automated side-loading trucks. Buildings with 31+ units were required to use them; 10 to 30 unit buildings chose Empire Bins or individual bins, and about half chose Empire Bins; 1 to 9 unit buildings were already under the citywide bin rule (sources 1, 2).
- When: installed over about five weeks, the last ones on June 1, 2025; service began June 2, 2025 for over 29,000 households (source 1). From June 1, 2025 all MN09 residential trash had to go in bins (source 2). Official pilot period June 1, 2025 to May 31, 2026 (source 3).
- Earlier pilot inside MN09: the Hamilton Heights pilot, on 142nd to 144th and 146th to 153rd Streets between Broadway and Amsterdam Avenue including Hamilton Place (source 6), had bins installed over summer 2023 with first pickups on September 15, 2023 (source 7) and joined the M9 pilot on June 1, 2025 (source 6). The April 2023 Harlem hot-spot work centred on the same area around West 147th Street (source 5). These blocks were treated before the main rollout, so the pre-period trend in MN09 is partly shaped by them. We do not assume a direction for the bias; we test it (section 6, sensitivity S3).

### Windows

| Window | Months | Use |
|---|---|---|
| Primary pre-period | June 2022 to October 2024 | Matching and estimation |
| Run-up | November 2024 to May 2025 | Excluded from primary estimation; shown in the event study |
| Installation | April to May 2025 | Inside the run-up; always excluded |
| Primary post-period | June 2025 to May 2026 | Main estimate |
| Inspections (quarters) | Pre June 2022 to August 2024 (9 quarters); gap September 2024 to May 2025 (3 quarters); post June 2025 to May 2026 (4 quarters) | O2 and volume |
| Extended post-period | June 2025 to latest month with 2 complete months of lag | Secondary |

Why the pre-period stops at October 2024: the city-wide bin rule for 1 to 9 unit buildings began November 12, 2024, and the publicly announced MN09 decline started around December 2024. Matching on months that already contain the decline would pick donors that copy it. Sensitivity S1 ends the pre-period in March 2025 instead.

Quarters for inspections are aligned to the pilot year: June to August, September to November, December to February, March to May. Primary pre-period for inspections: June 2022 to August 2024 (9 quarters). Post: June 2025 to May 2026 (4 quarters).

BK02 starts residential containerization in fall 2026 (sources 2, 3); it is dropped from donors for any month from September 2026.

### Co-interventions and threats

| Change | Date | Affects | Handling |
|---|---|---|---|
| Set-out time rule (bags after 8 PM, containers after 6 PM) | April 1, 2023 (source 5) | Whole city | Common shock in month effects |
| Harlem Rat Mitigation Zone | January 2023 (source 4) | Harlem incl. MN09 | Before the primary pre-period ends; MN11 comparison (descriptive) |
| Hamilton Heights hot-spot work and pilot | April and September 2023 | Part of MN09 | Sensitivity S3 drops this area |
| Food businesses must containerize; then all businesses | August 2023; March 2024 (sources 1, 3) | Whole city | Common shock |
| Bin rule for 1 to 9 unit buildings | November 12, 2024 | Whole city, but its size depends on each district's share of units in small buildings | Excluded from primary pre-period; we report MN09's share of residential units in 1 to 9 unit buildings (PLUTO) against the matched set |
| Food waste separation | April 2025 (source 3) | Whole city | In the run-up; excluded |
| Official NYC Bins required for individual bins in MN09 | June 1, 2026 (source 2) | MN09 | Only in the extended post-period |
| Publicity about the bins | 2025 onward | Reporting in MN09 | Negative controls (section 6) |
| Rats or reports moving next door | 2025 onward | MN07, MN10, MN12 | Excluded from donors; spillover check |
| Regression to the mean | MN09 may have been chosen because rats were bad | MN09 | We report MN09's 2024 level and rank against its own 2016 to 2019 level and against other districts |

## 3. Data

All from NYC Open Data, downloaded by `scripts/fetch.py`. `data/raw/MANIFEST.json` records the download time (the data freeze), each dataset's `rowsUpdatedAt`, the queries and row counts.

1. 311 rodent requests (after download, deduplicated on unique_key because the live dataset updates daily while it is paged; the count dropped is logged): "311 Service Requests from 2020 to Present" (erm2-nwe9) and "from 2010 to 2019" (76ig-c548), `complaint_type = 'Rodent'`, from January 2015. Fields: unique_key, created_date, complaint_type, descriptor, incident_address, incident_zip, community_board, borough, latitude, longitude, status, resolution_description, open_data_channel_type. The two files are stacked, checked for overlapping unique_keys, and the column sets compared.
2. 311 negative controls from both datasets, aggregated by community board, month and type: Noise - Residential and HEAT/HOT WATER, plus Rodent / Mouse Sighting (from file 1).
3. DOHMH Rodent Inspection (p937-wjvj), all rows from January 2015.
4. NYC Planning community district boundaries, 2020 NTA boundaries, 2020 Census population by NTA, and PLUTO (tax lots with unit counts).

**District assignment rule:** point-in-polygon from latitude and longitude against the community district boundaries, for both 311 and inspections (the two datasets code community boards differently). Inspection rows without coordinates are placed by their BBL's PLUTO coordinates. Rows that still cannot be placed are excluded; we report the excluded share by district and year and check that MN09's share does not jump after June 2025.

**Known quirks to check and record before any post-period number is computed:** exact `inspection_type` and `result` values and their case; exact duplicate rows (dropped); missing or zero BBLs (property key falls back to BIN, then coordinates rounded to 5 decimals); 311 descriptor values; `open_data_channel_type` mix by district and year (a shift toward app or online reporting in MN09 would be a reporting change). Findings go in `docs/data-notes.md`.

## 4. Outcomes

Two co-primary outcomes. Neither is chosen after the fact.

**O1, 311 rat sightings.** Monthly count per district of Rodent requests with descriptor "Rat Sighting", deduplicated to one per location per day. Location = incident address normalised by: upper case; punctuation removed; whitespace collapsed; STREET→ST, AVENUE→AVE, PLACE→PL, BOULEVARD→BLVD, WEST→W, EAST→E, NORTH→N, SOUTH→S; leading zeros stripped from house numbers. If the address is blank, latitude and longitude rounded to 4 decimals. Secondary: raw counts, and requests closed by 311 as duplicates excluded (identified from `resolution_description`).

**O2, inspection rat activity.** Per district and pilot-aligned quarter: of the distinct properties with at least one *initial* inspection in the quarter, the share whose *first* initial inspection in that quarter found active rat signs (`RESULT = 'Rat Activity'`, after checking the exact codes). Compliance, baiting and clean-up visits never count, and a property counts once per quarter.

**O2 guard: inspection volume.** The number of distinct properties with an initial inspection is analysed with the same estimator. Initial inspections follow 311 complaints or proactive Health Department sweeps, and the data does not say which (source 4). If bins cut complaints, the inspected pool shifts. Rule (two-sided): if MN09's volume β is below q05 or above q95 of the placebo volume β, O2 is reported with the label "the change in who got inspected may explain this".

Secondary outcomes: all Rodent descriptors; Condition Attracting Rodents; properties with active rat signs per 1,000 residential tax lots (PLUTO); O2 restricted to properties that also had an initial inspection in the pre-period.

What these do not measure: neither is a rat population count. 311 measures reports; fewer bags on the curb could mean fewer rats seen at night without fewer rats. Inspections measure rats at properties that someone chose to inspect.

## 5. Comparison districts (rule fixed now; uses pre-period data only)

Units: the 59 standard community districts; joint interest areas excluded.

Donor pool: all districts except MN09; MN07, MN10, MN12 (adjacent); BK02 from September 2026; for O1, any district averaging fewer than 10 deduplicated rat sightings per month over the primary pre-period; for O2 and volume, any district with fewer than 30 initially inspected properties in any primary pre-period quarter. MN09 is never a donor, including in placebo runs.

Matched set (primary): for each outcome, each donor's log series over the primary pre-period (O1 monthly, log of count + 1; O2 quarterly, log of share with a 0.01 floor) minus its own pre-period mean; root-mean-square difference from MN09's demeaned series; the 10 closest donors form the matched set. Written to `outputs/matched_set.json` and committed before any post-period estimate is computed.

## 6. Methods

**Primary estimator.** O1: Poisson regression of monthly counts with district fixed effects, one fixed effect per calendar month, and a treatment indicator for MN09 in post months; fitted on MN09 plus its matched set over the primary pre- and post-periods. O2 and volume: binomial (O2) or Poisson (volume) regression of quarterly counts with district and quarter fixed effects. Effect = exp(β) − 1; for O2 also the implied change in share at MN09's pre-period average.

**Uncertainty.** Placebos in space (the fake-district test): rerun the whole procedure, including choosing a new matched set of 10 from the remaining donors (never MN09), for every donor as if it were treated in June 2025. All quantiles are taken on β (log scale), using linear interpolation (numpy default), then exponentiated.
- 90% range: [β − q95(placebo β), β − q05(placebo β)], exponentiated.
- One-sided p (reduction): (1 + number of placebo β ≤ β_MN09) / (N + 1).
- Secondary p scaled by noise: the same, using each district's post-period β divided by its pre-period root-mean-square residual.
- The model-based Poisson or binomial interval is reported and labelled as within-district noise only.

Test level: one-sided p ≤ 0.05 decides. The interpolated 90% range is reported alongside it; with about 50 placebos the two can disagree slightly near the boundary, and when they do the p-value rules.

**Secondary estimators (reported, but the matched DiD decides).** All-donor DiD; synthetic control (non-negative weights summing to 1, fitted on the demeaned log pre-period series, effect = mean post-period log gap, same placebo inference); extended post-period; MN09 against MN11 alone (descriptive, no range).

**Sensitivities.** S1: pre-period through March 2025 (O2: through February 2025), with the matched set chosen again on that period. S2: longer pre-period, 2016 to 2019 plus June 2022 to October 2024, with the matched set chosen again on that period; for O2 the S2 pre-period is the pilot-aligned quarters from March 2016 to November 2019 plus June 2022 to August 2024. S3: Hamilton Heights pilot area dropped from MN09 in all periods: the quadrilateral whose corners are the centerline intersections of Broadway and Amsterdam Avenue with W 142nd and W 153rd Streets, buffered 60 m outward (Broadway is about 45 m wide there) so that frontages on both sides of all four boundary streets are dropped (slightly larger than the pilot, which skips 145th). The corner coordinates and polygon are saved to `data/s3_polygon.geojson` before any post-period number is computed. S5: placebo inference and clean fake dates rerun with the districts in DOHMH's 2017 Rat Mitigation Zones removed from donors (districts whose area overlaps DOHMH's 2017 RMZ boundary file by any amount; if the file cannot be obtained, every district in the boroughs' RMZ neighbourhoods: MN01, MN02, MN03, BK03, BK04, BX01 through BX07, fixed now). S4: raw rather than deduplicated O1.

**Placebo and falsification tests.**
Every fake date S copies the real design's shape: O1 pre-period = the 29 months from S − 36 to S − 8, a 7-month gap from S − 7 to S − 1, post = S to S + 11; O2 pre-period = 9 quarters, a 3-quarter gap, 4 post quarters, quarters starting at S's month. Each fake date picks its own matched set by the section 5 rule, with the donor screens (minimum counts) recomputed on that fake date's own pre-period, MN07, MN10 and MN12 still excluded, and all passing donors used if fewer than 10 pass. In contaminated fake dates, a quarter that straddles the March 2020 to December 2021 cut is dropped whole.
1. Clean fake dates (count toward the decision rule): S = January 2018 (O1 pre January 2015 to May 2017, gap June to December 2017, post 2018; O2 pre January 2015 to March 2017) and S = January 2019 (O1 pre January 2016 to May 2018, gap June to December 2018, post 2019; O2 pre January 2016 to March 2018). Neither touches 2020 or 2021. They are clean for MN09; some donors started 2017 Rat Mitigation Zones in these windows (sensitivity S5).
2. Contaminated fake dates (descriptive only): June 2022 (RMZ and hot-spot work in its post window), June 2023 (Hamilton Heights pilot), June 2024 (November 2024 rule and run-up). Same shape, with March 2020 to December 2021 removed from pre-periods and not replaced.
3. Fake districts: the placebo distribution above.
4. Negative-control outcomes: Noise - Residential and HEAT/HOT WATER (true negatives), Mouse Sighting (near-negative; bins may affect mice too). Same estimator and placebo p. The true negatives are downloaded already aggregated, so they use 311's own `community_board` field, an exception to the point-in-polygon rule. Before any post-period number, we check on Rodent rows that the field and the polygon agree for at least 95% of rows in MN09 and in each donor, and record the result in `docs/data-notes.md`. A district that fails the check is dropped from the negative-control analysis (and the placebo pool for it); if MN09 fails, the true-negative-control condition in section 8 is replaced by Mouse Sighting alone.
5. Spillover: MN07, MN10, MN12 each against the donor pool (descriptive).
6. Pre-trend: event study, one coefficient per quarter from June 2022 to May 2026 relative to the June to August 2024 quarter, with each coefficient's placebo 90% band (from placebo runs with each placebo district's own primary matched set). The pre-trend check uses exactly four quarters: June to August 2023, September to November 2023, December 2023 to February 2024, March to May 2024. Run-up quarters (September 2024 to May 2025) are shown but not part of the check.

## 7. Detectable effect (computed before the real post-period is touched)

`scripts/power_check.py` uses only data through 2019. It pools the placebo-in-space β from both clean fake dates (January 2018 and January 2019, real window shape, donors only, matched set re-chosen for each placebo). An estimate counts only if p ≤ 0.05, roughly when β is below q05 of the placebo distribution. So:
- effect needed for 50% power ≈ q05 − median (log scale);
- for 80% power ≈ q05 − q80.
These are compared with a 23% drop (log −0.26). Under a normal approximation the multipliers are 1.645 SD (50%) and 2.49 SD (80%). True power is lower than this number, because the decision rule adds other conditions. Output committed before the main analysis.

## 8. How results will be described (decided now)

For each co-primary outcome separately:
- **"Evidence of a reduction"** only if all hold: the point estimate is a reduction of more than 5%; one-sided p ≤ 0.05; MN09's β is more negative than both clean fake-date β for MN09; for each true negative control, the placebo p > 0.20 and |β_nc| < 0.5 × |β_MN09|; the pre-trend check passes (no more than one of the four named quarters outside its placebo 90% band); and, for O2, the volume guard does not trigger.
- **"Consistent with a reduction but not distinguishable from what would have happened anyway"**: the point estimate is a reduction of more than 5%, but any other condition above fails.
- **"No sign of a reduction"**: the estimate is a reduction of 5% or less, or an increase.

Across outcomes: the overall answer says "the bins reduced rat signals" only if both O1 and O2 reach "evidence"; if one does, we say which. No multiplicity adjustment beyond that rule. The matched DiD decides; if synthetic control or the all-donor version disagree in sign or category, we say so next to it.

Always reported side by side: DSNY's naive change recomputed from our data (June 2025 to May 2026 against June 2024 to May 2025, including April and May 2025, matching DSNY), the counterfactual change, and our estimate.

## 9. Maps of rat trends since 2018 (exploratory, not for publishing yet)

- Unit: 2020 NTAs excluding park, cemetery and airport NTAs. Calendar years 2018 to 2025; 2026 to date labelled partial. 2020 shown but flagged (COVID cut inspections).
- Inspections: per NTA-year, distinct properties with an initial inspection and how many had rat activity at their first initial inspection that year. Shrunk toward that year's borough rate with an empirical-Bayes beta-binomial (method of moments). NTA-years with fewer than 30 inspected properties shown hatched as "too few".
- 311: deduplicated rat sightings per 10,000 residents (2020 Census), negative binomial for intervals.
- Change maps: 2018–2019 against 2024–2025 as a log ratio. Intervals by simulation from the beta-binomial posteriors (inspections) or negative binomial (311). An NTA is highlighted only if its change passes Benjamini-Hochberg at a false discovery rate of 10%; the map states how many highlights that implies could be false.
- Caption: proactive inspection sweeps in Rat Mitigation Zones mean inspection rates are not fully comparable across neighbourhoods or across years.

## 10. Reproducibility and review

- Scripts: `fetch.py`, `build_panels.py`, `power_check.py`, `did.py`, `maps.py`. Tests in `tests/` for address normalisation, deduplication, first-initial-inspection logic, pilot-aligned quarters, and the estimator recovering a known effect on synthetic data.
- An independent reviewer that did not write the code reruns from raw files and recomputes every number in the write-up.
- Order: plan reviewed and tagged → download → data notes → panels → power check and matched sets committed → main estimates → review → write-up.

## Sources

1. NYC Mayor's Office, "The Empire Bin Strikes Back Against Rats" (June 2, 2025): https://www.nyc.gov/mayors-office/news/2025/06/the-empire-bin-strikes-back-against-rats-next-phase-trash-revolution-begins-west
2. DSNY, M9 Containerization: https://www.nyc.gov/site/dsny/collection/containerization/m9-bins.page
3. DSNY, Manhattan 09 Containerization Pilot Results (Aug 21, 2026): https://www.nyc.gov/assets/dsny/downloads/collection/containerization/residential-containerization/m9-pilot-containerization-results-20260821.pdf
4. NYC Health, Rat Mitigation Zones: https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/rat-mitigation-zones
5. CBS New York, "Rat action plan set to target Harlem-area hotspots" (April 24, 2023): https://www.cbsnews.com/newyork/news/rat-action-plan-set-to-target-harlem-area-hotspots
6. DSNY, Hamilton Heights Containerization: https://www.nyc.gov/site/dsny/collection/containerization/hamilton-heights-bins.page
7. Streetsblog NYC, "First trash of history: city starts containerized garbage collection in West Harlem" (Sept 15, 2023): https://nyc.streetsblog.org/2023/09/15/first-trash-of-history-city-starts-containerized-garbage-collection-in-west-harlem
8. NYC Open Data, 311 Service Requests updates (dataset split, 76ig-c548 and erm2-nwe9): https://www.nyc.gov/opendata/news/all-news/311-Service-Requests-Updates

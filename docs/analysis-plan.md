# Analysis plan: West Harlem street bins and rats

Status: DRAFT v1, written 2026-12-22 before any data for this project was downloaded or looked at in this repo.
Once reviewed, the plan is frozen by a commit tagged `plan-v1`. Any later change goes in `docs/deviations.md` with the date, the reason, and whether it was made before or after seeing post-period results.

## 0. This is not a blind analysis

Alex looked at raw West Harlem rat numbers in an earlier project (draft maps and code that are not available here). DSNY has also published a headline result: 311 rat sightings in Manhattan Community District 9 (MN09) fell 23% from June 2025 to May 2026 compared with the year before (DSNY, *Manhattan 09 Containerization Pilot Results*, Aug 21, 2026, source 3). So the person asking the question has seen outcome data, and the public number is known to everyone. The session writing this plan has not downloaded or looked at any 311 or inspection data. This plan fixes the outcomes, comparison rule, estimator and decision rule in writing so that what we see later cannot steer them.

## 1. Question and estimand

Did containerizing all residential trash in MN09 (West Harlem) reduce rats more than would have happened anyway?

Estimand: the proportional change in each rat outcome in MN09 over the official pilot year (June 2025 to May 2026) relative to a counterfactual built from comparable community districts that did not get the program. Reported as a percent change with a 90% range.

DSNY's 23% is a before/after change with no comparison area (source 3). Our main contribution is the counterfactual. We will reproduce DSNY's naive year-over-year number from the same data as a check (section 7).

## 2. The intervention (from official sources)

- Area: Manhattan Community District 9, all of it (sources 1, 2). Boundaries from NYC Planning's community district file.
- What: about 1,100 locked on-street "Empire Bins" assigned to individual buildings, emptied by automated side-loading trucks. Buildings with 31+ units were required to use them; 10 to 30 unit buildings chose Empire Bins or individual bins; 1 to 9 unit buildings were already under the citywide bin rule (source 2).
- When: installed over about five weeks, the last ones on June 1, 2025; service began June 2, 2025 for over 29,000 households (source 1). From June 1, 2025 all MN09 residential trash had to go in bins (source 2). Official pilot period June 1, 2025 to May 31, 2026 (source 3).
- Earlier, smaller step in the same district: an initial MN09 pilot from August 2023 covering 10 blocks and 14 schools (source 1). This touches a small part of the pre-period and would bias our estimate toward zero.

Treatment timing used here: pre-period ends March 2025; April and May 2025 (installation) are dropped; post-period is June 2025 to May 2026 (primary). An extended post-period through the latest complete month is secondary, and stops before any comparison district starts its own residential containerization (Brooklyn CD2 starts fall 2026, source 2/3; BK02 is dropped from the donor pool for any post month from September 2026).

### Co-interventions and threats we know about

| Change | Date | Who it affects | How we handle it |
|---|---|---|---|
| Citywide bin rule for 1 to 9 unit buildings | Nov 12, 2024 | Whole city | Common shock, absorbed by month effects |
| Residential food waste must be separated | April 2025 | Whole city | Common shock |
| Harlem Rat Mitigation Zone (more proactive inspections) | Jan 2023 (source 4) | Harlem, including MN09 and neighbours | Starts well before the window; RMZ-only comparison as a check (section 6) |
| Harlem "rat reduction" hot-spot work, $3.5M | April 2023 (source 5) | Harlem, centred on Hamilton Heights (in MN09) | In pre-period; flagged as possible differential trend |
| Publicity around the bins | 2025 onward | MN09 residents' reporting | Negative-control 311 outcomes (section 6) |
| Rats or reporting moving next door | 2025 onward | MN07, MN10, MN12 | These three are excluded from donors and analysed as a spillover check |

## 3. Data

All from NYC Open Data (Socrata), downloaded by `scripts/fetch.py`, with the download date and row counts written to `data/raw/MANIFEST.json`.

1. 311 Service Requests (erm2-nwe9): `complaint_type = 'Rodent'`, created 2016-01-01 onward. Fields: unique_key, created_date, descriptor, incident_address, community_board, borough, latitude, longitude.
2. 311 negative controls (same dataset, aggregated by community board and month): `Noise - Residential` and `HEAT/HOT WATER`.
3. DOHMH Rodent Inspection (p937-wjvj): all rows with inspection_date 2016-01-01 onward.
4. NYC Planning community district boundaries and 2020 Neighborhood Tabulation Areas (NTAs), plus 2020 Census population by NTA (for maps only).

Rows whose community board is missing or "Unspecified" are excluded. We report, by district and year, the share excluded, and check that MN09's share does not jump after June 2025. If a dataset's community board field is unusable, we assign districts by point-in-polygon from latitude and longitude and record that as a deviation.

## 4. Outcomes (both are primary; neither is chosen after the fact)

**O1, 311 rat sightings.** Monthly count per community district of Rodent complaints with descriptor "Rat Sighting", deduplicated to one per location per day (location = normalised incident address; if blank, latitude and longitude rounded to 4 decimals). Raw (not deduplicated) counts are a secondary version.

**O2, inspection rat activity.** Quarterly, per community district: of the distinct properties (BBL) that had at least one *initial* inspection in the quarter, the share whose *first* initial inspection that quarter found active rat signs (`RESULT = 'Rat Activity'`). Using only the first initial inspection per property per quarter means a property that gets many visits counts once, and compliance, baiting and clean-up visits (which follow a failure) never count. Quarters, not months, because counts per district are small. If the result codes differ from "Rat Activity / Passed / other", the mapping is written into `docs/deviations.md` before any post-period number is computed.

Secondary: all Rodent complaint descriptors; "Condition Attracting Rodents"; count (not share) of properties with active rat signs per quarter.

Known limits, stated now: 311 measures how often people report rats, not how many rats there are, and fewer bags on the curb could mean fewer rats seen at night without fewer rats. Inspections measure rats at properties, but which properties get inspected depends partly on 311 complaints, so if complaints fall the inspected pool changes. Neither outcome is a population count.

## 5. Comparison districts (rule fixed now, applied to pre-period data only)

Units: the 59 standard community districts. Joint interest areas (parks, airports) are excluded.

Donor pool: every district except MN09; MN07, MN10 and MN12 (adjacent, possible spillover); and any district with fewer than 10 deduplicated rat sightings per month on average in the pre-period (too noisy for monthly log ratios). BK02 is excluded from post months from September 2026.

Matched comparison set (primary): for each outcome, take each district's log outcome series over the pre-period window (O1: monthly, June 2022 to March 2025; O2: quarterly, 2022Q3 to 2025Q1), subtract its own pre-period mean, and compute the root-mean-square difference from MN09's demeaned series. The 10 donors with the smallest difference form the matched set. This matches on trend and seasonal shape, not level. The script writes the chosen districts to `outputs/matched_set.json` and that file is committed before any post-period estimate is computed. (O2 uses log of the share plus a 0.01 floor.)

Why June 2022 onward: 311 rodent complaints were unusual in 2020 and 2021, and the program's own effects start in 2025. A longer pre-period (2018 to 2019 plus 2022 onward, skipping 2020 and 2021) is a robustness check.

## 6. Methods

**Primary estimator (difference in differences).** For O1, a Poisson regression of monthly counts with district fixed effects, calendar-month fixed effects (one per month in the data, which absorbs seasonality and citywide shocks) and a single treatment indicator for MN09 in post months, fitted on MN09 plus the matched set. Effect = exp(beta) − 1. For O2, a binomial regression of quarterly counts (properties with rat activity out of properties inspected) with district and quarter fixed effects and the same indicator; effect reported as the proportional change in the odds and, for readability, the implied change in share at MN09's pre-period average.

**Uncertainty (one treated district).** With one treated unit, ordinary or clustered standard errors are not valid. We use placebos in space: run the identical procedure, including picking a fresh matched set of 10 from the remaining donors, pretending each donor district was treated in June 2025. The 90% range for MN09 is [estimate − 95th percentile of placebo estimates, estimate − 5th percentile of placebo estimates]. The one-sided placebo p-value is the share of districts (placebos plus MN09) whose estimate is at least as negative as MN09's. With about 50 donors the smallest possible p is about 0.02. The Poisson or binomial interval is also reported, labelled as within-district sampling noise only, because it understates the uncertainty.

**Secondary estimators.**
- Same regression with all donors instead of the matched set.
- Synthetic control: non-negative weights summing to 1 over donors, fitted to MN09's demeaned log series in the pre-period; effect is the average log gap in the post-period; same placebo inference.
- Longer pre-period (2018 to 2019 plus June 2022 to March 2025).
- Harlem-only comparison: MN09 against MN11 (East Harlem, in the Harlem RMZ, not adjacent). Reported, but with one comparison district it gets no placebo range of its own and is descriptive.
- Extended post-period through the latest complete month.

**Placebo and falsification tests.**
1. Fake dates: rerun the primary estimator on MN09 with pretend start dates of January 2019, June 2022, June 2023 and June 2024. Each uses a pre-period of the 33 months ending three months before the pretend start (skipping 2020 to 2021 months where they fall inside), and a 12-month post-period, truncated to end by March 2025. A real effect should be larger than these.
2. Fake districts: the placebo-in-space distribution above.
3. Negative-control outcomes: the same estimator on MN09's Noise - Residential and HEAT/HOT WATER complaints. If these also drop sharply, a fall in rat complaints may reflect reporting habits, not rats.
4. Spillover: the same estimator for MN07, MN10 and MN12 against the donor pool. A rise there would suggest rats or complaints moved rather than disappeared. Descriptive only.
5. Pre-trend check: an event-study version (one coefficient per quarter relative to 2025Q1) to look for MN09 drifting away from its comparison set before June 2025.

## 7. Detectable effect (computed before the real post-period is touched)

`scripts/power_check.py` uses only data through March 2025. It runs placebos in space at a pretend June 2024 start (10-month post-period) for every donor, and reports the spread of placebo estimates. The minimum detectable effect is about 1.6 times the standard deviation of those placebo estimates (one-sided 10% test, 50% power is 1.28 SD; we report both 50% and 80% power). This tells us in advance whether a 23% drop is even distinguishable from noise for each outcome. Its output is committed before the main analysis runs.

## 8. How results will be described (decided now)

- "Evidence the bins reduced X": the 90% range excludes zero, the placebo p-value is 0.10 or less, MN09's estimate is larger in size than all four fake-date estimates, and the negative controls show no comparable drop.
- "Consistent with a reduction but not distinguishable from what would have happened anyway": the point estimate is a reduction but any of those fails.
- "No sign of a reduction": the point estimate is near zero or an increase.
- If O1 and O2 disagree, we say so and do not pick one. O2 is closer to rats on the ground; O1 has much larger counts.
- Always reported next to each other: DSNY's naive year-over-year change recomputed from our data, the counterfactual change, and our estimate (the difference).
- No claim about rat numbers, only about complaints and inspection findings.

## 9. Maps of rat trends since 2018 (exploratory, not for publishing yet)

- Unit: 2020 NTAs, excluding park, cemetery and airport NTAs. Calendar years 2018 to 2025, plus 2026 to date labelled partial.
- Inspection map: per NTA-year, distinct properties with at least one initial inspection (denominator) and how many had active rat signs at their first initial inspection that year. Rates are shrunk toward that year's citywide rate with an empirical-Bayes beta-binomial (method of moments), so a neighbourhood with a handful of inspections is not shown as 0% or 100%. NTA-years with fewer than 30 inspected properties are shown hatched as "too few".
- 311 map: deduplicated rat sightings per 10,000 residents (2020 Census), same years.
- Change maps: 2018–2019 vs 2024–2025, as a ratio, highlighting only NTAs whose 90% interval for the change excludes zero (beta-binomial for inspections, Poisson for 311).
- 2020 inspections are known to be sharply reduced by COVID; 2020 is shown but flagged.

## 10. Reproducibility and review

- `scripts/fetch.py` (download), `scripts/build_panels.py` (district-month and district-quarter panels), `scripts/power_check.py`, `scripts/did.py` (primary and secondary estimates, placebos), `scripts/maps.py`. Unit tests in `tests/` for deduplication, first-initial-inspection logic and the estimator on synthetic data with a known effect.
- An independent reviewer that did not write the code reruns the pipeline from the raw files and recomputes every number in the write-up.
- Order of work: plan reviewed and tagged → data downloaded → panels built → power check and matched sets committed → main estimates → review → write-up.

## Sources

1. NYC Mayor's Office, "The Empire Bin Strikes Back Against Rats" (June 2, 2025): https://www.nyc.gov/mayors-office/news/2025/06/the-empire-bin-strikes-back-against-rats-next-phase-trash-revolution-begins-west
2. DSNY, M9 Containerization: https://www.nyc.gov/site/dsny/collection/containerization/m9-bins.page
3. DSNY, Manhattan 09 Containerization Pilot Results (Aug 21, 2026): https://www.nyc.gov/assets/dsny/downloads/collection/containerization/residential-containerization/m9-pilot-containerization-results-20260821.pdf
4. NYC Health, Rat Mitigation Zones ("Harlem became a Rat Mitigation Zone in January 2023"): https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/rat-mitigation-zones
5. CBS New York, "Rat action plan set to target Harlem-area hotspots" (April 24, 2023): https://www.cbsnews.com/newyork/news/rat-action-plan-set-to-target-harlem-area-hotspots

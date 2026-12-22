# Expansion plan: do the bins cut rat reports across seven more districts?

Status: v2, 2026-12-22. Version 2 (deviation 14) corrects the cause of the app gap, tightens the rule for new gaps and fixes the rebuild steps. No later data was seen in between. Written before any estimate of the bins' effect in these seven districts. Section 1 lists the later data that had already been seen or used. Frozen at the commit that merges this file to main. Later changes go in `docs/deviations.md`, with the date, the reason and what had been seen.

## 1. What had already been seen

- The West Harlem result (no evidence of a reduction). West Harlem is therefore left out here.
- All seven districts' data through September 2026, as comparison districts and on maps.
- Some data from October 2026 on, when Brooklyn 2's bins started going in:
  - The West Harlem study's longer check ran through October 2026. It left Brooklyn 2 out, but `outputs/results.json` holds an estimate for each of the other six, which had no bins yet.
  - Early draft maps, now replaced, included October to December 20, 2026 inside a 2026 total for each neighborhood.
  - The West Harlem study's data files in `data/derived` run into October or December 2026 for every district, and `scripts/design.py` reads them.

No Brooklyn 2 figure after September 2026 was read off or estimated, so its result is unknown, but this is not perfectly blind for that district. The other six had no bins in any of this data. This plan's own data file stops at September 30, 2026, and `scripts/expansion.py` refuses later months until the analysis is unlocked.

## 2. Question

Averaged over the seven districts, did the number of addresses reporting rats to 311 change in the first full year of the bins, compared with similar districts that did not have them? Each district counts equally.

## 3. Districts and dates

| Wave | District | What the city has said | First month counted |
|---|---|---|---|
| 1 | Brooklyn 2 | Large buildings had to use bins by October 15, 2026 [1]. First residential bin installed October 29, 2026, finished "by the end of fall" [2] | January 2027 (planned) |
| 2 | Bronx 2, Bronx 5, Queens 2 | Required by June 30, 2027, or when a bin is installed if earlier [3] | July 2027 (planned) |
| 3 | Manhattan 2, Brooklyn 8, Staten Island 1 | "Later in 2027"; no rule yet [4] | Not known |

The April 2026 announcement and the December 2026 rule do not conflict: the city named six districts for 2027, and the rule covers the first three.

**Not confirmed as of December 22, 2026:** that Brooklyn 2 is finished, and any date for wave 3.

**Start rule.** For each district, the start is the first full month after the later of:
- the legal deadline for its large buildings (the latest one in force, if the city moves it), and
- completion, meaning a DSNY or Mayor's Office release or web page that says installation in that district is finished. A forecast does not count. We use the completion date it gives, or else its publication date.

If no such statement appears within 6 months of the deadline, the deadline is used alone, or for Brooklyn 2 the city's forecast of the end of fall (December 21, 2026), which gives January 2027. A district with no legal deadline starts only on a completion statement.

Each date goes into `data/expansion_schedule.json`, with its source, and is committed before any later rat data is downloaded. A district whose first counted month would be after January 2029 is dropped, and we say so. The main test needs at least 5 districts; with fewer, there is no verdict.

Some Brooklyn 2 schools were due to get bins in fall 2025, before the main rollout. We found no confirmation of when.

## 4. Data and outcome

**Main outcome:** different addresses reporting a rat sighting to 311 in each district and month. The West Harlem study counted one report per address per day. That lets one persistent caller move a district, because the same address can count many times. The old measure is reported next to the new one.

**App gap.** The public data has no rat reports filed through the 311 mobile app from September 16, 2025 to July 28, 2026 (`scripts/app_gap.py`), most likely because the app was not taking them [5], so September 2025 to July 2026 is left out of every "before" period. The same rule applies to any new gap: if a channel (a value of `open_data_channel_type`) that carried at least 10% of citywide rat sightings in the 12 usable months before it has none, or under 5% of its usual daily number, for 14 days in a row, every month touched is left out for all districts, and the after period runs until it has 12 usable months. This check uses only citywide counts by channel and day, never districts. It is the one look at later rat data allowed before the result, and the months it finds are committed to the schedule file first.

Inspections are not part of this plan. The West Harlem study showed they are too noisy to help.

These are reports, not rats.

## 5. Method (`scripts/expansion.py`, `scripts/expansion_did.py`)

- **Before period:** 29 months ending 8 months before the start, minus March 2020 to December 2021 and the app gap. On the planned dates that leaves 20 months for Brooklyn 2 and 18 for wave 2. **Skipped:** the 7 months of sign-up and installation. **After period:** 12 usable months.
- **Comparison:** for each district, the 10 districts whose earlier month-to-month pattern was closest. Never used: West Harlem, the other six districts, the district's own neighbors, districts averaging under 10 a month, and any district that gets its first bin before the last wave's year ends. "First bin" means the first on-street Empire Bin for a residential building there, according to a DSNY or Mayor's Office page. School or business bins alone do not count. If only a season or a deadline is published, we use the first month of that season or the month the rule takes effect. The list goes in the schedule file, committed before the final download, and the code will not run without it.
- **Estimate:** for each district, its after/before ratio divided by that of its comparison group. This equals the West Harlem study's Poisson estimate. The overall effect is the simple average on the log scale.
- **Uncertainty:** the same calculation on 5,000 random sets of districts without bins, drawn from the same pool and given the real start dates. The one-sided p-value is (1 + the number of sets with an estimate at least as low) / 5,001. The 90% range is the estimate minus the 95th and 5th percentiles of those sets, on the log scale.

## 6. How the result will be described

**"Evidence of a reduction"** only if all of these hold:
1. the average is a drop of more than 5%;
2. p ≤ 0.05;
3. it stays a drop when any single district is left out;
4. heat complaints, which the bins cannot affect, do not show a drop too (their own one-sided p is above 0.05, same method).

If p ≤ 0.05 but another condition fails: **"reports fell more than chance would explain, but a check failed, so this does not count as evidence that the bins did it"**, naming the check.

If p > 0.05: **"no evidence of a reduction."**

We also say whether the 90% range excludes a 23% drop. That is only a reference size: the city's 23% was a raw year-over-year change that falls partly in the app gap, while this is a change relative to other districts.

**Also reported, but they do not decide:** each district alone; the old outcome; phone and web reports only; dropping the neighbors of all seven districts; all possible comparison districts instead of 10; and weighting by size.

**One main test, once,** when all waves have 12 usable months plus 2 months for late data. All data is downloaded at that point, in a separate copy of the repo so the West Harlem files stay as published: `fetch.py`, then `build_panels.py`, then the new-gap check in section 4, then `build_expansion_panel.py --src data/raw/sr311_rodent.csv.gz --through YYYY-MM`, then `expansion_did.py --unblind`. One progress report may come when waves 1 and 2 are ready. It gives estimates and ranges for those four districts, and no p-value or verdict.

## 7. What this can detect

Random sets of districts at fake dates (`outputs/expansion_power.json`), 12 months after, main outcome:

| Districts | Drop needed for a 50% chance | Drop needed for an 80% chance |
|---|---|---|
| 1 | 23% to 36% | 34% to 48% |
| 4 (waves 1 and 2) | 14% to 20% | 20% to 28% |
| 7 (all) | 11% to 15% | 17% to 22% |

In each cell the first figure uses 2018-2019 and the second 2023-2025, which was noisier. For the seven districts, the chance of meeting conditions 1 to 3:

| True drop | 0% | 10% | 15% | 20% | 23% | 30% |
|---|---|---|---|---|---|---|
| 2018-2019 | 5% | 36% | 64% | 86% | 94% | 100% |
| 2023-2025 | 5% | 28% | 50% | 74% | 85% | 99% |

The heat check can lower these by up to about 5 points. So this can probably catch a true drop of 23%, but would usually miss one of 10%.

Given the fake dates January 2018, July 2018 and January 2019, the same seven districts show 6% fewer reports, well within noise (p = 0.39).

The outcome, the 10-district match, equal weights and the 12-month window were chosen after seeing fake-date figures like these, never real effects. The alternatives gave similar numbers.

## 8. When

On the city's current dates, the four-district progress report could come around September 2028. The main result needs wave 3's dates: if those districts finish by December 2027, it could come around March 2029.

## 9. Known weaknesses

- The city chose the order, perhaps partly on trash or rat problems. The p-value treats the seven as if they were a random draw. Matching on earlier trends helps but does not remove this.
- For Brooklyn 2, the app gap falls between the before and after periods. For wave 2 it sits inside the before period, with four months after it. In August 2026 the app carried a slightly smaller share of rat reports than before, and that share ranges from 10% to 49% by district, so a lasting switch from the app or phone to the website could tilt the results. The app's rat form changed again on September 29, 2026 [5], and more changes are likely. The phone-and-web check speaks to this.
- Leaving out the gap makes the before periods lopsided by season. Brooklyn 2's has two Januaries to Augusts but only one September to December. This matters if districts have different seasonal patterns, and section 7 does not reproduce it exactly.
- More districts get bins from 2028, which shrinks the comparison pool. Removing 13 random districts barely changed section 7, but the real list may differ.
- Bins could change how people report without changing rats.
- Seven districts are few, so one unusual district matters. Condition 3 guards against that.

## Sources (city pages read December 22, 2026)

1. NYC Rules, "Containerization Requirements for Buildings Containing 10 or More Dwelling Units", effective August 7, 2026: https://rules.cityofnewyork.us/rule/relating-to-containerization-requirements-for-buildings-containing-10-or-more-dwelling-units/
2. Mayor's Office, October 29, 2026: https://www.nyc.gov/mayors-office/news/2026/10/mayor-mamdani-installs-brooklyn-s-first-residential-empire-bins-
3. NYC Rules, "Expansion of Containerization Program", effective January 13, 2027: https://rules.cityofnewyork.us/rule/dsny-proposed-rules-expanding-containerization-program/
4. DSNY press release 26-53, December 14, 2026: https://www.nyc.gov/site/dsny/news/26-053/dsny-publishes-final-rule-expand-containerization-three-bronx-queens-districts-next-spring
5. NYC 311 app, App Store version history, versions 5.23.0 (July 28, 2026) and 5.25.0 (September 29, 2026): https://apps.apple.com/us/app/nyc-311/id324897619

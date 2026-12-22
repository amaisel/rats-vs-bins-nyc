# Did West Harlem's street bins cut rats? (draft write-up, not for publishing)

Data frozen 2026-12-22 (data/raw/MANIFEST.json). Plan: docs/analysis-plan.md, tag plan-v3, written and reviewed three times before any data was downloaded for this study (earlier work had already downloaded and looked at some of it; see the README). Deviations: docs/deviations.md. Independent recomputation: docs/reviews/results-review.md.

This is not a blind analysis: Alex had already seen raw West Harlem numbers in an earlier project, and DSNY's published 23% drop was known to everyone.

## Answer

There is no evidence that the bins cut 311 rat reports more than happened anyway in comparable districts. The inspection estimate is slightly negative (−12% in odds), but the planned sensitivities sit near zero and the range runs from −76% to +35%. The study could only reliably detect large effects, so a modest real effect cannot be ruled out.

## What the numbers say

**DSNY's comparison, reproduced.** West Harlem (Manhattan Community District 9) had 366 deduplicated rat-sighting reports from June 2025 to May 2026, against 468 the year before: down 21.8% (raw counts 380 vs 491, down 22.6%; DSNY reported 23%). The 10 districts that most resembled West Harlem before the pilot fell 19.2% over the same two years. Most of the drop happened elsewhere too.

**Part of that drop appears to be missing data (found after the results; deviation 12).** Rat reports filed through the 311 mobile app are absent from the city's public data from September 16, 2025 to July 28, 2026, though the app kept carrying other complaint types, such as illegal parking and dirty conditions (`outputs/app_other_complaints.json`). It had carried about 30% of rat sightings. Counting phone and web reports only, West Harlem fell 2.4% in the pilot year instead of 21.8%, the 10 comparison districts rose 1.5% instead of falling 19.3% (19.2% in the frozen files; this check uses a second download), and the city fell 4.8% instead of 22.9%. Some app users probably switched to phone or web, so these smaller figures understate the real fall in reporting, and the larger ones overstate it. Reports were already falling before the gap: citywide, June to August 2025 was 15% below a year earlier, and 21% below in the comparison districts. West Harlem, though, was about flat (−1%) in those first three months of bins. We found no public explanation for the gap.

**311 rat sightings, against the counterfactual.** Compared with how West Harlem tracked those 10 districts from June 2022 to October 2024, the pilot year was 16% higher, with a 90% range of 21% lower to 68% higher (placebo p = 0.66, 52 placebo districts). Every sensitivity and secondary estimate lands on the same side, from +3% (synthetic control) to +32% (longer pre-period). All rodent reports: +20% (−13% to +67%); conditions attracting rodents: −8% (−47% to +36%). The planned verdict is "no sign of a reduction". The quarter-by-quarter estimates for West Harlem stay inside the range seen in placebo districts throughout, before and after the bins, so there is no pattern to read into them. That pre-trend check is weak: placebo bands are about ±0.3 to ±0.6 on the log scale, so it rules out only large divergences.

**The missing app reports do not change this answer.** West Harlem and its comparison districts relied on the app about equally (30% each), so the gap hits both. The same method on phone and web reports alone gives +14% (90% range −22% to +66%, p = 0.77), and on June to August 2025, before the gap, +29% (−14% to +94%).

**Inspections.** Among properties getting a first inspection each quarter, the share with active rat signs was 20.7% before the pilot. The estimate for the pilot year is 12% lower odds (about 18.7%), with a 90% range of 76% lower to 35% higher (p = 0.26). The planned sensitivities sit near zero (−5% to +4%). Synthetic control agrees with the primary (−23%, range −61% to +37%); the all-donor version (−4%) falls in "no sign of a reduction". The count of properties with active rat signs: −5% (−50% to +135%). Limited to properties that also had an inspection before the pilot (a planned check run after the other results were known): −13% in odds, 90% range −87% to +23% (p = 0.23). The point estimate and p match the primary, but this check has little bite here: 99.7% of West Harlem's pilot-year inspected properties were already inspected before, so any difference comes from the comparison districts. Inspection volume stayed within the placebo range (+9%, 90% range −40% to +493%), so the planned volume guard did not fire; this does not rule out a change in which properties were inspected. The planned verdict is "consistent with a reduction but not distinguishable from what would have happened anyway".

**Checks.**
- Heat complaints showed no change (0%), and mouse sightings −9% (p = 0.34).
- Residential noise complaints failed the planned check (−29%, p = 0.02). West Harlem's noise reports were flat, while its comparison districts rose 36% in a citywide jump in noise reports from September 2024. This looks like a citywide reporting or data change, not something in West Harlem. If anything, a reporting drop in West Harlem would have made rat reports look lower, not higher.
- Neighbouring districts showed no clear spillover: Upper West Side −10%, Central Harlem +11%, Washington Heights −7%, all ranges including zero.
- Fake start dates in 2018 and 2019 gave West Harlem estimates of +24% and +14% for 311 (log +0.22, +0.13), similar in size to the real estimate (+16%).

**How big an effect could this detect?** Using placebo districts at 2018 and 2019 fake dates, 311 reports would need to fall at least about 26% beyond the counterfactual for a 50% chance of a clear result, and about 39% for 80%. Inspections would need drops of about 73% and 83%. These figures are optimistic, because the decision rule adds other conditions; a check at recent fake dates (deviation 7) gives about 31% for 311. DSNY's 23% is below what 311 data can reliably separate from noise here.

**Context.** West Harlem had 454 deduplicated rat reports in 2024 against an average of 321 in 2016–2019, 19th highest of 59 districts. The pilot started after a high year, which can make a year-over-year drop look larger than any effect of the bins.

## Maps

- **311 rat reports** (`outputs/maps/rat_reports_change.png`, interactive version `rat_reports_map.html`): different addresses reporting rats, by neighborhood, for years ending in August 2018 to 2025. Exploratory. Between 2018–19 and 2022–23, 71 of 188 neighborhoods clearly rose and 3 clearly fell. From then to 2025, 21 of 187 clearly fell and 3 clearly rose. "Clearly" means more than normal year-to-year noise, not more than the rest of the city. Up to about 1 in 10 of these could be false alarms. They stop at August 2025 because of the missing app reports.
- **Inspections** (`inspections_by_year.png`, `change_2018_19_vs_2024_25.png`): still drafts, not ready to publish. They mix real change with changes in where the city inspects. The 311 panel in the second file, and `rat311_by_year.png`, are older drafts superseded by the map above; don't use them.

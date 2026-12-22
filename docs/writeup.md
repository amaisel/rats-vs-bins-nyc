# Did West Harlem's street bins cut rats? (draft write-up, not for publishing)

Data frozen 2026-12-22 (data/raw/MANIFEST.json). Plan: docs/analysis-plan.md, tag plan-v3, written and reviewed three times before any data was downloaded for this study (earlier work had already downloaded and looked at some of it; see the README). Deviations: docs/deviations.md. Independent recomputation: docs/reviews/results-review.md.

This is not a blind analysis: Alex had already seen raw West Harlem numbers in an earlier project, and DSNY's published 23% drop was known to everyone.

## Answer

There is no evidence that the bins cut 311 rat reports more than happened anyway in comparable districts. The inspection estimate is slightly negative (−12% in odds), but the planned sensitivities sit near zero and the range runs from −76% to +35%. The study could only reliably detect large effects, so a modest real effect cannot be ruled out.

## What the numbers say

**DSNY's comparison, reproduced.** West Harlem (Manhattan Community District 9) had 366 deduplicated rat-sighting reports from June 2025 to May 2026, against 468 the year before: down 21.8% (raw counts 380 vs 491, down 22.6%; DSNY reported 23%). The 10 districts that most resembled West Harlem before the pilot fell 19.2% over the same two years. Most of the drop happened elsewhere too.

**311 rat sightings, against the counterfactual.** Compared with how West Harlem tracked those 10 districts from June 2022 to October 2024, the pilot year was 16% higher, with a 90% range of 21% lower to 68% higher (placebo p = 0.66, 52 placebo districts). Every sensitivity and secondary estimate lands on the same side, from +3% (synthetic control) to +32% (longer pre-period). All rodent reports: +20% (−13% to +67%); conditions attracting rodents: −8% (−47% to +36%). The planned verdict is "no sign of a reduction". The quarter-by-quarter estimates for West Harlem stay inside the range seen in placebo districts throughout, before and after the bins, so there is no pattern to read into them. That pre-trend check is weak: placebo bands are about ±0.3 to ±0.6 on the log scale, so it rules out only large divergences.

**Inspections.** Among properties getting a first inspection each quarter, the share with active rat signs was 20.7% before the pilot. The estimate for the pilot year is 12% lower odds (about 18.7%), with a 90% range of 76% lower to 35% higher (p = 0.26). The planned sensitivities sit near zero (−5% to +4%). Synthetic control agrees with the primary (−23%, range −61% to +37%); the all-donor version (−4%) falls in "no sign of a reduction". The count of properties with active rat signs: −5% (−50% to +135%). Limited to properties that also had an inspection before the pilot (a planned check run after the other results were known): −13% in odds, 90% range −87% to +23% (p = 0.23). The point estimate and p match the primary, but this check has little bite here: 99.7% of West Harlem's pilot-year inspected properties were already inspected before, so any difference comes from the comparison districts. Inspection volume stayed within the placebo range (+9%, 90% range −40% to +493%), so the planned volume guard did not fire; this does not rule out a change in which properties were inspected. The planned verdict is "consistent with a reduction but not distinguishable from what would have happened anyway".

**Checks.**
- Heat complaints showed no change (0%), and mouse sightings −9% (p = 0.34).
- Residential noise complaints failed the planned check (−29%, p = 0.02). West Harlem's noise reports were flat, while its comparison districts rose 36% in a citywide jump in noise reports from September 2024. This looks like a citywide reporting or data change, not something in West Harlem. If anything, a reporting drop in West Harlem would have made rat reports look lower, not higher.
- Neighbouring districts showed no clear spillover: Upper West Side −10%, Central Harlem +11%, Washington Heights −7%, all ranges including zero.
- Fake start dates in 2018 and 2019 gave West Harlem estimates of +24% and +14% for 311 (log +0.22, +0.13), similar in size to the real estimate (+16%).

**How big an effect could this detect?** Using placebo districts at 2018 and 2019 fake dates, 311 reports would need to fall at least about 26% beyond the counterfactual for a 50% chance of a clear result, and about 39% for 80%. Inspections would need drops of about 73% and 83%. These figures are optimistic, because the decision rule adds other conditions; a check at recent fake dates (deviation 7) gives about 31% for 311. DSNY's 23% is below what 311 data can reliably separate from noise here.

**Context.** West Harlem had 454 deduplicated rat reports in 2024 against an average of 321 in 2016–2019, 19th highest of 59 districts. The pilot started after a high year, which can make a year-over-year drop look larger than any effect of the bins.

## Maps (outputs/maps, drafts)

- 311 rat reports per 1,000 homes by neighbourhood and year, 2018–2026 (2020 flagged, 2026 partial).
- Inspection failure share by neighbourhood and year, shrunk toward borough rates, with small samples hatched.
- Change from 2018–19 to 2024–25. 13 neighbourhoods pass a 10% false discovery rate for 311 (up to about 1 of those could be a false highlight). For inspections, the citywide failure share rose from about 11% to 20%, which likely reflects how inspections are targeted, so the absolute change map mostly shows that shift; the borough-relative panel is the informative one.

Not ready to publish: the inspection maps mix real change with changes in inspection practice, and the 311 maps measure reporting, not rats.

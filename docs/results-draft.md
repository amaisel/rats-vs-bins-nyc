# Results draft (not yet independently reviewed)

Data frozen 2026-12-22 (see data/raw/MANIFEST.json). Plan: docs/analysis-plan.md, tag plan-v3. Deviations: docs/deviations.md (1-8). Not a blind analysis: Alex had seen raw West Harlem numbers, and DSNY's 23% drop is public.

## Answer

No evidence that West Harlem's bins cut 311 rat sightings more than in comparable districts. Inspection results lean toward fewer rats but cannot be told apart from noise. The study can only reliably detect large effects.

## Numbers (outputs/results.json)

**Naive year-over-year (DSNY's comparison):** MN09 deduplicated rat sightings, June 2025 to May 2026 vs June 2024 to May 2025: 366 vs 468, -21.8% (raw counts 380 vs 491, -22.6%; DSNY reported -23%). The 10 matched comparison districts fell -19.2% over the same years.

**O1, 311 rat sightings (primary, matched DiD vs June 2022 to October 2024):** +15.6%, 90% range -21% to +68%, one-sided placebo p = 0.66 (52 placebo districts). Verdict: no sign of a reduction.
- Event study: MN09 rose relative to its comparison districts in December 2024 to February 2025 (+0.42 log) and drifted back toward zero over the pilot year; pre-trend check passed (0 of 4 quarters outside bands).
- Secondary and sensitivities all on the same side: all donors +16%, synthetic control +3%, extended post +12%, pre through March 2025 +15%, long pre-period +33%, Hamilton Heights removed +31%, raw counts +18%, no 2017-RMZ donors +20%. Only synthetic control's range is narrower (-31% to +40%).
- Clean fake dates for MN09: 2018 +0.22, 2019 +0.13 (log).

**O2, inspection active-rat-sign share (primary):** -12% in odds, 90% range -76% to +35%, p = 0.26. MN09 pre-period share 20.7%, implied pilot-year share 18.7%. Verdict: consistent with a reduction but not distinguishable from what would have happened anyway. Volume guard did not fire (+9%). Sensitivities range from +4% to -23% (synthetic control).

**Negative controls:** heat complaints 0% (p 0.42); mouse sightings -9% (p 0.34); residential noise complaints -29% (p 0.02), an unexplained fall in MN09 that suggests some change in reporting there.

**Spillover:** MN07 -10%, MN10 +11%, MN12 -7%; all ranges include zero.

**Power (planned check, clean 2018-2019 fake dates):** 311 needs about a 26% drop for 50% power and 39% for 80%; inspections need about 73%. A 23% drop is below what 311 can reliably detect.

**Context:** MN09 had 454 deduplicated rat sightings in 2024 against an average of 321 in 2016-2019, ranking 19th of 59 districts in 2024.

## Maps (outputs/maps, draft)

Inspection failure share rose citywide from about 10% (2018-19) to about 20% (2024-25), likely reflecting how inspections are targeted; the absolute change map is dominated by that. 311 change map: 13 neighbourhoods pass a 10% false discovery rate.

# Independent results review (rats / MN09 bins), 2026-12-22

**Verdict: the headline numbers reproduce from raw files with independent code, and the plan's decision rule was applied correctly (O1 "no sign of a reduction", O2 "consistent with a reduction but not distinguishable"). The write-up needs wording fixes before it is used: the noise negative control is described wrongly, and the O2 sentence overclaims.**

Reviewer code is in `review/`: own point-in-polygon, dedup, O2 panel, matching, DiD, and all placebo GLMs for O1 and O2. No project modules were imported.

## Findings

1. **[must fix] Noise negative control is misdescribed.** The draft calls −29% "an unexplained fall in MN09 that suggests some change in reporting there". MN09 residential-noise complaints did not fall: 550/month in the pre-period, 517 in the run-up, 531 in the pilot year (−3%). Its noise matched set went from 4,808 to 6,546/month (+36%), and citywide noise jumped from September 2024 (22k/month in early 2024; 45k in Sep 2024; 71k in Jan 2025). The estimate says MN09 missed a citywide surge in noise reports, which looks like a citywide reporting or data change. So noise is a contaminated control, not evidence of an MN09 reporting change. Also, if MN09 reporting *had* fallen, O1 (+16%) would be biased toward a reduction, so the null would be stronger, not weaker. Rewrite this, and keep the fact that it still fails the section 8 condition, as the plan requires.
2. **[must fix] "Inspection results lean toward fewer rats" overclaims.** The primary is −12% in odds (90% range −76% to +35%, p 0.26). The plan's sensitivities sit near zero: S1 +2%, S2 +4%, S3 −5%, S5 −5%, all-donor −4%. Only the primary and synthetic control (−23%) show reductions of more than 5%. Also, "Sensitivities range from +4% to −23% (synthetic control)": synthetic control is a secondary estimator, not a sensitivity. The sensitivities run from −5% to +4%.
3. **[should fix] "Only synthetic control's range is narrower" is false.** S1's range (−19% to +57%) is also narrower than the primary's (−21% to +68%). Drop "only", or list both.
4. **[should fix] Event-study wording.** "MN09 rose … (+0.42 log) and drifted back toward zero" reads like a pattern. The +0.42 is inside its placebo band (−0.45 to +0.46), as is every run-up and pilot-year quarter, and all are relative to Jun–Aug 2024. Say it is within placebo noise. Also say the pre-trend check is weak: the bands are about ±0.3 to ±0.6 log, so "0 of 4 outside" rules out only large divergences.
5. **[should fix] O2 model SE in results.json is wrong.** `model_se_within_district_only` = 0.0105 comes from `fit(scale="X2")` on a two-column binomial. Statsmodels returns scale 0.04 there, so the SE shrinks about 5x (unscaled SE 0.051). It is not in the draft. Fix it or drop it, here and in the other binomial entries.
6. **[minor] S5 is incomplete versus the plan.** The plan reruns "placebo inference and clean fake dates" without the RMZ donors, but only the placebo inference was rerun. The verdict does not change.
7. **[minor] "The study can only reliably detect large effects."** This is supported (O1: 26% for 50% power, 39% for 80%; O2: 73% and 83%). Give both power levels for inspections.
8. **[minor] Tie-break in first initial inspection.** `sort_values("date")` is not stable for same-timestamp inspections. This is why 4 of 2,827 O2 cells differ by 1 from mine (MN03, QN01, SI01; none in MN09). Address normalisation keeps hyphens (the plan says punctuation is removed), which gives 11 of 8,496 O1 cells off by 1. Both are immaterial.
9. **[minor] Maps.** The inspection change map still outlines 163 of 191 NTAs after deviation 8. I measure the citywide first-initial share at 11.4% in 2018–19 and 19.6% in 2024–25, so the map mostly shows the citywide shift and should not be shown as neighbourhood change. The borough-relative panel is the informative one. The 311 by-year panel does not flag 2020, which the plan requires.

Checked and fine: district assignment (59 CDs); quarter mapping (MN09 O2 panel identical to mine); donor screens and matched sets (identical; O1 10th vs 11th RMSE 0.2786 vs 0.2793); placebo loop excludes MN09 and the adjacent districts; intervals and one-sided p; fake-date windows; S1 and S2 windows; volume guard two-sided; field/polygon agreement ≥0.988 (MN09 0.994); `classify()` matches section 8. The MN09 shift from mobile to online 311 reports is citywide too.

## Headline numbers

| Number | Claimed | Recomputed |
|---|---|---|
| MN09 dedup, Jun25–May26 vs Jun24–May25 | 366 vs 468 (−21.8%) | 366 vs 468 (−21.8%) |
| MN09 raw | 380 vs 491 (−22.6%) | 380 vs 491 (−22.6%) |
| Matched-set YoY | −19.2% | −19.2% |
| O1 and O2 pools and matched sets | as in matched_set.json | identical |
| O1 DiD β / effect | 0.145 / +15.6% | 0.1446 / +15.6% |
| O1 placebo p / 90% range | 0.66 / −21% to +68% | 0.660 / −21.1% to +67.7% (all 52 placebo β within 0.001) |
| O1 clean fake dates (MN09) | 2018 +0.22, 2019 +0.13 | +0.215, +0.134 |
| O2 MN09 pre share | 20.7% | 20.69% |
| O2 β / effect | −12% odds | −0.1288 / −12.1% |
| O2 p / 90% range | 0.26 / −76% to +35% | 0.264 / −76.0% to +34.8% |
| O2 volume | +9%, guard off | +9.0% |
| Noise negative control | −29%, p 0.02, "fall in MN09" | input counts confirm MN09 flat (−3%) vs matched +36%; −29% is relative, not a fall |
| 2024 context | 454 vs 321, rank 19/59 | 454 vs 321.0, rank 19 |

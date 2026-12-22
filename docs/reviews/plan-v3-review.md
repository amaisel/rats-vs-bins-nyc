# Review of analysis-plan.md v3 (c241813) and fetch.py

Independent reviewer, 2026-12-22. I did not write the plan or code. I recomputed windows by hand. fetch.py was read, not run.

**Verdict: ready to freeze.** Nothing here lets results steer the analysis. Put should-fix items 1 to 4 in the tagging commit.

## v2 findings
- B1: resolved, correctly. v2's own suggestion, Jun 2015 to Oct 2017, would have left a 2-month gap.
- Resolved: B2, B3, B4, B5, B6, B8; C1, C3, C4, C5, C6. C2: the dedupe happens after download, which is acceptable.
- Partly: B7 (see 3) and B9 (see 7).

## Arithmetic (all correct)
- **O1, real design:** 29 pre months, Jun 2022 to Oct 2024 (7+12+10); 7 gap months, Nov 2024 to May 2025; 12 post. With S = Jun 2025, S−36 is Jun 2022 and S−8 is Oct 2024.
- **O1, fake dates:** for Jan 2018, pre is Jan 2015 to May 2017 and the gap is Jun to Dec 2017. For Jan 2019, pre is Jan 2016 to May 2018 and the gap is Jun to Dec 2018.
- **O2:** 9 pre quarters, 3 gap, 4 post. The fake-date pre-periods (Jan 2015 to Mar 2017, Jan 2016 to Mar 2018) are 27 months, which is 9 quarters.
- **Power:** −1.645 and −2.49 SD; ln 0.77 = −0.261.
- **Pre-trend rule:** null chance that 2 or more of the 4 quarters fall outside their bands is 0.052.

## Findings
1. **[should fix] Freeze tag name.** The tag is still `plan-v2` ("after a second review"). Use `plan-v3`.
2. **[should fix] Fake-date donor screens.** These set MN09's clean fake-date β, which is part of the decision rule. Say that:
   - the section 5 thresholds are recomputed on each fake date's pre-period;
   - MN07, MN10 and MN12 stay excluded;
   - if fewer than 10 donors pass, all that pass are used.
3. **[should fix] 95% check outcome.** The `community_board`/polygon check doesn't say what happens if it fails. Fix the response now, for example dropping that district from the negative controls.
4. **[should fix] Matched sets not stated.** Say whether S1 re-chooses the matched set, and which matched sets give the event-study bands.
5. **[minor] S3 buffer.** Broadway is about 45 m wide, so 30 m may miss geocoded far-side buildings. Check this before the post-period, or use about 60 m.
6. **[minor] S5 fallback list.** The 2017 zones probably touch more districts (MN01, MN02, BX01 to BX03). Prefer the boundary file.
7. **[minor] fetch.py records and coverage:**
   - only the combined `created_date_range`, not per-dataset minimums;
   - no NTA population or RMZ boundary file;
   - no `rowsUpdatedAt` for the GeoJSON files;
   - offset paging can skip rows, so log `count(*)` before and after.
8. **[minor] Descriptive edge cases:**
   - quarters that straddle the COVID cut are undefined for the contaminated dates;
   - S2's O2 window isn't given in pilot-aligned quarters.

## fetch.py
No new correctness bugs. The 4xx fail-fast, header guard, 429 retry and grouped `$order` look right.

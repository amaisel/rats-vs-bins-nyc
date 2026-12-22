# Review of analysis-plan.md (DRAFT v2) and scripts/fetch.py

Independent reviewer, 2026-12-22. I did not write the plan or the code. I checked sources 6, 7 and 8 with WebFetch and recomputed every window by hand. I did not run any Open Data queries.

**Verdict: fix first.** These are small wording and window fixes, about an hour's work. Three of them leave choices open that an analyst could make after seeing results.

## A. v1 findings
1 resolved (both 311 datasets, header check) · 2 resolved · 3 resolved · 4 **partly**: windows don't mirror the real design (B1, B2) · 5 **partly**: the formulas are right but "equivalently p ≤ 0.05" is false (B3) and the power-check windows are wrong (B4) · 6 resolved · 7 resolved · 8 **partly**: the guard is ambiguous (B6) · 9 **partly**: negative controls bypass point-in-polygon (B7) · 10 resolved · 11 **partly** (B5, B6) · 12 resolved · 13 resolved · 14 **partly**: NTA population still not fetched, CD/NTA/PLUTO ids unverified · 15 resolved.

## B. New findings

1. **[must fix] Fake-date windows don't match the real design.**
   - The real design uses a 29-month pre-period (Jun 2022 to Oct 2024, 7+12+10). It then leaves a 7-month gap (Nov 2024 to May 2025) before a 12-month post-period.
   - The fake dates instead use 33 months "ending 3 months before" the start, which leaves a 2-month gap. For Jan 2018 that is Feb 2015 to Oct 2017.
   - "Ending 3 months before" is also ambiguous. Section 7's Jan 2022 to Mar 2023 shows the intended reading, ending at start minus 3.
   - Fix: give every fake date the real shape, 29 pre months then a 7-month gap. Jan 2018 becomes Jun 2015 to Oct 2017. Jan 2019 becomes Jun 2016 to Oct 2018. State both windows explicitly.

2. **[must fix] O2 fake-date quarters are undefined.** Feb 2015 to Oct 2017 is not whole calendar quarters. Fix: use whole quarters, mirroring the real 9-quarter pre-period and 3-quarter gap. For Jan 2018 that is Jan 2015 to Mar 2017 pre (9 quarters), with Apr to Dec 2017 dropped. For Jan 2019, Jan 2016 to Mar 2018. Also add to the windows table that the O2 real-design gap is Sep 2024 to May 2025, not Nov.

3. **[must fix] "90% range excludes zero (equivalently p ≤ 0.05)" is not true with about 50 placebos.**
   - The range excludes zero when β < q05 (interpolated). With N=55, q05 sits between the 3rd and 4th order statistics, so up to 3 placebos can be ≤ β. That gives p = 4/56 = 0.071.
   - Fix: let p ≤ 0.05 decide, and report the range alongside it. Alternatively, take the range bound from the order statistic that matches p ≤ 0.05.
   - Also require the point estimate to be at least a 5% reduction for "evidence". Otherwise a tiny but "significant" effect fits no category cleanly. The −5% boundary currently falls in two categories.

4. **[must fix] The power check doesn't measure the real test.**
   - It uses a 15-month pre-period (Jan 2022 to Mar 2023) instead of 29 months.
   - It also uses a contaminated date. That is unnecessary, because the clean dates (Jan 2018 and 2019, with B1's windows) never touch the real post-period.
   - Fix: pool placebo β from both clean dates using the real window shape. State that the decision rule's other conditions make true power lower than this number.

5. **[must fix] The pre-trend condition is ambiguous.** "Last four pre-period quarters" leaves two questions open:
   - Does it include the reference quarter (Jun to Aug 2024, which is 0 by construction)?
   - Does it include the run-up quarters (Sep 2024 to May 2025)? There a decline is publicly known, so including them would make the check fail almost automatically.
   - Fix: name the quarters, for example Jun 2023 to May 2024, which is four quarters excluding the reference. Show run-up quarters only in the event study.

6. **[should fix] Thresholds left loose.**
   - The volume guard: make it explicitly two-sided, firing when volume β < q05 or > q95 of the placebo volume β.
   - "Less than half MN09's in size": write it as |β_nc| < 0.5·|β_MN09|.
   - Add an O2 donor minimum, for example ≥ 30 initially inspected properties in every pre-period quarter.
   - S2: say whether the matched set is chosen again on the longer pre-period. Recommendation: yes.
   - Give the log floor for zero monthly counts in matching.
   - Define the S3 rectangle edges, including whether frontages on Broadway, Amsterdam, 142nd and 153rd are in or out.

7. **[should fix] Negative controls use the `community_board` field.** That contradicts the point-in-polygon rule in section 3. Fix: allow the exception explicitly. Then check, on Rodent rows, that the field and the polygon assignment agree for MN09 and the donors, before any post-period number is computed.

8. **[should fix] "Clean" fake dates are clean only for MN09.** DOHMH's 2017 Rat Mitigation Zones (Grand Concourse, Bushwick/Bed-Stuy, Chinatown/East Village/LES) started inside the Jan 2018 and 2019 windows in several donor districts. Fix: say so, and run the fake dates again with those districts excluded as a sensitivity.

9. **[minor] Source checks.**
   - Source 6 matches: it gives the streets, includes Hamilton Place, and says the pilot joined M9 on Jun 1, 2025.
   - Source 7 supports a September 2023 start: first pickup Sep 15, 2023, bins installed "over the summer". Note the summer installation.
   - Source 8 confirms the split (erm2-nwe9 covers 2020 to present, 76ig-c548 covers 2010 to 2019). It does not give the split date. It also says each dataset will be kept "limited to 10 years". So record the minimum `created_date` per file in MANIFEST.
   - Section 0 says draft maps and code are "not available here". The handoff says they are in the zip under `rats/`. They aren't in this folder, so state where they are, or that they weren't reviewed.

## C. fetch.py
1. **[should fix]** If the first `paged_csv` call returns 0 rows, no header gets written. The append call then crashes with `StopIteration` on `next(csv.reader(...))`. Fix: always write the header, or treat an empty first file as an error.
2. **[should fix]** erm2-nwe9 updates daily, so offset paging can duplicate or skip rows. Fix: dedupe on `unique_key` after download, log the count, and record `rowsUpdatedAt` both before and after the download.
3. **[should fix]** `get()` retries 4xx errors (bad field or bad SoQL) 5 times with up to 155 s of backoff. Fix: fail fast on 4xx.
4. **[minor]** `$group` on the alias `month` couldn't be verified: the Socrata docs pages are missing their examples. Fix: group and order by `date_trunc_ym(created_date)` itself, which the docs list as valid in `$group`, or do a `$limit=5` dry run first. The ordering by group columns is otherwise correct.
5. **[minor]** `rowsUpdatedAt` is epoch seconds, which is the right unit. Negcontrol entries don't record it.
6. **[minor]** Add a sha256 for each file in MANIFEST. Close the file handle that is left open on line 58.

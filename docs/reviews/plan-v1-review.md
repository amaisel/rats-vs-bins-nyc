# Review of analysis-plan.md (DRAFT v1)

Independent reviewer, 2026-12-22. I did not write the plan or the code. Sources 1–5 were checked by WebFetch. No Open Data queries were run.

**Verdict: the design is sound, but don't freeze it yet.** Two problems would break it as written: pre-2020 311 data is missing, and MN09 was already declining inside the matching window. The power section and the decision rule also use different test levels.

1. **[must fix] The 311 dataset was split.** Since Dec 24, 2025, erm2-nwe9 holds only 2020 onward. 2010–2019 now sits in "311 Service Requests from 2010 to 2019". `fetch.py --since 2016` silently returns nothing before 2020. That kills the long pre-period, the Jan 2019 fake date and the 2018–19 maps. Fix: also fetch the 2010–2019 dataset (look up its id), check the schemas match, and record the overlap in the MANIFEST.

2. **[must fix] MN09 was already falling before treatment.** Source 1 (Jun 2, 2025) says MN09 rat sightings had "Declined for Six Straight Months" year over year, about Dec 2024 to May 2025. That run-up is inside the Jun 2022–Mar 2025 matching window, so donors get picked to copy it. If it was an early effect, the estimate is pulled toward zero. If it was a passing dip, regression to the mean biases it. Fix: pre-specify the primary pre-period end as Oct 2024, show Nov 2024–Mar 2025 in the event study, and keep the current window as a sensitivity. Section 0 should say this decline is public knowledge.

3. **[must fix] The 2023 pilot and the hot-spot work are the same blocks.** The Aug/Sep 2023 10-block, 14-school pilot is the Hamilton Heights pilot. It covers 142nd–144th and 146th–153rd Streets, Broadway to Amsterdam (DSNY Hamilton Heights page; CBS, Sep 13, 2023), and it joined the M9 pilot on Jun 1, 2025. The Apr 2023 hot-spot work centred on W 146th–147th (source 5). The plan's "biases toward zero" is unsupported, because the pilot changes the trend that matching uses. Fix: pre-specify a sensitivity that drops this polygon from MN09 in every period, and call the bias direction unknown.

4. **[must fix] Most fake dates aren't clean.**
   - The Jun 2022 post window contains the RMZ start (Jan 2023) and the hot-spot work.
   - Jun 2023 contains the pilot.
   - Jun 2024 contains the Nov 2024 rule and the run-up.
   - Also undecided: whether "skipping 2020–21" stretches the window to keep 33 months, and whether matched sets are re-picked at each fake date.

   Fix: pre-specify both. Treat contaminated dates as descriptive only, and base the decision rule on clean dates (Jan 2019, plus Jan 2018 if data allows).

5. **[must fix] The MDE math is wrong.** At one-sided α=0.10, the MDE is 1.28 SD at 50% power and **2.12 SD** at 80%, not 1.6. The decision rule also runs at a stricter level. The range [est − q95, est − q05] excludes zero only when est < q05, which is a one-sided p of about 0.05. At that level the MDE is 1.645 SD (50% power) and **2.49 SD** (80%). Fix: pick one α. Compute the MDE from the empirical placebo quantiles: 50% power = median − q05, 80% ≈ q80 − q05. A 23% drop is −0.26 on the log scale.

6. **[should fix] Placebo inference.** The interval formula and the p-value, (1 + #placebos ≤ est)/(N+1), are correct under additive log-scale error. Fix:
   - Compute on β, then exponentiate.
   - Name the quantile method, since there are only about 45 placebos.
   - Never use MN09 as a donor in any placebo.
   - Add an RMSPE-scaled p as a secondary, because district noise varies widely.

7. **[should fix] O2 quarters don't line up with treatment.** Dropping Apr–May leaves June alone in 2025Q2. Fix: use pilot-aligned quarters (Jun–Aug, Sep–Nov, Dec–Feb, Mar–May). Then post is exactly Jun 2025–May 2026 and Mar–May 2025 is dropped.

8. **[should fix] O2 selection.** Initial inspections are complaint-driven or proactive, and the data doesn't say which (source 4). If bins cut complaints, the high-hit-rate complaint inspections fall and the share drops with no change in rats. RMZ proactive sweeps also arrive in lumps. Fix:
   - Make inspected-property volume an outcome of its own, and flag O2 if volume moves differentially by a pre-set amount.
   - Add Rat Activity properties per 1,000 residential lots (PLUTO) as a secondary.
   - Add a sensitivity limited to properties also inspected in the pre-period.

9. **[should fix] Data quirks to pre-specify.**
   - Check the exact `inspection_type` and `result` values, their case and duplicate rows.
   - Missing or zero BBLs: fall back to BIN, then coordinates.
   - Community board formats differ ("09 MANHATTAN" in 311 against DOHMH codes), so make point-in-polygon the rule, not the fallback.
   - Set a data-freeze date and drop the last 2 months for reporting lag.
   - Fetch `status`, `resolution_description` and `open_data_channel_type` to check for channel shifts and 311's own duplicate closures.
   - Write down the address-normalisation steps.

10. **[should fix] Missing threats.**
    - The Nov 2024 rule isn't a common shock. Its effect scales with each district's share of units in 1–9-unit buildings, so check that share in PLUTO for MN09 against the matched set.
    - Add commercial containerization (food businesses Aug 2023, all businesses 2024; verify the dates), the Apr 1, 2023 set-out rule (source 5), and the Jun 1, 2026 "official NYC Bins" rule (source 2), which falls in the extended window.
    - Regression to the mean from how MN09 was chosen: compare its 2024 level with 2016–19.
    - Add Mouse Sighting as a near negative control.

11. **[should fix] Forking paths left in section 8.** Define:
    - "no comparable drop", e.g. negative-control placebo p > 0.20 and less than half of MN09's effect.
    - "near zero", e.g. |effect| < 5%.
    - what a failed pre-trend does: demote the result to "consistent with".
    - that the matched DiD rules over synthetic control and the all-donor version when they disagree.
    - whether the two co-primary outcomes get any multiplicity adjustment.

12. **[should fix] Section 2 promises an "RMZ-only comparison" that section 6 doesn't have.** Section 6 only compares MN09 with MN11. Either add an RMZ donor set, using DOHMH's RMZ boundaries rather than assumed ones, or drop the promise.

13. **[should fix] Maps.**
    - A change ratio's interval should exclude 1; work on the log ratio.
    - Poisson ignores overdispersion; use negative binomial.
    - With about 190 NTAs, about 19 will light up by chance at 90%. Use FDR or state the expected number of false highlights.
    - Simulate from the beta-binomial posteriors rather than using plug-in values.
    - Shrink toward the borough-year rate, not the city rate.
    - Label that RMZ sweeps make inspection rates incomparable across NTAs and across eras.

14. **[minor] fetch.py.**
    - The grouped negative-control query gets `$order=:id` from `paged_csv`. Socrata rejects that, so order by the group columns instead.
    - The NTA population file is in the plan but not fetched.
    - The CD id is unverified.
    - Record each dataset's `rowsUpdatedAt`.
    - The rodent and inspection queries otherwise match the plan.

15. **[minor] Program facts check out.** All of these match the sources: about 1,100 bins over five weeks, last ones Jun 1 and service Jun 2 for 29,000+ households, the 31+/10–30/1–9 unit rules, the 23% for Jun 2025–May 2026 against the prior year with no comparison area, BK02 "fall 2026", and the RMZ start in Jan 2023. Two additions: state that about half of 10–30-unit buildings chose Empire Bins, and run the DSNY replication on Jun 2024–May 2025 *including* Apr–May.

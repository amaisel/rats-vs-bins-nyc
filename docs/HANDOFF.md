# Handoff and status (Dec 22, 2026)

Goal: a study of rats and trash bins, plus maps estimating where rat problems have waxed and waned since 2018.
Question: did West Harlem's (Manhattan Community District 9) full street bins, June 2025, cut rats more than would have happened anyway?

**Were results seen before the plan? Yes, raw ones. No analysis plan is written yet.** An earlier session looked at raw West Harlem outcomes (below), and the maps here include West Harlem after June 2025. No causal estimate or comparison-district test has been run. The plan must disclose this and not call itself pre-registered.

## Where things are
- `maps/`: draft maps and the table behind them
- `code/`: `fetch.sh` + `jobs.txt` download the public data, `prep.py` cleans it and assigns neighborhoods, `maps.py` draws the maps
- `data/` is not committed; the code rebuilds it (see README)

## Done
- Data 2018 to Dec 20, 2026. 311 is split: 76ig-c548 (to 2019), erm2-nwe9 (2020 on). Inspections: p937-wjvj. Boundaries: 9nt8-h7nd, 5crt-au7u.
- Draft maps by 2020 neighborhood area, Jan-Nov only.

## What the data shows (raw, unadjusted)
| Jan-Nov | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 311 rat sightings | 16,430 | 16,008 | 15,296 | 23,279 | 25,161 | 24,035 | 24,102 | 19,107 | 17,209 |
| Initial inspections finding rats | 11.7% | 13.1% | 19.2% | 28.3% | 23.3% | 23.7% | 23.0% | 18.0% | 16.2% |

- Sightings rose in 149 neighborhoods and fell in 40 from 2018-19 to 2022-23, then fell in 147 and rose in 41 by 2025-26.
- The two measures agree only loosely across neighborhoods (rank correlation 0.35, then 0.32).
- From the earlier session, June-November 2024 to 2026: sightings -22% in West Harlem, -23% citywide. Inspections finding rats, zips 10027+10031: 17.3% to 15.6%; Manhattan 18.2% to 18.1%.

## State of the maps
Draft, not for publishing. Raw changes only. Large inspection swings (Kingsbridge +48 points, West Farms -47) probably reflect which buildings were inspected; not checked. No adjustment for reporting habits or small counts.

## Bin timeline (from web search summaries; nyc.gov is blocked in the cloud environment, so confirm at the source)
- Aug 2023 food businesses; Mar 2024 all businesses; Nov 12, 2024 buildings with 1-9 units (citywide)
- Hamilton Heights pilot from fall 2023, exact date not found: W 142-144 and 146-153, Broadway to Amsterdam. So West Harlem was partly treated before June 2025.
- June 2025: full district. Brooklyn CD2: installing by late Oct 2026. Bronx CD2, CD5 and Queens CD2: from Apr 2027.
- Harlem Rat Mitigation Zone (Manhattan CDs 9, 10, 11) got extra effort from 2023: a confounder.

## Known gaps
- All-311 counts for Jul-Sep 2018 have timed out so far, even as a single quarter. `maps.py` does not use them.
- 311 channel mix shifted in 2026 (mobile 9,118 to 3,415, online 10,298 to 13,551), so reporting itself may have changed.
- About 0.8% of complaints and 1.9% of inspections have no neighborhood.

## Exact next step
Write the analysis plan before any estimate: synthetic control or difference-in-differences for CD9, placebo tests on every other district, outcomes from both 311 and inspections, pre-June 2025 fit and detectable effect size first. Exclude or separately flag the pilot blocks and districts with bins. Then redo the maps using repeat inspections of the same building and shrinkage for small counts.

# Rats vs bins NYC

Did West Harlem's street trash bins cut rats more than would have happened anyway?

**Answer: there is no evidence that they cut 311 rat reports beyond similar districts.** In the first year of the full rollout (June 2025 to May 2026), West Harlem's reports ran 16% higher than predicted from how it had tracked 10 comparison districts between June 2022 and October 2024 (90% range: 21% lower to 68% higher). The comparison districts are the 10 non-adjacent ones whose earlier trends matched best. On a simple year-over-year basis, which uses a different baseline, reports fell 22% in West Harlem and 19% in those same 10 districts.

The inspection estimate is slightly negative (12% lower odds of finding active rat signs, 90% range 76% lower to 35% higher), but the planned sensitivity checks sit near zero (-5% to +4%). It is not distinguishable from no effect.

The study can only detect large effects. 311 reports would need to fall at least about 26% beyond similar districts for a 50% chance of a clear result, and at least about 39% for an 80% chance. A modest real effect can't be ruled out.

- [Write-up](docs/writeup.md): results, checks and limits
- [Analysis plan](docs/analysis-plan.md), frozen at commit [`eee1eec`](https://github.com/amaisel/rats-vs-bins-nyc/commit/eee1eec0cefcc930b5b58f41559a022a11bd36f7) (called `plan-v3` in the docs), and the [deviations log](docs/deviations.md)
- [Independent reviews](docs/reviews/) of the plan, results and write-up
- `outputs/results.json`: every bin-effect estimate. `review/`: the independent recomputation code, kept as a record (its paths are hardcoded and most scripts need the raw files).

**Status:** analysis finished and reviewed. The maps in `outputs/maps` are drafts and not ready to publish.

**Not a blind analysis.** Before the plan was frozen, earlier work had already downloaded this public data and looked at raw West Harlem numbers, including a simple comparison with the whole city (sightings down 22% against 23% citywide, June-November 2024 to 2026). It had also drawn draft neighborhood maps of changes from 2018-19 through 2025-26, and the city's published 23% drop was known. The session that wrote the plan had not seen those maps, and it wrote the plan before this study downloaded its own data. The early maps are in commit `35d993b`, which was added to git after the plan was frozen; the current study replaces them.

## Rerun

```bash
pip install -r requirements.txt
python3 -m pytest
python3 scripts/did.py            # estimates; rewrites outputs/results.json
```

`did.py` reads the committed panels in `data/derived` and `outputs/data_checks.json`, so it needs no download.

To rebuild from raw data:

```bash
python3 scripts/fetch.py
python3 scripts/s3_polygon.py          # optional; its output is committed
python3 scripts/build_panels.py
python3 scripts/build_panels.py --s3   # panels without the Hamilton Heights pilot area
python3 scripts/power_check.py
python3 scripts/did.py --matched-only
python3 scripts/did.py
python3 scripts/maps.py                # draft maps
```

These rebuild steps have not been rerun from this repo. The frozen raw files (about 170 MB) are not in git, and New York City revises its data, so a new download may not match exactly. The frozen street centerline file, used for one sensitivity check, was fetched separately (deviation 5); `fetch.py` now downloads it.

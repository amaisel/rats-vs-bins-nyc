# Rats vs bins NYC

Did West Harlem's street trash bins cut rats more than would have happened anyway?

**Answer: there is no evidence that they cut 311 rat reports beyond similar districts.** In the first year of the full rollout (June 2025 to May 2026), West Harlem's reports ran 16% higher than its comparison districts predicted, with a 90% range of 21% lower to 68% higher. Reports there did fall 22% year over year, but the 10 most similar districts fell 19%. Health inspections lean slightly toward fewer rats (12% lower odds, range 76% lower to 35% higher), which is also not distinguishable from no effect.

The study can only detect large effects: 311 reports would need to fall about 26% beyond similar districts for even a 50% chance of a clear result, and about 39% for an 80% chance. A modest real effect can't be ruled out.

- [Write-up](docs/writeup.md): results, checks and limits
- [Analysis plan](docs/analysis-plan.md), frozen at commit [`eee1eec`](https://github.com/amaisel/rats-vs-bins-nyc/commit/eee1eec0cefcc930b5b58f41559a022a11bd36f7) (called `plan-v3` in the docs), and the [deviations log](docs/deviations.md)
- [Independent reviews](docs/reviews/) of the plan, results and write-up
- `outputs/results.json`: every estimate. `review/`: the independent recomputation code.

**Status:** analysis finished and reviewed. The maps in `outputs/maps` are drafts and not ready to publish.

**Not a blind analysis.** Raw West Harlem numbers, the city's published 23% drop, and a first set of draft neighborhood maps covering 2025-26 had all been seen before the plan was frozen. Those first maps are in commit `35d993b`; the current study replaces them.

## Rerun

```bash
pip install -r requirements.txt
python3 -m pytest
python3 scripts/did.py            # estimates, from the panels in data/derived
```

To rebuild from raw data, run `scripts/fetch.py` and then `scripts/build_panels.py`. The frozen raw files (about 170 MB) are not in git, and New York City revises its data, so a new download may not match exactly. The street centerline file used for one sensitivity check was fetched separately (deviation 5).

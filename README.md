# Rats vs bins NYC

Did West Harlem's street trash bins cut rats more than would have happened anyway? This project tests the city's containerization claims with 311 complaints and health inspections, and maps where rat problems have risen and fallen since 2018.

**Status: early draft.** The data loads and there are draft maps of raw changes. There is no analysis plan or estimate of the bins' effect yet. Raw West Harlem numbers were looked at before a plan was written, and the plan will say so. See [docs/HANDOFF.md](docs/HANDOFF.md).

![Draft maps of changes in rat sightings and inspection findings](maps/draft-change-maps.png)

## Rebuild

```bash
pip install -r requirements.txt
bash code/fetch.sh data/raw      # several minutes, NYC Open Data
python3 code/prep.py data/raw
python3 code/maps.py data maps
```

`fetch.sh` prints `FAIL <file>` when a download times out. Rerun that line of `code/jobs.txt`.

## Data

NYC Open Data: 311 service requests (`76ig-c548` to 2019, `erm2-nwe9` from 2020), rodent inspections (`p937-wjvj`), 2020 neighborhood areas (`9nt8-h7nd`), community districts (`5crt-au7u`).

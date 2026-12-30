# Did West Harlem's trash bins cut rats?

**There's no sign of it in 311 reports. Rat reports fell in West Harlem, but they fell about as much in similar districts without the bins. And part of the fall everywhere is probably because the city's 311 app stopped taking rat reports.**

In June 2025 West Harlem became the first New York district to put all its household trash in bins instead of bags on the curb. A year later the city said rat sightings there were down 23%. The question is whether they fell more than they would have anyway.

## What I found

I compared West Harlem with the 10 districts whose rat reports had tracked it most closely before the bins. In the bins' first full year, its reports ran **16% above** what those districts predict, with a 90% range from 21% below to 68% above. When I ran the same test on 52 districts without bins, results that size were common.

![Left: West Harlem's quarterly rat reports against the number predicted from similar districts. Right: the same test on 52 districts without bins](../outputs/fig_main.png)

The chart also shows West Harlem running well above prediction (about 41%) in the seven months before the bins, then closer to it afterwards. I left those months out of the comparison, as planned in advance, because a new citywide bin rule started that November and the city had announced six straight months of falling rat sightings. The plan took that streak to be West Harlem's. It was citywide: from December 2024 to May 2025 reports fell 19% across the city but rose 7% in West Harlem. Running 41% above prediction is unusual: only 2 of the 52 districts without bins ran that high. Someone comparing only with those months could read the narrowing afterwards (about 18%) as a benefit. There is a case for that comparison, because the November 2024 rule applied both before and after the bins. I can't rule a benefit out, but the 90% range runs from a 42% drop to a 7% rise, 7 of the 52 narrowed at least as much without bins, and adding all of those months to the baseline still leaves West Harlem 9% above prediction (12% if the comparison districts are chosen again).

City rat inspections don't settle it either. They point slightly toward fewer rats, but the range is very wide (from 76% lower odds of finding signs to 35% higher).

**This doesn't show that the bins failed.** With one district, only a big effect would stand out: reports would have to fall about 40% more than in similar districts for an 80% chance of a clear result. A modest benefit could easily be hidden. It also says nothing about cleaner sidewalks, which the bins may well deliver.

## The 311 app probably stopped taking rat reports

While checking the city's numbers I found that the public data has no rat reports from the 311 app between September 16, 2025 and July 28, 2026. The app had carried about 30% of them. Other complaints kept coming through it. The app's [release notes](https://apps.apple.com/us/app/nyc-311/id324897619) say rat complaints were added on July 28, the day they reappear, so the app most likely wasn't taking them.

That makes the headline drops look bigger than they are:

| West Harlem, against a year earlier | All reports | Phone and web only |
|---|---|---|
| Bins' first year, June 2025 to May 2026 (the city's 23%) | −22% | −2% |
| January to July 2026 ([reported](https://humanprogress.org/new-york-city-reports-fewer-rat-sightings/) as 34%) | −34% | −10% |

*The first row counts one report per address per day. The second uses raw counts, as the news reports did.*

The real change is probably somewhere in between, because some people who used the app switched to the website. West Harlem and its comparison districts got about 30% of their reports through the app before the gap. Using phone and web reports alone gives a similar estimate: West Harlem is 14% above prediction (90% range: 22% below to 66% above).

## How far to trust this

- **Reports aren't rats.** They also depend on who calls 311, and new bins could change that.
- **One check failed.** Noise complaints, which bins shouldn't affect, rose citywide in late 2024 but not in West Harlem. That looks like a citywide change in reporting. Heat complaints, the other check, showed no change.
- **The comparison districts have more small buildings.** About 36% of their homes are in buildings with 1 to 9 units, against 8% in West Harlem. The November 2024 bin rule covers those buildings, so if it cut rat reports, it could hide some benefit of West Harlem's bins.
- **It wasn't a blind test.** I had seen raw West Harlem numbers before the plan was written. The [plan](analysis-plan.md) fixed the method before this study downloaded its data, and the [changes](deviations.md) are logged.
- **Some blocks had bins earlier.** A pilot in Hamilton Heights began in 2023. Leaving it out doesn't change the answer (31% above prediction).

## What's next

Seven more districts are due to get bins. I've written [the plan for testing them together](expansion-plan.md) before their results exist. All seven should be enough to catch a drop of about 20%. If the last three districts finish by December 2027, the main result could come around March 2029.

[Full results and checks](details.md) · [Independent reviews](reviews/), done by AI agents that hadn't done the work

*The December 30, 2026 correction updates the input snapshot and counts reports within districts. The headline estimate and conclusion hold. [Correction notes](deviations.md#december-30-2026-correction) · [Original write-up](https://github.com/amaisel/rats-vs-bins-nyc/blob/e58f906a658b33763e87b7e059bf8b2434b611f0/docs/writeup.md)*

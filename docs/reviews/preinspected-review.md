# Independent review: O2 restricted to pre-inspected properties (deviation 11)

Reviewer script: `review/preinspected_check.py` (panel built from data/raw with the earlier reviewer's own geocoding and quarter code; no project scripts used).

**Verdict: claims reproduce exactly. Text in deviations.md item 11 and the writeup sentence matches. No blocking problems; two minor notes.**

| Item | Claimed | Recomputed |
|---|---|---|
| Pre-period properties citywide | 141,915 | 141,915 (141,225 BBL-keyed + 690 fallback ids) |
| Donor pool / placebos | 52 | 52 (same districts) |
| Matched set | MN11, QN04, MN03, BK08, BX06, QN02, SI01, BK16, BK10, BX04 | identical |
| beta | -0.1339 | -0.1339 |
| Effect (odds) | -12.5% | -12.5% |
| 90% placebo range | -87% to +23% | -87.1% to +22.8% |
| One-sided p | 0.226 | 0.2264 (12/53) |
| Placebo betas | (52 in results.json) | max abs diff 8e-15 |
| MN09 post n / y | 4,765 / 677 | 4,765 / 677 (14.2%) |
| Writeup "-13%, -87% to +23%, p = 0.23" | | consistent rounding of the above |

Checks: the pre-period panel is identical with and without the restriction (by construction), so the donor screen and matched set are unchanged, as deviation 11 says. Matching on the full or restricted pre-period gives the same result.

Notes (not errors):
1. The restriction barely touches West Harlem: MN09 post-period goes from 4,780/681 to 4,765/677 (99.7% kept). "Much the same as the primary" is therefore close to mechanical for MN09; any difference comes from donors and placebos. The writeup could say the check has little bite here.
2. Placebo distribution is heavy-tailed on the upper side (q95 = 1.91 on the log-odds scale; BX11 +2.25, QN13 +2.09), which is why the lower end of the range (-87%) is wider than the primary's (-76%). The writeup's "much the same" is fair for the point estimate and p; the range is wider below and narrower above.
3. Minor wording: the prompt/results describe properties as "BBL", but 690 of 141,915 are fallback ids (BIN + coordinates) where BBL is invalid, the same rule as the primary panel. Harmless.

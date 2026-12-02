# Supplemental challenge set: pre-registration

Written **before** the cases were generated or run, and before any code change aimed at them (26 Nov 2026, code at commit `eb79a34`).
The locked benchmark (`bench/LOCK.json`, `fixtures/`) is not touched. Results are reported separately and are **not** added to benchmark numbers.

**Why.** The locked benchmark has no wrong-date case at all, and nothing about merged or truncated files. A wrong date is plausible-looking and
arithmetic cannot see it: it changes which month, tax year or goal a transaction counts in for a family member.

**Method.** Synthetic statements from the existing generator (layouts A, B, C, which have a running balance), seeds 70000+, 15 documents per case
(5 per layout) unless stated. The printed "Statement period" stays the original period even when a row date is altered (as a bank prints it).
Ground truth = the case definition below: **review** (a correct system must hold it back), **ready** (a correct system should let it through),
or **limit** (we expect to miss it, and say so). Outcome measured: held back (NEEDS_REVIEW or UNSUPPORTED) versus marked ready.

| ID | Case | Correct outcome | Prediction for current code (`full_fixed`) | Planned improvement |
|---|---|---|---|---|
| D1 | First row dated before the printed period (still in date order) | review | **miss** (order check cannot see it) | check dates against the printed period |
| D2 | Last row dated after the printed period (still in order) | review | **miss** | same |
| D3 | Year typo (one year earlier) on the first row | review | **miss** | same |
| D4 | Middle row dated out of order, inside the period | review | caught | none |
| D5 | Middle row given a wrong date that stays in order and inside the period | limit | miss | **none: not verifiable from the statement** |
| D6 | Day and month swapped on one row (only where the swap is a valid date) | review | partly caught | period check should add some |
| S1 | Two different accounts' statements merged into one PDF | review | caught | none unless missed |
| S2 | Last page removed from a multi-page statement | review | caught | none unless missed |
| S3 | Two pages in the wrong order | review | caught | none unless missed |
| S4 | One narration altered | limit | miss | none |
| C1 | Unaltered statement | ready | ready | must stay ready |
| C2 | Unaltered statement whose printed period is wider than its rows (e.g. month ends) | ready | ready | must stay ready |

Pass rule for any improvement: it may only convert **review**-expected misses into catches. It must add **zero** held-back documents on C1/C2 and
**zero** per-case differences on the locked benchmark's locked arm; any differences in other arms are reported.

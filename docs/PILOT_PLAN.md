# How WealthNest could test the product impact (hypotheses, not results)

Nothing here is measured. It is the plan for turning the benchmark into evidence.

## Hypotheses

| # | Hypothesis | Mechanism |
|---|---|---|
| H1 | Fewer wrong statement imports reach family net worth | Reconciliation stops imports whose numbers disagree with themselves |
| H2 | Fewer support tickets / re-imports about "my balance is wrong" | Errors are caught at import time with a reason, not discovered weeks later |
| H3 | More users get from "import" to "first linked account" | A visible, fixable "needs attention" state replaces silent failure or a dead end |
| H4 | Review workload stays tolerable | Most statements pass straight through (the benchmark's review rate is 41–44% on a deliberately hard synthetic mix; real mix unknown) |

The benchmark does **not** say how large any of these effects are on real statements.

## The two numbers WealthNest would watch

| Metric | Definition | How measured | Suggested threshold (agree before looking) |
|---|---|---|---|
| **Success: wrong imports marked ready** | Imports marked ready (including **human-reviewed** ones) whose date, amount or balance differs from the source PDF, per 1,000 statement imports | Human audit of a random, bank-stratified sample of ready imports; report the upper 95% bound | at most 5 per 1,000 |
| **Guardrail: review burden** | Share of imports held, split by reason; share of held imports finished or abandoned; median time to finish | Product analytics on the review screen (no statement content logged) | at most 20% held; most fixes under a minute |

**Sample size.** If no error is found in `n` audited files, the 95% upper bound on the error rate is about `3 / n`. Showing "at most
5 per 1,000" therefore needs about **600 audited files with no error**.

**Why human-reviewed imports are audited separately.** In our scripted test, a user who picks the wrong explanation and copies the
record question from the screen still gets a ready, wrong file in 20 of 21 missing-row cases ([`RESOLUTION_V2_RESULTS.md`](RESOLUTION_V2_RESULTS.md)). Only an audit
of real reviewed imports can say how often people do that. Stop rule: if reviewed imports are wrong more often than the target, remove
self-correction and keep held files held (or require a second source such as Account Aggregator data).

**What it would move** `[HYPOTHESIS]`: wrong statements avoided per 1,000 = 1,000 × share read wrongly today × share of those the checks stop.
Both shares are unknown on real statements; shadow mode measures them.

Both are **hypotheses to test**; nothing here estimates their value on real statements.

## One measured example of size (synthetic, one file)

In `fixtures/samples/3_missing_row_caught.pdf` the missing ₹1,43,554.84 salary understates money in by 16.4% (₹7,34,408.65 shown against ₹8,77,963.49).
The printed closing balance still matches, so a balance-only view looks right while income and cash-flow insights are wrong.
This is one planted defect, not a rate. The pilot measures how often real files do this.

## Pilot design (assumes WealthNest chooses to run it; not something this repo can do)

1. **Shadow mode first.** Run `statement_guard` alongside the existing importer on statements users *already consented to upload*,
   without changing what the user sees. Log only: status, flag codes, repair kinds, and (where the existing importer's output is
   available) agreement per field. No new data leaves the production boundary, and no statements are stored for the experiment
   beyond the existing retention policy.
2. **Audit sample.** Humans check a random sample (stratified by layout/bank) of statements marked READY and a sample marked
   NEEDS_REVIEW against the source PDF. This gives the number the benchmark cannot: the real **silent-error rate** and the real **false-alarm rate**.
3. **Go/no-go thresholds, set before looking** (suggested; WealthNest should choose): silent errors among READY ≤ 0.5% of
   statements (upper CI bound reported); false alarms ≤ 20%; median latency ≤ 1 s.
4. **Then an A/B**: new users randomised to (a) current flow, (b) guarded flow with the review screen. Primary metric:
   share reaching a first account with verified balances. Secondary: tickets per 1,000 imports, import abandonment, review completion time.
5. **Coverage report.** Share of real statements that land in `UNSUPPORTED` (image-only etc.). This decides whether OCR is the next investment.

## Public-information integration assumptions

- Accounts connected through the Account Aggregator framework arrive as structured FI data (the public ReBIT deposit schema carries
  a summary with current balance and a transactions list with narration, value date and reference). Statement PDFs are the
  **fallback path** for what AA does not deliver. `export.to_aa_like()` emits an illustrative record in that shape so downstream
  de-duplication and net-worth code would not care where a row came from. Field names and the DEBIT/CREDIT enum are **our assumption**;
  verify against ReBIT v2.0.0, and against WealthNest's internal schema, which this project has not seen.
- Cheap fit: a synchronous function call (10–70 ms median per file across our laptop runs) behind the upload endpoint, returning `{status, statement, flags}`.
  The review screen is the part that needs product design; `app/streamlit_app.py` is a working sketch of it.
- Security note: the parser runs in-process on untrusted PDFs with size/page/word caps. In production it should run in a sandboxed worker
  with a timeout and memory limit; this prototype does not provide that isolation.

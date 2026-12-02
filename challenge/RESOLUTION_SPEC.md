# Guided resolution: pre-registration

Written before the new resolution code, the reserved cases, or any run on them. Code at commit `d2a35c5` is the **current** version.

## What informed development (not reserved)
A probe of the current review card on the existing held-out and dev fixtures: accepting its one-click suggestion
("set this row to the amount the printed balances imply") turned **6 of 7 held statements with a missing row into READY with wrong data**
(8 of 9 altered-amount statements became ready and correct). The missing transaction was folded into the next row. Sample 3 behaves the same way.
Reason: a wrong amount and a missing transaction produce the same single break in the running balance; arithmetic cannot tell them apart.

## Proposed change
When the running balance breaks, show the line and the gap, list **every explanation that would make the statement add up**
(this line's amount differs · a transaction is missing above it · this line's balance is wrong · this line is repeated), pre-fill nothing,
and accept only a correction the user chooses, types from their bank record, and confirms; the same checks then run again.

## Reserved cases
Generated **only after the implementation is committed (frozen)**, with `bench.generator.make_fixture`, layouts A to H, seeds `900000 + 100*layout + k`,
per layout: 3 clean, 2 damaged text (`ocr_noise`), 3 row missing, 2 row duplicated, 3 amount altered (104 files). No change to code after they are generated.
Same layouts as before, new seeds: this tests the frozen code on unseen documents, not on unseen layouts.

Clarified while writing the scoring script (`bench/resolution_eval.py`), still before generation:
- layout index is A=0 to H=7;
- simulated users also use the two-balance card for statements that print no opening or closing balance, identically in both versions;
- after a dry run on the **development** files showed that those statements add the same number of ready files to both versions,
  results are reported separately for held files whose first problem is a **broken running balance** (the capability under test)
  and for all other held files.

## Measures (same files for both versions)
Simulated users act only through the review card (not the table editor); "bank record" = the generator's original ledger.

| User | What they do | Current version | Proposed version |
|---|---|---|---|
| Hurried | takes whatever the card offers in one action, without a bank record | clicks the suggestion | no such action exists, so the file stays held (true by design, not a performance result) |
| Informed | has the bank record and uses the card | clicks the suggestion only if it matches the record | picks the explanation that matches reality and types the true values |
| Typo | as informed, but one digit of the amount is wrong | not applicable (cannot type) | expected: stays held |
| Wrong explanation | types the balancing amount as "amount differs" when a row is actually missing | same as hurried | expected: **accepted and wrong** (a limit both versions share) |

Outcomes per file: ready and correct · **ready and wrong** · held. "Correct" = every date, debit and credit equals the original ledger.
Also: whether the card points at the right row, and for both extraction pipelines (`full`, `full_fixed`) on these files: wrong statements marked ready,
good statements held, and field accuracy.

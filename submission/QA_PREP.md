# 30-minute finalist presentation and Q&A

## Timing
| Min | Section | Slides |
|---|---|---|
| 0–3 | One line, then the app evidence | 1–2 |
| 3–6 | The problem and the strongest result | 3 |
| 6–9 | Our own failure: a held file "fixed" into a wrong one | 4 |
| 9–13 | **Live demo** (`DEMO_SCRIPT.md`) | 5 |
| 13–17 | Old card against new, including the failure that remains | 6 |
| 17–20 | What each step can and cannot see | 7 |
| 20–23 | Benchmark and the contribution of each part | 8 |
| 23–25 | The local-model test | 9 |
| 25–27 | Limits | 10 |
| 27–29 | Pilot | 11 |
| 29–30 | Close | 12 |

**Individual contribution:** `PENDING: write only what you personally built, decided and tested.` Rehearse: explain one check, one repair rule, the resolution logic and one failure from the code (`statement_guard/validate.py`, `recover.py`, `resolve.py`) without notes.

## The review step

**What did you change?** The earlier card read the break in the running balance and offered one repair: set that line to the amount the balances imply. When a line was actually missing, accepting it folded the missing money into the next line and every check passed. The new card lists each explanation that would balance, pre-fills nothing, and applies only what the user chooses, types and confirms.

**How did you find it?** By pressing our own button on files with a planted missing line and comparing the result with the ledger.

**What improved, with numbers?** 104 synthetic files generated after the code was committed; 56 held with a broken balance. A scripted user with no record who accepts the offer: old card 15 ready and wrong, new card 0. A scripted user with the record: old card 21 of 56 correct, new card 56 of 56.

**Isn't 56 of 56 and 15 to 0 true by construction?** Largely, yes, and say so. The scripts show what each screen *allows*: the new card has nothing to accept, and it can express a missing or repeated line. Whether people use it correctly is untested. That is why the pilot audits human-reviewed imports separately.

**What got worse?** Accepting the old suggestion also fixed 18 altered-amount files correctly without any record. Those now stay held. We traded some convenience for not writing guessed numbers into a family's accounts.

**Why 15 wrong for the old card in one row and 18 in another?** The last scripted user also types the two balances for statements that print none, which lets three more files finish. Both rows are the old suggestion being accepted.

**Can your new card still produce wrong data?** Yes. If a line is missing and the user types the balancing figure as "this line's amount", it passes: 18 of 21 cases. Printed totals stopped the other 3. The card shows that figure, so a careless user can copy it, and the confirmation tick is self-declared.

**Why show the figure at all?** It is what the user searches their bank record for. Hiding it is an option worth testing with real users; we have not.

**What would fix it properly?** A second source: the bank's own data through Account Aggregator, or a second statement covering the same days. Not built.

**Why not just ask the user to re-download the statement?** Often the better action, and "keep it held" is the default. The card exists for when the user can check the line.

## Accuracy
**How accurate is it?** On 100 held-out synthetic statements the locked pipeline read 87 correctly (95% interval 79–92). Dates, amounts and balances matched on 95%, 94% and 96% of 3,931 rows. Nothing says how it does on real bank files.

**0 wrong imports: do you really claim that?** No. "0 of 13 wrong readings and 0 of 15 defective statements were marked ready", upper bounds about 23% and 20%. The stronger sample is the simple parser: 68 of 68 wrong readings were held once checks were added (upper bound about 5%). The blind spots are real: descriptions, an in-order wrong date, changes that still agree, cancelling errors without a running balance.

**Isn't the benchmark circular, since you wrote the generator and the parser?** Partly. Truth is computed before drawing, the parser reads the PDF with a different library, four layouts were unseen and the run was locked. It still cannot represent real banks. That is why the pilot starts with consented real files in shadow mode.

**Your first baseline was weak.** Yes, 9/100; it assigned description words to number columns. We replaced it and disclose both; the replacement was written after seeing that score.

**Is 93/100 your number?** No. 87 is the locked headline. 93 comes after fixing two bugs the held-out run exposed, so it is tuned on that set.

## What extraction does and what checking adds
**Why is this more than a balance check?** A balance check on a bad reading only produces review work: the simple parser plus checks held 89 of 100 files. What makes it usable: learning columns from the page (32 → 67 correct), repairs only when balances on both sides confirm them (→ 87), naming the row with its source line, refusing unreadable or unanchored files, checking dates against the printed period, and a review step that does not invent the answer.

**Are the checks independent of the extraction?** They compare extracted values with other separately printed values (balances, totals, period). They do not read the page a second way, so an error that is consistent across those fields survives.

**Repair added 20 files. Is that real?** 13 of those were direction repairs on one layout that covered a parser bug in the locked run. Correct results, but not free accuracy.

## Where is the AI?
**Is this really AI?** The product path is document-layout analysis (columns learned from word positions) plus deterministic validation and bounded repair. No trained model. Say that first.

**Why no LLM?** We measured one. On 7 held-out files (qwen3:4b, local, CPU, one prompt written before the run) it read 1 fully correctly; amounts were right on 225 of 276 rows; it dropped 1 row and got 5 others so wrong they could not be matched; median 392 s per file. Our pipeline read all 7. Our checks held all 6 of its wrong files and passed the correct one.

**Isn't that an unfair test?** It is one small model, one prompt, 7 files. A larger or hosted model may do much better. The point that transfers: whatever reads the file, its numbers can be checked, and its answers should not be auto-accepted just because they balance.

**Where would AI add value?** Hypotheses we have not built: a second reader for scans or unfamiliar layouts, accepted only if it passes the same checks; a second reading to help decide between explanations; categorising descriptions, which needs its own labelled test.

## Review burden
**22% of good files held is a lot.** All 16 print no opening or closing balance. We chose not to import silently. The app can ask for two numbers: with the true values 16 of 16 passed (scripted). The real burden is unmeasured and is the pilot's guardrail.

**Could a user force a statement through?** Yes, by typing consistent numbers. It is logged and marked "human-reviewed" so later code can treat it differently, and the pilot audits those.

## Scope
**The brief says holdings and transactions.** We built bank transactions only. Holdings (mutual-fund CAS, demat) need their own checks, for example units × price = value and section totals; that is a hypothesis we have not built or measured.

**The app showed EPF passbook and insurance imports. Why not those?** Same idea, different invariants. The bank scope is tied to the app's "upload your bank statements" text and its "Import Bank statement" option.

**Supported layouts?** Text-layer bank statements with a table of dated rows: separate debit/credit columns, single amount with Dr/Cr or an indicator, with or without a running balance, summary boxes, wrapped descriptions, repeated headers, carry-forward lines, blank repeated dates, watermarks, Indian digit grouping, overdrafts. **Not supported:** scans, password-protected files, multi-account files (held), trailing-minus amounts, multi-line headers (these fail into review).

## Deployment
**How would we deploy it?** A function behind the upload endpoint, median under 50 ms per file in all our laptop CPU runs (11–42 ms), no GPU or key. Run it in a sandboxed worker with time and memory limits; the prototype does not isolate parsing. Output can be shaped like Account Aggregator deposit data; field names are our assumption.

**What would it move?** Unknown until measured. Wrong statements avoided per 1,000 = 1,000 × share read wrongly today × share of those the checks stop. Shadow mode measures both shares.

**Why 600 files?** To say "under 5 wrong per 1,000" with 95% confidence after seeing no errors, you need about 3 / 0.005 = 600 audited files.

**Privacy?** The demo keeps files in memory; production would follow your retention policy. No data goes to a third-party model.

## Live app
**What did you observe?** (1) The Investment tab says "upload your bank statements to get started" while the only link there is Add PAN; import sits under Bank Accounts → Add via statement import → Import Bank statement. (2) The Investment tab later showed "2 Statements are being parsed" with a refresh icon and no file names or progress. (3) At the mobile-number step, NPS and KFintech mutual funds were reported currently down. Also: PAN can be skipped, and other add-account screens list EPF passbook and insurance imports. **We did not see a file being chosen or a parsed result** and claim nothing about how files are read.

**How long did you use the app?** Answer truthfully. The first capture session spans about 16 minutes on screen plus a short follow-up; add only time you really spent.

**So what does your work add to their flow?** A proposed end state for "being parsed": each file ready or held, with the row and the reason, and a correction step that cannot silently invent the missing number.

## Limitations to volunteer
Synthetic only; no user study; bank transactions only; no OCR; single account; descriptions and in-order dates unverified; a confirmed wrong explanation passes; strict anchoring costs review; parsing not sandboxed.

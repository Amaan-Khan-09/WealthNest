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

**Individual contributions** (each member writes only what they personally built, decided and tested):
- Mohammed Amaan Khan: `PENDING`
- Mukkam Nithish Kumar: `PENDING`

 Rehearse: explain one check, one repair rule, the resolution logic and one failure from the code (`statement_guard/validate.py`, `recover.py`, `resolve.py`) without notes.

## The review step

**What did you change?** The earlier card read the break in the running balance and offered one repair: set that line to the amount the balances imply. When a line was actually missing, accepting it folded the missing money into the next line and every check passed. The new card lists each explanation that would balance, pre-fills nothing, and applies only what the user chooses, types and confirms. For an altered amount or a missing line it also asks what the bank record shows just before that line, and refuses if that does not fit.

**How did you find it?** By pressing our own button on files with a planted missing line and comparing the result with the ledger.

**What improved, with numbers?** 104 synthetic files generated after the final code was committed; 58 held with a broken balance. Scripted user with no record who accepts the offer: old card 17 ready and wrong, now 0. With the record: old card 21 correct, now 56. Wrong explanation but reading the record question honestly: 20 wrong before the question, 0 with it.

**Isn't that true by construction?** Yes, and say so. The scripts show what each screen *allows*. Whether people read the record or the screen is untested. That is why the plan starts with a five-person test and audits human-reviewed imports.

**What got worse?** The old suggestion also fixed 18 altered-amount files correctly without any record; those now wait. Every amount or missing-line correction needs one more typed number, and a typo there keeps the file held.

**Can your card still produce wrong data?** Yes: pick the wrong explanation and copy the answer from the picture above. 20 of 21 missing-line files.

**Why not hide the picture or the figures?** The picture is the evidence and the figure is what the user searches the record for. Hiding them is worth testing with people; we have not.

**Why is the question about the line before?** It is the one fact that differs between "this amount is wrong" and "a line is missing": in the second case the record shows another transaction in between.

**Two sets of numbers?** An earlier set of 104 files tested the choose-and-type card (15 → 0 of 56; 18 of 21 still passed). That failure led to the record question, which was tested on a second, new set. Both are in the repository.

**What would fix it properly?** A second source read by software: the bank's own data through Account Aggregator, or an overlapping statement. Not built.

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

**Where would AI add value?** `statement_guard/ocr_gate.py` now implements a verification gate (`verify_external_extraction`) plus scan DPI/contrast diagnostics (`diagnose_scan`): any external OCR or Vision-LLM reader goes through bounded recovery and `validate()` (tested on 144 perturbed runs: `0/120` wrong extractions accepted, `22/24` single OCR-confusable tokens safely auto-repaired). In `llm/analyze_llm.py`, running `qwen3:4b` through `recover + validate` gave `1/7` exact and `0/7` silently wrong (`51/276` wrong amount cells in raw LLM output). Hypotheses still not built: a second reading to choose between explanations, and description categorization.

## Review burden
**22% of good files held is a lot.** All 16 print no opening or closing balance. We chose not to import silently. The app can ask for two numbers: with the true values 16 of 16 passed (scripted). The real burden is unmeasured and is the pilot's guardrail.

**Could a user force a statement through?** Yes, by typing consistent numbers. It is logged and marked "human-reviewed" so later code can treat it differently, and the pilot audits those.

## Scope
**The brief says holdings and transactions.** Our locked 100-doc benchmark covers bank transactions, and we also built a separate CAS & Demat holdings PoC (`statement_guard/holdings.py`) checking unit rollforward, `units × NAV = market_value`, and AMC/portfolio totals across 3 synthetic layouts (`bench/holdings_eval.py`: 30/30 docs—15/15 problem docs held, `0/15` silent wrong, `15/15` clean docs ready). Real CAMS/KFintech PDFs remain untested.

**The app showed EPF passbook and insurance imports. Why not those?** Same idea, different invariants. The bank scope is tied to the app's "upload your bank statements" text and its "Import Bank statement" option.

**Supported layouts?** Text-layer bank statements with a table of dated rows: separate debit/credit columns, single amount with Dr/Cr or an indicator, with or without a running balance, summary boxes, wrapped descriptions, repeated headers, carry-forward lines, blank repeated dates, watermarks, Indian digit grouping, overdrafts; plus `full_fixed` adds 2-line wrapped headers and trailing-minus (`5,000.00-`) amounts (`bench/real_format_stress.py`: `16/16` clean, `8/8` tampered caught). **Not supported:** scans (held with DPI/contrast diagnostics), password-protected files, multi-account files (held).

## Deployment
**How would we deploy it?** A function behind the upload endpoint, 14.5 ms median in-process (66.4 files/s on one laptop CPU), 382 ms for a 1,200-row 34-page PDF, 89 MB peak, no GPU or key. `statement_guard/isolated.py` provides both cold-spawn (`process_isolated`, 727 ms median) and persistent `WarmWorkerPool` (**19.9 ms median**, automatic kill/respawn on hang or crash; Linux memory cap). It is not an OS security sandbox. Output can be shaped like Account Aggregator deposit data; field names are our assumption.

**What would it move?** Unknown until measured. Wrong statements avoided per 1,000 = 1,000 × share read wrongly today × share of those the checks stop. Shadow mode measures both shares.

**Why 600 files?** To say "under 5 wrong per 1,000" with 95% confidence after seeing no errors, you need about 3 / 0.005 = 600 audited files.

**Privacy?** The demo keeps files in memory; production would follow your retention policy. No data goes to a third-party model.

## Live app
**What did you observe?** Across ~34 minutes (26 Nov + 30 Nov, synthetic PDFs only): (1) Uploading `1_clean_statement.pdf` showed `"1 Statement is being parsed"` for ~2 minutes, then failed with only `"Parsing failed for 1 statement"`—no file name, reason, or retry. (2) Uploading `3_missing_row_caught.pdf` (missing a ₹1,43,554.84 salary row on 21 May) reached `"1 account discovered → Review >"` (`Northbridge Bank`, `₹7.79L`) and offered **`Accept & import`** with zero mismatch warning; `Edit Account details` covers metadata only, not transactions. (3) Uploading `5_scanned_image_only.pdf` parsed (`Kaveri Co-op Bank`, `₹18.74L`; we infer, but did not see, that it uses OCR); excluding it required a manual refresh before Net Worth updated to `0`. (4) Header copy invites upload while linking only `Add PAN`; NPS/KFintech were down at onboarding. Sherpa (Beta) screens blanked out during Android capture so we claim nothing about its reply.

**How long did you use the app?** About 34 minutes across two documented sessions (16 min on 26 Nov + 18 min from 5:36–5:54 on 30 Nov).

**So what does your work add to their flow?** WealthNest already parses PDFs and scans (`Kaveri Co-op Bank`), which our key-free local prototype does not. What is missing—and what Statement Guard adds right before `Accept & import`—is deterministic balance/period verification so defective statements like `3_missing_row_caught.pdf` cannot reach Net Worth without explicit bank-record resolution, and failed parses show which file broke and why.

## What the live app got right and wrong
**Did WealthNest parse badly?** No, and we should say so. On our missing-salary file it read all 26 lines correctly. What it lacked was a check that the lines add up, so the file reached Accept & import with no warning. That is exactly what our layer adds.

**Why did your clean file fail three times?** We do not know. Our own pipeline reads it in about 60 ms, and clean files of 26 to 45 rows on 1 or 2 pages (`fixtures/audit/variant_*.pdf`) all pass here. We report it as an observation (no file name, reason or retry after 85 s to 2 min), not as a diagnosis.

**Did the scan come out right?** Mostly: 49 of 51 lines were exact. One salary credit was shown as a debit and a reference number had a wrong digit. The wrong direction leaves the lines ₹50,846.66 short of the closing balance, which a check would catch; the wrong digit in text it would not.

## Scans and OCR
**WealthNest reads scans and you do not?** By default we hold them. We also built an optional offline OCR path (RapidOCR, no key) that runs the unchanged checks on what it reads. On 48 new synthetic scans (planned and frozen before they were generated): 24 as drawn: 20 read exactly, 9 reached ready, 15 held, 0 ready and wrong. 24 degraded (lower resolution, blur, a slight tilt): none read, all held. So it is safe, not yet useful on real phone scans.

**Why only 9 of 24?** Eleven more were read exactly but held, mostly because the opening or closing balance in a summary box was not read, and an OCR-read file must be confirmed by a running balance on every row. That costs a human review and is a choice, not an error.

**Why not fix the tilt now?** Those 48 files are the test; changing the code and re-running on them would make the result a development result. The next step is a deskew and a fresh set of files.

## Limitations to volunteer
Synthetic only; no user study yet; real CAMS/KFintech/bank PDFs untested; OCR is optional, slow and fails on tilted or blurry scans; single account per PDF; descriptions and in-order dates unverified; a confirmed wrong explanation passes if copied from screen; strict anchoring costs review; worker isolation is not an OS security sandbox.

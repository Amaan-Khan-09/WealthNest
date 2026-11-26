# 30-minute finalist presentation and Q&A

## Timing
| Min | Section | Slides |
|---|---|---|
| 0–2 | Problem and the app evidence | 1–2 |
| 2–5 | Result: what each part contributes | 3 |
| 5–7 | What we saw in the app, and what we did not | 4 |
| 7–11 | **Live demo** (`DEMO_SCRIPT.md`, then extras) | 5 |
| 11–15 | How it works; why more than a balance check | 6 |
| 15–19 | Where AI helps, measured | 7 |
| 19–23 | What the checks cannot see; benchmark design | 8–9 |
| 23–26 | Limits | 10 |
| 26–29 | Pilot | 11 |
| 29–30 | Close | 12 |

**Individual contribution:** `PENDING: write only what you personally built, decided and tested.` Rehearse: explain one check, one repair rule and one failure from the code (`statement_guard/validate.py`, `recover.py`) without notes.

## Accuracy
**How accurate is it?** On 100 held-out synthetic statements the full pipeline read 87 correctly (95% interval 79–92). Dates, amounts and balances matched on 95%, 94% and 96% of 3,931 rows. Nothing says how it does on real bank files.

**0 wrong imports: do you really claim that?** No. "0 of 13 wrong readings and 0 of 15 defective statements were marked ready", upper bounds 23% and 20%. The stronger sample is the simple parser: 68 of 68 wrong readings were held once checks were added (upper bound about 5%). And the blind spots are real: narration, in-order wrong dates, cancelling errors without a running balance.

**Isn't the benchmark circular, since you wrote the generator and the parser?** Partly. Truth is computed before rendering, the parser reads the PDF with a different library, four layouts were unseen and the run was locked. It still cannot represent real banks. That is why the pilot starts with consented real files in shadow mode.

**Your first baseline was weak.** Yes, 9/100; it assigned narration words to number columns. We replaced it, disclose both, and the replacement was written after seeing that score. The component breakdown on slide 3 uses the replaced baseline.

**Is 93/100 your number?** No. 87 is the locked headline. 93 comes after fixing two bugs the held-out run exposed, so it is tuned on that set.

## More than a balance check
**Why is this more than a balance check?** A balance check on a bad reading only produces review work: simple parser plus checks held 89 of 100 files and 52% of the good ones. What makes it usable: learning columns from the page (32 → 67 correct), repairs only when the balances on both sides confirm them (→ 87), naming the row with its source line, refusing unreadable or unanchored files, and checking dates against the printed period.

**Repair added 20 files. Is that real?** 13 of those were layout F direction repairs that covered a parser bug in the locked run. Correct results, but not "free" accuracy. After the fix, auto-repairs are from damaged text only.

## Where is the AI?
**Is this really AI?** The product path is document-layout analysis (columns learned from word positions) plus deterministic validation and bounded repair. No trained model. Say that first.

**Why no LLM, then?** We measured one. On 7 held-out files (qwen3:4b, local, CPU, one prompt written before the run) it read 1 fully correctly; amounts were right on 225 of 276 rows; it dropped 1 row and got 5 others so wrong they could not be matched; median 392 s per file. Our pipeline read all 7. Our checks, applied to the model's output, held all 6 wrong files and passed the correct one.

**Isn't that an unfair test of LLMs?** It is one small model and one prompt on 7 files; a larger or hosted model may do much better, and I would not generalise. The point that does transfer: whatever reads the file, its numbers can be checked against the statement.

**Where would AI add value?** A hypothesis we have not built: a model as a second reader for scans or layouts the rules cannot parse, accepted only if its output passes the same checks; and, separately, categorising narrations, which arithmetic cannot verify and which would need its own labelled test set.

## Review burden
**22% of good files held is a lot.** All 16 are statements that print no opening or closing balance. We could mark them "ready, first row unverified"; we chose not to import silently. The app can ask for two numbers: in a simulated test with the true values, 16 of 16 passed and were correct. Real users could mistype; a wrong number fails the checks. The real burden on real statements is unmeasured and is pilot metric 2.

**What does the user actually do?** One card: the source line, what we read, what the balances imply, the gap. They check the bank's record, confirm, and the checks run again; or the file stays held. Every edit is logged.

**Could a user "fix" a statement to force it through?** Yes, by typing consistent numbers; that is a human decision, logged and marked "human-reviewed" so downstream code can treat it differently.

## Supported layouts
Text-layer bank statements with a table of dated rows: separate debit/credit columns, single amount with Dr/Cr or an indicator, with or without a running balance, summary boxes, wrapped narrations, repeated headers, carry-forward lines, blank repeated dates, watermarks, Indian digit grouping, overdrafts. **Not supported:** scans, password-protected files, multi-account files (held), mutual-fund CAS, demat, EPF passbooks, trailing-minus amounts, multi-line headers (these fail into review).

**The app showed an EPF passbook import. Why not that?** The same method applies but needs its own invariants (contributions, interest, closing balance). We did not build or measure it, so we do not claim it. The bank scope is grounded in the app's own "upload your bank statements" text and its "Import Bank statement" option.

## Deployment
**How would we deploy it?** A function behind the upload endpoint, 10–40 ms median per file across runs on a laptop CPU, no GPU or key. Run it in a sandboxed worker with time and memory limits; the prototype does not isolate parsing. Output can be shaped like Account Aggregator deposit data; field names are our assumption, to verify against ReBIT v2.0.0 and your schema.

**Privacy?** Files stay in memory in the demo; production would follow your retention policy. No data goes to a third-party model in the product path.

## Live app
**What did you observe?** (1) The Investment tab says "upload your bank statements to get started" while the only link there is Add PAN; the route is Bank Accounts → Add via statement import → Import Bank statement. (2) The dashboard then showed "2 Statements are being parsed" with a refresh icon and no file names or progress on that screen. (3) At the mobile-number step, NPS and KFintech mutual funds were reported currently down. **We did not see a parsed result** and do not claim how files are read.

**So what does your work add to their flow?** A proposed end state for that "being parsed" line: each file ready or held, with the row and the reason, and a correction path that re-runs the checks.

## Limitations to volunteer
Synthetic only; no OCR; single-account bank statements; narration and in-order dates unverified; strict anchoring costs review; parsing not sandboxed.

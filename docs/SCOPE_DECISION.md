# Scope decision

**Decision:** Indian bank-statement PDFs (text layer), extracting opening balance, closing balance and
transaction rows (date, description, debit, credit, running balance), then reconciling them.

**Status: kept after a partial app audit (26 Nov 2026, v3.0.2).**

- **[OBSERVED]** The Investment tab says "upload your bank statements to get started" (`docs/audit/AUDIT_EVIDENCE.md`, observation 1). This supports keeping bank statements.
- **[OBSERVED]** The one investment "statement import" submenu captured listed only "Import EPF Passbook". The Bank Accounts import path was **not** captured.
- **[STORE LISTING]** The public listing mentions CAS and PPF/NPS/scheme statement PDFs and does not mention bank-statement PDFs.

**Update (follow-up session):** Bank Accounts → statement import offers **"Import Bank statement"**, and the dashboard showed "2 Statements are being parsed".
The bank scope is confirmed as a flow the app offers. The parsed result has not been observed.

**Earlier open risk, now resolved for availability only:** if the Bank Accounts import turns out not to accept bank PDFs, the prototype stays a *proposed* self-check, and a separate, separately measured
check would be needed for a supported type (see `docs/audit/PHONE_WALKTHROUGH.md`). The locked benchmark is bank-only and stays unchanged.

## Why bank statements (default)

| Reason | Basis |
|---|---|
| The brief names statement parsing first: "bank, mutual fund, demat … dozens of layouts … catches its own extraction errors" | Case brief, Sub-track C, problem 1 |
| Bank statements carry **redundancy we can verify against**: opening + credits − debits = closing, and a running balance on every row | Document structure (not a WealthNest claim) |
| That redundancy lets the system *measure its own errors* without human labels, which is the "catches its own extraction errors" half of the brief | Design argument |
| Holdings statements (MF/demat) have far weaker internal checks (a unit count × NAV ≠ anything printed on every row), so a self-check benchmark would be much shakier | Design argument |
| A family imports many accounts; one silently wrong import corrupts a *family-level* net worth, so the cost of a false "OK" is amplified | Brief: "family-level net worth", Smart Insights |

## What is in scope

- Text-layer PDFs, A4, one or several pages, one account per file.
- Layout variation: split debit/credit columns, single amount with Dr/Cr suffix, Dr/Cr indicator column, no
  running balance, several summary styles (inline, summary box, opening/closing rows, none), wrapped narrations,
  repeated page headers/footers, carry-forward rows, blank repeated dates, watermarks, Indian digit grouping,
  overdraft balances, and OCR-damaged text layers.
- Detection of source defects (a row missing or duplicated in the printed statement, an amount inconsistent with
  the printed balances).

## Explicitly out of scope (and routed to review, not guessed)

- **Image-only scans.** The core path does not read them. An optional offline OCR path exists (`requirements-ocr.txt`, `docs/OCR_RESULTS.md`); it is off by default and was not used for the locked benchmark. They
  return `UNSUPPORTED` with a reason. This is a deliberate fail-safe.
- Password-protected PDFs, files over 15 MB or 40 pages.
- Multi-account PDFs, foreign-currency statements, mutual-fund and demat statements.
- Real bank layouts: the benchmark uses invented banks and layouts. Generalisation to real statements is
  **unmeasured**.

## Claims we do not make

- Nothing about how the live WealthNest importer works internally. We report only what we saw on screen when uploading synthetic files
  (`docs/audit/AUDIT_EVIDENCE.md`). The "baseline" is our own reproduction of a straightforward parser.
- No claim that benchmark accuracy transfers to production statements.
- Product-impact numbers are hypotheses (see `docs/PILOT_PLAN.md`).

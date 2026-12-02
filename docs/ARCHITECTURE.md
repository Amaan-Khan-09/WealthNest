# Architecture

![architecture](img/architecture.png)

```mermaid
flowchart LR
  A[PDF in<br/>caps, encrypted, image-only] -->|ok| B[1 Extract<br/>words+coords, columns learned from data]
  A -->|unsupported| R
  B --> C[2 Normalize<br/>Decimal, dates, provenance]
  C --> D[3 Validate<br/>reconcile, chain, totals, dates]
  D --> E[4 Recover<br/>bounded, evidence-gated, logged]
  E --> D2[re-validate]
  D2 --> R{5 Route}
  R -->|READY / READY_AUTOFIXED| X[7 Export]
  R -->|NEEDS_REVIEW / UNSUPPORTED| U[6 Review<br/>evidence, explanations]
  U -->|typed from the bank record| D2
  U -->|cannot confirm| H[stays held]
```

## Modules

| File | Job |
|---|---|
| `statement_guard/money.py` | Exact `Decimal` money, Indian/Western digit-grouping check, Dr/Cr suffix, OCR-confusable repair, day-first dates |
| `statement_guard/models.py` | Pydantic: `Txn` (with page, bbox, raw tokens, source text), `Flag`, `Repair`, `Statement`, `Status` |
| `statement_guard/extract.py` | Word/line geometry; **robust extractor**; header lexicon; summary-box reader. Also holds the disclosed "naive" first draft |
| `statement_guard/baseline.py` | The straightforward baseline used in the benchmark |
| `statement_guard/validate.py` | Document- and row-level checks; sets the status |
| `statement_guard/recover.py` | Bounded repairs; each needs independent evidence and is logged in `Statement.repairs` |
| `statement_guard/review.py` | Apply a human's edits and re-run the *same* validation |
| `statement_guard/resolve.py` | For a broken running balance: list every explanation that would pass, apply only what the user chooses and types |
| `statement_guard/holdings.py` | Mutual-fund CAS & Demat holdings PoC: unit rollforward, `units × NAV = market_value`, AMC/portfolio totals |
| `statement_guard/ocr_gate.py` | Scan quality diagnostics (DPI, contrast/ink) + reader-agnostic verification gate (`verify_external_extraction`) |
| `statement_guard/isolated.py` | `process_isolated` (cold) and `WarmWorkerPool` (persistent worker with per-file timeout + crash/hang respawn) |
| `statement_guard/pipeline.py`, `cli.py`, `export.py` | Orchestration, CLI, JSON/CSV/AA-shaped export |
| `bench/` | Seeded generator, scoring, benchmark arms, injection/holdings/OCR-gate/real-format evals, lock, report, charts |
| `app/streamlit_app.py` | Demo and review UI (including family batch rollup and CAS Holdings PoC tab) |

## Which checks need what

| Check | Needs | Catches | Can still miss |
|---|---|---|---|
| opening + credits − debits = closing | opening and closing balance | any single amount, direction, dropped or duplicated row | two errors that cancel |
| running-balance chain | a balance column | all of the above, plus offsetting pairs; **localises the row** | an error that keeps every printed balance consistent |
| declared totals | totals printed on the statement | per-direction sums | cancelling errors within a direction |
| date order, missing fields, page-footer text inside a description | nothing | structural misreads | a wrong date that stays in order; a wrong description |
| anchor required | opening and closing found | statements we cannot anchor are never "ready" | costs false alarms (layout H) |

## Recovery rules (why it is not "guessing")

A repair is applied only when **both** hold: (1) the token was unreadable or the document is already shown to be OCR-damaged;
(2) an independent relationship in the document confirms exactly one candidate (balance chain on both sides of the row, or document
totals when there is no balance column). On a clean text layer a printed amount that disagrees with the printed balances is **not**
overridden: that is a source defect and goes to a human. Every repair is listed with its evidence and the status becomes
`READY_AUTOFIXED`, not `READY`.

## Design trade-offs

- **Strict anchoring vs. review load.** Requiring opening+closing means statements without them always need a human. Chosen because
  an unanchored first row cannot be verified.
- **OCR is optional and off by default.** Core path and benchmark need no OCR; image-only files return `UNSUPPORTED`. With `requirements-ocr.txt` installed, `ocr=True` reads the picture with offline OCR and runs the unchanged pipeline on it; an OCR-read file is ready only when a running balance confirms every row. Measured on 48 new scans in [`OCR_RESULTS.md`](OCR_RESULTS.md): 0 ready-and-wrong, 9 of 24 clean scans ready, no degraded scan read.
- **Pure geometry, no model.** Everything is deterministic and explainable in Q&A. An LLM/constrained-model fallback was considered and
  not built: it could not be benchmarked reproducibly without API keys, and the brief's question is about *catching* errors.
- **Evidence-gated repair vs. recall.** Repairs are conservative: some fixable documents go to review instead.

## Resolving a broken running balance

A wrong amount, a missing line, a wrong printed balance and a repeated line can all appear as the same break. So `resolve.explain()`
tries each explanation on a copy, reports which would pass every check, and **applies nothing**. The user picks one, types the values from
their bank record and confirms; `review.apply_table_edits()` then re-runs the same validation and logs the edit. "Keep it held" is the default.

For an altered amount or a missing line, `resolve.confirm_previous()` also requires the amount the bank record shows just before the
highlighted transaction. Limit: a user who picks the wrong explanation and copies that answer from the screen still gets a passing,
wrong statement. Measured in [`RESOLUTION_V2_RESULTS.md`](RESOLUTION_V2_RESULTS.md).

## Isolated parsing

`isolated.process_isolated()` runs the pipeline in a fresh interpreter with a time limit (memory cap on Linux only), costing about 727 ms median per file. `isolated.WarmWorkerPool` keeps a persistent worker subprocess across files with the same per-request timeout and automatic kill/respawn on hangs or crashes, bringing isolated execution to **19.9 ms median** (`results/load_test.json`). Neither is an OS security sandbox, and the Streamlit demo runs in-process.


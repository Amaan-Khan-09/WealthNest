# Statement Guard

WealthNest National Case Study Challenge 2026: **Product Engineering & AI → Sub-track C (AI), problem 1: statement parsing.**
A bank-statement PDF extractor that **checks itself**: it reconciles every number against the statement's own arithmetic, stops what does not
add up, and shows a reviewer the suspect row, the evidence and the reason.

> Synthetic data only. No real statement, account or WealthNest data is used anywhere. Nothing here claims how the live WealthNest importer behaves.
> Status of the submission: see [Open items](#open-items).

## Quick start

Tested on Python 3.14 / Windows 11.

```bash
pip install -r requirements.txt
python -m pytest -q                                   # 70 tests
python -m statement_guard.cli fixtures/samples/2_amount_mismatch_caught.pdf
streamlit run app/streamlit_app.py                    # demo + review flow (http://localhost:8501)
```

| Task | Command |
|---|---|
| Extract + verify one PDF | `python -m statement_guard.cli file.pdf [--mode full_fixed] [--json out.json] [--csv out.csv]` |
| Build fixtures (seeded) | `python -m bench.make_fixtures` (writes `fixtures/dev`, `fixtures/holdout`); `--check` verifies the lock |
| Run the benchmark | `python -m bench.run_eval --split holdout` (and `--split dev`) |
| Validator-only benchmark | `python -m bench.injection_eval` |
| Tables + per-case CSV | `python -m bench.report` → `results/RESULTS_TABLES.md`, `results/per_case_*.csv` |
| Charts + diagram | `python -m bench.charts` → `docs/img/` |
| Rebuild the deck PDF | `python submission/deck/make_assets.py && python submission/deck/build_deck.py` |

Pipeline modes: `naive` (disclosed first draft), `baseline`, `validated`, `full` (code frozen at the benchmark lock), `full_fixed` (default; includes two post-lock fixes).

## Result in one paragraph (held-out, 100 synthetic PDFs, 3,931 rows)

Adding the checks to a simple parser cuts **wrong readings marked ready from 68/68 to 0/68** but holds 89 of 100 files. Learning columns from
the page and repairing only what the balances confirm raises **correct readings from 32 to 87** and cuts review of good files from 52% to 22%
(all 16 are statements with no printed opening/closing balance; two typed numbers clear them in a simulated test). Wrong dates outside the printed
period, which balance checks cannot see, are held in a separate pre-registered challenge set (0/45 → 45/45; 0/30 clean files held). Not detected:
narration text, a wrong date inside the period and in order, cancelling errors without a running balance. A local 4B language model read 1 of 7 held-out files fully correctly (our pipeline 7 of 7); the same checks held all 6 of its wrong files. Synthetic data only; no OCR.
Read [`docs/RESULTS.md`](docs/RESULTS.md) before quoting any number.

## Demo (90 seconds)

`streamlit run app/streamlit_app.py`, then follow [`submission/DEMO_SCRIPT.md`](submission/DEMO_SCRIPT.md): **Two statements at once**, then sample **6** (switch pipeline
baseline → validated → full_fixed), then **2**. Fallback screenshots are in `docs/img/demo/`.

Extra evaluations: `python -m bench.decompose` · `python -m challenge.run --label after` · `python -m llm.run_llm --score` (re-scores saved local-model outputs).

## Repository map

```
statement_guard/   money.py  models.py  extract.py  baseline.py  validate.py  recover.py  review.py  pipeline.py  export.py  cli.py
challenge/         pre-registered date/merge/truncation set
llm/               local-model comparison (not in the product path)
bench/             generator.py  make_fixtures.py  metrics.py  run_eval.py  injection_eval.py  lock.py  report.py  charts.py  LOCK.json
app/               streamlit_app.py            demo + review UI
tests/             70 tests: money, validator (record-level error injection), PDF pipeline, robustness/fuzz, exports and CLI, reviewer fix, app smoke
fixtures/          dev/ holdout/ (generated)  samples/ (5 demo PDFs)
results/           eval_*.json  RESULTS_TABLES.md  per_case_*.csv  injection.json  summary.json
docs/              SCOPE_DECISION  ARCHITECTURE  RESULTS  REVIEW_NOTES  PILOT_PLAN  audit/ (checklist + evidence template)  img/
submission/        deck/slides.html (editable)  TeamName_Tech.pdf  unstop_form_draft.md  DEMO_SCRIPT.md  QA_PREP.md
```

## How the benchmark stays honest

- **Independent ground truth:** the generator builds a `Decimal` ledger first, then renders it with reportlab; the parser uses PyMuPDF.
- **Dev vs. held-out:** layouts E–H and the holdout seeds were never used to develop the parser.
- **Lock:** `bench/LOCK.json` stores fixture-truth and source hashes from before the holdout run, and lists every change made afterwards (including the replaced baseline).
- **Separate tests:** PDF-level results and record-level error injection are reported separately.
- **Denominators and intervals** everywhere; the tables are generated, not typed.

## Open items

Things only the team can supply. The package is **not ready to upload** until these are done:

1. **One capture left** (end of [`docs/audit/AUDIT_EVIDENCE.md`](docs/audit/AUDIT_EVIDENCE.md)): bank import is offered and a "being parsed" status was seen; the parsed result was not.
   Also say which two files were selected. The brief asks for at least 30 minutes of app use.
2. **Team name and any second member** (slide 1); rename `TeamName_Tech.pdf` and remove the DRAFT mark.
3. **Your individual contribution**: confirm it, then add it to the Q&A notes.
4. Rebuild the deck (`python submission/deck/build_deck.py`), re-check the PDF, upload on Unstop yourself.

Public repo: [github.com/Amaan-Khan-09/WealthNest](https://github.com/Amaan-Khan-09/WealthNest). Push local commits before submitting, so the repo matches the deck.

## Known limitations

Synthetic layouts only; text-layer PDFs only (no OCR); single-account bank statements; descriptions and in-order dates are not verified by arithmetic; in-process parsing of
untrusted PDFs is not sandboxed. See [`docs/RESULTS.md`](docs/RESULTS.md) and [`docs/SCOPE_DECISION.md`](docs/SCOPE_DECISION.md).

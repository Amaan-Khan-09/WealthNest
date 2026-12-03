# Statement Guard

WealthNest National Case Study Challenge 2026: **Product Engineering & AI → Sub-track C (AI), problem 1: statement parsing.**
A bank-statement PDF extractor that **checks itself**: it compares every amount and balance with the statement's own arithmetic, holds what does
not add up, shows the line, and lists every explanation that would fit **without picking one**. *Balancing is not the same as being right.*

> Synthetic data only. No real statement, account or WealthNest data is used anywhere. The only claims about the live WealthNest app are our own observations from synthetic uploads (`docs/audit/AUDIT_EVIDENCE.md`); nothing is claimed about how it works internally.
> Status of the submission: see [Open items](#open-items).

**Live demo:** https://statement-guard.streamlit.app/ (synthetic sample files; do not upload real statements). It may take a minute to wake if unused.

## Quick start

Tested on Python 3.14 / Windows 11.

```bash
pip install -r requirements.txt
python -m pytest -q                                   # 129 tests (1 needs OCR installed)
python -m statement_guard.cli fixtures/samples/3_missing_row_caught.pdf   # exit code 2 = held
streamlit run app/streamlit_app.py                    # demo + review flow (http://localhost:8501)
```

| Task | Command |
|---|---|
| Extract + verify one PDF | `python -m statement_guard.cli file.pdf [--mode full_fixed] [--json out.json] [--csv out.csv]` |
| Build fixtures (seeded) | `python -m bench.make_fixtures` (writes `fixtures/dev`, `fixtures/holdout`); `--check` verifies the lock |
| Strict integrity lock | `python -m bench.lock --strict` (hashes PDF words/coords, samples, harness, and truth) |
| Run the benchmark | `python -m bench.run_eval --split holdout` (and `--split dev`) |
| Independent HTML/CSS set | `python -m bench.independent_eval` → `results/independent_eval.md` (10 non-ReportLab PDFs; independent renderer, not a blind test) |
| Validator-only benchmark | `python -m bench.injection_eval` |
| CAS / Demat holdings PoC | `python -m bench.holdings_eval` → `results/holdings_eval.md` |
| OCR / VLM gate benchmark | `python -m bench.ocr_gate_eval` → `results/ocr_gate_eval.md` |
| Real OCR on scans (optional) | `pip install -r requirements-ocr.txt` then `python -m bench.ocr_eval` → `docs/OCR_RESULTS.md` |
| Our pipeline on the files we uploaded to the app | `python -m bench.app_comparison` → `results/app_comparison.md` |
| Real-format stress suite | `python -m bench.real_format_stress` → `results/real_format_stress.md` |
| Tables + per-case CSV | `python -m bench.report` → `results/RESULTS_TABLES.md`, `results/per_case_*.csv` |
| Charts + diagram | `python -m bench.charts` → `docs/img/` |
| Review card: three versions | `python -m bench.resolution_eval_v2` (first set: `bench.resolution_eval` → `bench.resolution_report`) |
| Speed and memory | `python -m bench.load_test` → `results/load_test.json` |
| Hands-on test with people | `python -m bench.make_user_test`, see `submission/USER_TEST.md` |
| Rebuild the deck PDF | `python submission/deck/make_assets.py && python submission/deck/build_deck.py` |

Pipeline modes: `naive` (disclosed first draft), `baseline`, `validated`, `full` (code frozen at the benchmark lock), `full_fixed` (default; includes two post-lock fixes).

## The review step (104 synthetic files generated after the final code was committed)

Of 58 held files with a broken running balance, a scripted user with no bank record who accepts what the card offers got **17 ready-and-wrong files
with the earlier card and 0 now**; with the record, correct resolutions went from 21 to 56. The card also asks what the record shows just before the
line: a scripted user who picked the wrong explanation but answered from the record got 0 wrong files (20 without the question). One who **copies the
answer from the screen** still gets 20. The cost: one more typed field, and 18 files the old suggestion fixed correctly now wait. Scripts, not people.
Details: [`docs/RESOLUTION_V2_RESULTS.md`](docs/RESOLUTION_V2_RESULTS.md); the earlier step: [`docs/RESOLUTION_RESULTS.md`](docs/RESOLUTION_RESULTS.md).

## Benchmark in one paragraph (held-out, 100 synthetic PDFs, 3,931 rows)

Adding the checks to a simple parser cuts **wrong readings marked ready from 68/68 to 0/68** but holds 89 of 100 files. Learning columns from
the page and repairing only what the balances confirm raises **correct readings from 32 to 87** and cuts review of good files from 52% to 22%
(all 16 are statements with no printed opening/closing balance; two typed numbers clear them in a simulated test). Wrong dates outside the printed
period, which balance checks cannot see, are held in a separate pre-registered challenge set (0/45 → 45/45; 0/30 clean files held). Not detected:
narration text, a wrong date inside the period and in order, cancelling errors without a running balance. A local 4B language model read 1 of 7 held-out files fully correctly (our pipeline 7 of 7); the same checks held all 6 of its wrong files. Synthetic data only; no OCR.
Read [`docs/RESULTS.md`](docs/RESULTS.md) before quoting any number.

## Demo (90 seconds)

`streamlit run app/streamlit_app.py`, then follow [`submission/DEMO_SCRIPT.md`](submission/DEMO_SCRIPT.md): sample **1**, then **Two statements at once**, open the held
file, add the missing salary line from the record, and see what changed. Fallback screenshots are in `docs/img/demo/`.

Extra evaluations: `python -m bench.decompose` · `python -m challenge.run --label after` · `python -m llm.run_llm --score` · `python -m llm.analyze_llm`

## Repository map

```
statement_guard/   money.py  models.py  extract.py  baseline.py  validate.py  recover.py  review.py  resolve.py  holdings.py  ocr_gate.py  isolated.py  pipeline.py  export.py  cli.py
challenge/         pre-registered date/merge/truncation set
llm/               local-model comparison and failure taxonomy (not in the product path)
bench/             generator.py  make_fixtures.py  metrics.py  run_eval.py  injection_eval.py  holdings_eval.py  ocr_gate_eval.py  real_format_stress.py  lock.py  report.py  charts.py  LOCK.json
app/               streamlit_app.py            demo + review UI (batch family rollup + CAS PoC tab)
tests/             129 tests (1 needs OCR installed): money, validator, PDF pipeline, robustness/fuzz, exports/CLI, resolution, holdings, OCR gate, real formats, app smoke
fixtures/          dev/ holdout/ (generated)  samples/ (6 demo PDFs)  audit/
results/           eval_*.json  RESULTS_TABLES.md  per_case_*.csv  injection.json  holdings_eval.*  ocr_gate_eval.*  real_format_stress.*  llm_taxonomy.md  summary.json
docs/              SCOPE_DECISION  ARCHITECTURE  RESULTS  RESOLUTION_RESULTS  REVIEW_NOTES  PILOT_PLAN  audit/ (evidence)  img/
submission/        deck/slides.html (editable)  BalanceLens_Tech.pdf  REQUIREMENTS_CHECKLIST.md  unstop_form_draft.md  DEMO_SCRIPT.md  QA_PREP.md
```

## How the benchmark stays honest

- **Independent ground truth:** the generator builds a `Decimal` ledger first, then renders it with reportlab; the parser uses PyMuPDF.
- **Dev vs. held-out:** layouts E–H and the holdout seeds were never used to develop the parser.
- **Lock:** `bench/LOCK.json` stores fixture-truth and source hashes from before the holdout run, and lists every change made afterwards (including the replaced baseline).
- **Separate tests:** PDF-level results and record-level error injection are reported separately.
- **Denominators and intervals** everywhere; the tables are generated, not typed.

## Open items

Things only the team can supply. The checklist with sources is [`submission/REQUIREMENTS_CHECKLIST.md`](submission/REQUIREMENTS_CHECKLIST.md).

1. **Register on Unstop** (the listing shows a registration deadline of 06 Dec 26, 12:00 AM IST).
2. Team BalanceLens: check both members are in the Unstop team. After any slide edit, rebuild with `python submission/deck/build_deck.py`.
3. Your individual contribution (Q&A notes). Rewrite deck text in your own words where needed.
4. Push the commits, check the public link and CI, upload on Unstop.
5. Optional but valuable: the one app capture at the end of [`docs/audit/AUDIT_EVIDENCE.md`](docs/audit/AUDIT_EVIDENCE.md).

Public repo: [github.com/Amaan-Khan-09/WealthNest](https://github.com/Amaan-Khan-09/WealthNest).

## Known limitations

Synthetic layouts only (including 24 M1–M4 real-format stress PDFs); locked bank benchmark covers bank transactions only, while `holdings.py` covers 3 synthetic CAS/Demat layouts (`30/30` benchmark) separately; text-layer PDFs only (no bundled OCR engine, though `ocr_gate.py` verifies external OCR/VLM output); single account per PDF; descriptions and in-order dates are not verified; a user who picks the wrong explanation and copies the record question from the screen can pass a wrong file; no user study yet; `WarmWorkerPool` provides process/timeout isolation (19.9 ms median) rather than an OS security sandbox.
See [`docs/RESULTS.md`](docs/RESULTS.md) and [`docs/SCOPE_DECISION.md`](docs/SCOPE_DECISION.md).

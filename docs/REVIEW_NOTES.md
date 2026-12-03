# End-to-end review: what was verified, what was found, what changed

## Verified
| Check | Result |
|---|---|
| Fresh `git clone` of the pushed repo → `pytest`, `bench.make_fixtures --check`, CLI | all pass from a clean checkout |
| Static analysis (`ruff`: pyflakes, bugbear, simplify, pyupgrade) | no logic bugs; dead variables removed |
| Fuzz: 162 corrupted / truncated / adversarial PDFs × 5 modes (810 runs) | found 1 crash (below); slowest run 0.11 s |
| Scored fuzz: 792 byte-mutated statements vs ground truth | **0 imported-but-wrong**; 270 routed to `UNSUPPORTED`, 389 to review |
| Benchmark regression after every change: dev (56) + holdout (100) × 5 arms = 780 case/arm results | **0 differences** vs the saved results, incl. the locked arm |
| Real Streamlit server | `/_stcore/health` and `/` return 200; Streamlit test harness drives samples, reviewer fix, pipeline switch, deep link |

## Found and fixed
| # | Finding | Severity | Fix |
|---|---|---|---|
| 1 | A damaged PDF (`malformed page tree`) raised an uncaught PyMuPDF error from `process()` | **High**: a hostile/corrupt upload could crash the caller | `process()` is fail-safe: any error → `UNSUPPORTED`, never a crash, never `READY`. Regression tests |
| 2 | CSV export wrote untrusted descriptions verbatim: `=HYPERLINK(...)` would execute when opened in Excel/Sheets | **Medium** (spreadsheet formula injection) | cells starting with `= + - @ tab CR` are prefixed with `'`; test |
| 3 | `to_aa_like()` exported a `0.00` amount as `null` (falsy `Decimal`) | Low | explicit `is not None` checks; test |
| 4 | A transaction whose narration reads "ACCOUNT CLOSING BALANCE TRANSFER" was swallowed as the statement's closing row, silently dropping a transaction and setting a wrong closing | **Medium** | `fixes=True` only: lines carrying a debit/credit amount stay transactions; summary finder skips date-led lines |
| 5 | Short statements (a column with only 1–2 entries) lost their amount columns (needs ≥3 per column) → false review | Medium (false alarms on low-activity accounts; failed safe) | `fixes=True` only: when the header promises more numeric columns than were found, relax the minimum, ignoring label lines |
| 6 | Flag text echoed PDF content and was rendered as Markdown in the UI | Low | rendered as plain text |
| 7 | Reviewer had to compute the correct amount by hand | UX | `balance_break` flags now carry `balances_imply`; the review card shows it as a hint |
| 8 | CLI traceback on a missing file; deck builder only found Windows browsers; widget key used `id(obj)` | Low | friendly error; macOS/Linux browser discovery; revision counter |
| 9 | No CI | Process | `.github/workflows/ci.yml` runs tests + lock check (**not yet run on GitHub**) |

Items 4 and 5 are gated behind `fixes=True` so the benchmark's locked arm (`full`) stays exactly as locked. They do **not** change any benchmark number
because the fixtures contain no such edge cases; they are covered by unit tests instead. All changes are listed in `bench/LOCK.json → post_lock_changes`.

## Second review round (26 Nov 2026): judged against the rubric

| Finding (from running the demo in a real browser and decomposing the results) | Change | Measured |
|---|---|---|
| In no-check mode the demo's banner said "Every check passed" | Banner now says "Imported without any checks"; test added | screens re-captured |
| Review card said "the statement disagrees with itself" even when the *reading* was wrong | Neutral wording | screens re-captured |
| Headline mixed parser errors, defective sources and images | `bench/decompose.py`: extraction, detection, repair and review cost reported separately | `results/decomposition_holdout.md` |
| Wrong dates were invisible unless out of order | Pre-registered challenge set; dates checked against the printed period (`full_fixed`) | wrong-period dates held 0/45 → 45/45; clean files held 0/30; locked benchmark 0 differences |
| Review needed hunting through tabs | Review card: source line, value read, discrepancy, confirm-then-apply; two-balance card for unanchored files | 16/16 unanchored pass with true balances (simulated) |
| "Where is the AI?" had no evidence | Local-model arm with written protocol (`llm/PROTOCOL.md`) | `results/llm_qwen3_4b.json` |

## Known gaps left as they are (not fixed)
- Statements with no printed opening/closing are always held for review (layout H, 16 false alarms): a policy trade-off.
- OCR is optional and weak on tilted or blurry scans (`OCR_RESULTS.md`); no sandboxing of the in-process PDF parser; no per-file timeout (worst observed 0.11 s, but a pathological PDF could be slower).
- Right-hand "balance suffix" forms like `5,000.00-` and multi-line header cells are not parsed (they fail safe into review).
- Benchmark is synthetic; real bank layouts remain unmeasured.

## Third review round (27 Nov 2026): can the review step produce wrong data?

| Finding | Change | Measured |
|---|---|---|
| The review card offered "set this line to the amount the balances imply". With a line missing, accepting it made the file ready and wrong | `resolve.py` and a new card: every passing explanation listed, nothing pre-filled, values typed from the record, "keep held" by default | 104 new files, 56 held with a broken balance: accepting the offer without a record gave 15 ready-and-wrong before, 0 after; with a record 21 correct before, 56 after (scripted) |
| The new card is slower when no record is available | Kept; reported | 18 files the old suggestion fixed correctly now stay held |
| A confirmed wrong explanation still passes | Not fixable by arithmetic; reported; pilot audits reviewed imports | 18 of 21 missing-line cases |
| Messages used Western digit grouping beside Indian grouping | Plain sentences with Indian grouping | browser screenshots |

## Fourth round (27 Nov 2026): the three largest gaps

| Gap | Change | Measured / status |
|---|---|---|
| A confirmed wrong explanation passed | Card asks what the record shows just before the line (pre-registered) | second reserved set: 20 wrong → 0 if read from the record; still 20 if copied from the screen |
| Feasibility claims rested on small-file timings | `isolated.py` (time limit), `bench/load_test.py` | `results/load_test.json`; a first version of the worker re-ran the host program and was replaced after the test suite caught it |
| No evidence from people | `submission/USER_TEST.md` and task generator | **not run** |
| App audit stops before file selection | `docs/audit/PHONE_RUN_SHEET.md` | **not run**: needs the phone |

## Fifth round (29 Nov 2026): holdings extension, OCR gate, WarmWorkerPool, and real-format stress

| Gap addressed | Change | Measured / status |
|---|---|---|
| No holdings / CAS verification | `statement_guard/holdings.py` (3 synthetic CAS/Demat layouts, unit rollforward, `units × NAV = value`, AMC/portfolio totals) + `bench/holdings_eval.py` | 30 synthetic PDFs: `15/15` problem docs held (`0/15` silent wrong vs `12/15` unchecked), `15/15` clean docs ready |
| No external OCR/VLM gate or scan quality metrics | `statement_guard/ocr_gate.py` (`diagnose_scan` DPI + contrast/ink + `verify_external_extraction` with bounded recovery) + `bench/ocr_gate_eval.py` | 144 perturbed runs across 24 held-out ledgers: `0/120` silent errors (`120/120` unchecked), `22/24` single OCR confusables auto-repaired |
| Cold-spawn worker latency (727 ms) | `WarmWorkerPool` in `statement_guard/isolated.py` + `bench/load_test.py` | `19.9 ms` median isolated execution (36.5× speedup vs cold spawn); automatic crash/hang respawn tested |
| Trailing-minus amounts and 2-line wrapped headers (`fixes=True` only) | Added `_find_header_multiline` and `_parse_amount_opt` in `extract.py` + `bench/real_format_stress.py` | 24 stress PDFs (M1–M4): `16/16` clean exact, `8/8` tampered held (`0` holdout regressions on `full` and `full_fixed`) |
| LLM row-level error breakdown | `llm/analyze_llm.py` over saved `qwen3:4b` raw outputs (`results/llm_taxonomy.md`) | `51/276` wrong amount cells, `6/276` wrong dates; `LLM + recover + validate` = `1/7` exact, `0/7` silently wrong |

## Fifth round (2 Dec 2026): fixes from an honest scoring pass

| Finding | Fix |
|---|---|
| Slide 5 said the live app's post-parse screens were not observed, after the 30 Nov upload test | Slide 2 rebuilt from the 30 Nov screenshots (sanitized crops `docs/audit/img/s3_*.png`); slide 5 shows the observed screen beside our mockup |
| Commit hashes quoted in specs and results no longer existed on GitHub (history was rewritten on 29 Nov) | Updated: `0e820ec`→`d2a35c5`, `0c9dc79`→`eb93ac9`, `2a70e87`→`a2d5bfe`, `8d90bfd`→`eb79a34`, `661c4d3`→`0160e34`, `aec40ef`→`837cdcb`. Only the references were corrected; no spec text or result changed |
| The independent set was called "blind" and "un-tuned" | Renamed "independent renderer". The simple parser read 8/10 on it, more than the locked pipeline (4/10); `ind_10` targets two features added the day before. Stated on slide 8 and in `docs/RESULTS.md` |
| "0 silent wrong imports across all guarded runs" contradicted slide 10 | Reworded to the locked set (0/28) and pointed to the cases we cannot catch |
| Slide 2 said "Clean PDFs failed" from one file, and called OCR an observation | One file, one try, stated; OCR marked as inference |
| `LOCK.json` did not list the 29 Nov extractor change | Added (fixes=True only; locked arm unchanged, still 87/100) |
| README and scope notes said nothing was claimed about the live app | Reworded: only our own observations are claimed |
| Fallback screenshots and slide 5 showed the old app design | Re-captured from the current app; the batch screen now shows held statements kept out of Family Net Worth |

## Outside review (3 Dec 2026)

An independent AI review of the live app, without the deck or repository, found a real defect that our own tests missed, because they all used layouts we generate.

| Finding | Fix | Check |
|---|---|---|
| A two-row statement gave zero rows and the app crashed (`KeyError`). Cause: amounts without paise were not treated as money | `full_fixed` reads whole-number columns under money headers when no decimal column exists; the app explains an unreadable table instead of crashing | `tests/test_unfamiliar_layouts.py` |
| (found while reproducing) `0.00` printed in the unused column held a correct statement | treated as blank | same file |
| The "plausible but wrong" sample showed no expected value | the app states the correct totals and what to switch | app smoke tests |

Locked benchmark, independent set, stress set, review-card comparison and challenge set: re-run, unchanged. The wider point stands: layouts we did not draw are where this reader is least tested.


# Requirements checklist

Sources: **Brief** = WealthNest Case Brief (19 Nov 2026); **Listing** = Unstop listing text as supplied; **Owner** = the team's own instructions.
Status: **Met** · **Partial** (stated gap) · **Yours** (only the team can do it) · **Pending push**.

## Submission rules

| # | Requirement | Source | Evidence | Status |
|---|---|---|---|---|
| 1 | One PDF deck, max 12 slides (cover and thank-you not counted) | Brief p4 | `submission/BalanceLens_Tech.pdf`, 12 pages including cover | Met |
| 2 | Listing says max **15** slides | Listing | 12 satisfies both | Met (discrepancy noted) |
| 3 | File name `TeamName_Tech.pdf` (Listing: `TeamName_Track.pdf`) | Brief p4, Listing | `BalanceLens_Tech.pdf` | Met (check the name matches Unstop) |
| 4 | First slide: team name, member names, colleges, track, sub-track | Brief p4 | slide 1: BalanceLens, both members and colleges, track, sub-track | Met |
| 5 | PoC link inside the deck and in the form link field | Brief p3–4, Listing | slides 1 and 12; `unstop_form_draft.md` | Met in files |
| 6 | Links public or view access | Brief p4 | anonymous request returned HTTP 200 on 27 Nov 2026; synced at `422d838` | Met (re-check after final push) |
| 7 | Top 3 app observations, max 100 words | Brief p4 | `unstop_form_draft.md`, 91 words | Met (confirm in your voice before paste) |
| 8 | Close: Sun 6 Dec 2026, 11:59 PM IST | Brief p4, Listing | | Yours |
| 9 | **Registration deadline shown as 06 Dec 26, 12:00 AM IST** (start of 6 Dec) | Listing | Unstop screenshot verified 29 Nov 2026 | Met |
| 10 | Team of 1–2 | Brief p2 | two members on slide 1 | Yours: both must be in the Unstop team |
| 11 | Original work; unedited generic AI output will not be shortlisted | Brief p5 | built with an AI assistant | Yours: read, test, rewrite in your voice; add your contribution |
| 12 | No real personal financial data | Brief p4–5 | synthetic fixtures; cropped screenshots only; raw capture PDF not in repository | Met |
| 13 | Public information only | Brief p5 | no internal system claims; assumptions labelled | Met |

## Track 2, Sub-track C, problem 1

| # | Requirement | Source | Evidence | Status |
|---|---|---|---|---|
| 14 | One real problem from the live app, solved | Brief p3 | slides 2–6 | Met for bank statements |
| 15 | Pipeline extracts **holdings and transactions** accurately | Brief p3 | Locked bank pipeline + CAS/Demat PoC (`holdings.py`, `30/30` synthetic benchmark) | **Partial (PoC)**, stated on slide 10 |
| 16 | Catches its own extraction errors | Brief p3 | slides 3, 6, 8; `docs/RESULTS.md` | Met on synthetic files, with stated blind spots |
| 17 | Approach | Brief p3 | slides 5, 7; `docs/ARCHITECTURE.md` | Met |
| 18 | Evaluation: test set and metrics | Brief p3 | slides 6, 8, 10; `bench/`, `challenge/` | Met |
| 19 | Results | Brief p3 | `docs/RESULTS.md`, `docs/RESOLUTION_RESULTS.md` | Met |
| 20 | GitHub link to PoC | Brief p3 | public repository | Pending push |
| 21 | Sample or synthetic statements only | Brief p3 | `bench/generator.py`, `fixtures/` | Met |

## App exploration

| # | Requirement | Source | Evidence | Status |
|---|---|---|---|---|
| 22 | Use the app at least 30 minutes before planning | Brief p4 | 26 Nov (~16 min) + 30 Nov (18 min) + 2 Dec (~12 min) = ~46 min total | **Met** |
| 23 | Note what confused you, felt slow, made you want to return | Brief p4 | `1_clean_statement.pdf` ~2 min then silent toast; `Exclude` needed manual refresh | **Met** |
| 24 | AI track: look at statement import and WealthGPT/Sherpa number/tax questions | Brief p4 | End-to-end import of 3 synthetic PDFs observed; Sherpa (Beta) opened, replies blanked in Android capture (not claimed) | **Met (Sherpa screen-protected)** |

## Judging criteria

| Criterion | Weight | Where | Honest assessment |
|---|---|---|---|
| Insight from a real app audit | 30% | slide 2, `docs/audit/AUDIT_EVIDENCE.md` | Strong, now shown on slide 2 with sanitized screenshots: `3_missing_row` reached `Accept & import` unflagged; `1_clean` failed with only a toast (one file, one try); the scan parsed |
| Solution quality and depth | 30% | slides 3–8 | Strongest area; simulated users and synthetic files only (`USER_TEST.md` not yet run) |
| Feasibility and impact | 20% | slide 11, `docs/PILOT_PLAN.md` | Plan and measures defined; size of effect unknown |
| Clarity | 20% | 12 slides | Check it reads in your voice; rehearse the demo |

## Verification on 27 Nov 2026 (fresh clone of `837cdcb`, new virtual environment)

| Check | Result |
|---|---|
| `pip install -r requirements.txt` | succeeded |
| `python -m pytest -q` | 84 passed |
| `python -m bench.make_fixtures --check` | dev and holdout match the lock |
| Benchmark, decomposition, challenge set, reserved comparison | same results as committed (timings ignored) |
| Local-model re-scoring from saved outputs | same results; only our pipeline's timing fields differ (model not re-run) |
| CLI on the six samples | ready: 1, 4; held: 2, 3, 5; sample 6 ready in the default pipeline, as intended |
| Scripted browser walkthrough of the demo | first attempt timed out (30 s) waiting for the amount field just after a cold start; the rerun on the same server completed every step with no page errors. Warm the app up before presenting |

Later commits added the record question, the isolated worker, the load test and the test kit; see the next table.

## Team's own instructions

| Instruction | Evidence | Status |
|---|---|---|
| First three slides show observed workflow, problem, strongest measured result | slide 2 (workflow), slide 3 (problem and result), slide 1 headline figures | Met |
| Pilot with success measure and review-burden guardrail; impact labelled hypothesis | slide 11 | Met |
| Current vs proposed on the same inputs; reserved cases after freeze; development cases recorded | `challenge/RESOLUTION_SPEC.md` (`eb93ac9`), `challenge/RESOLUTION_V2_SPEC.md` (`a2d5bfe`), `results/resolution*.json` | Met |
| Locked benchmark preserved | `python -m bench.make_fixtures --check`; locked arm unchanged | Met |
| 90-second demo, fallback screenshots, finalist Q&A | `DEMO_SCRIPT.md`, `docs/img/demo/`, `QA_PREP.md` | Met; rehearsal yours |
| GitHub publication and Unstop submission left to the team | nothing pushed or submitted in this round | Met |

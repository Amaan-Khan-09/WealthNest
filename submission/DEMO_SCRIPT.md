# 90-second demo

## Setup (before you present)
From a clean checkout:

```
git clone https://github.com/Amaan-Khan-09/WealthNest.git
cd WealthNest
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Open `http://localhost:8501`. Leave **Pipeline = full_fixed**. All files are synthetic. Rehearse once so the browser is warm.

## Script (90 seconds)

| Time | Do | Say |
|---|---|---|
| 0:00 | Click **Two statements at once** | "In the app, Bank Accounts offers Import Bank statement, and then shows '2 Statements are being parsed'. Here is what we propose it says when parsing ends: one ready, one held, with the row and the reason." |
| 0:15 | **Open** the held statement | "Source line, what we read, what the printed balances imply, a ₹1,000 gap." |
| 0:30 | Tick **I checked this row against the bank's record**, click **Set credit to ₹77,036.78 and run the checks again** | "Software will not choose a number on its own. The user confirms, the same checks run again, the edit is logged." |
| 0:40 | Click **6 · Plausible but wrong**, set **Pipeline → baseline** | "Why hold anything? This statement is correct, but a simple parser with no checks reads it wrongly and imports it: money out, zero." |
| 1:00 | **Pipeline → validated** | "Same parser with our checks: held. The balance went down, the reading says money came in." |
| 1:15 | **Pipeline → full_fixed** | "Our reader gets it right and every row verifies." |
| 1:25 | Stop | "Before a statement touches a family's net worth it has to add up, and when it does not, you see exactly which line." |

**Say if asked:** sample 6 was chosen to illustrate the failure; the measured rates are on slide 3. The simple parser is ours, not WealthNest's.

## Framing sentence about the real app
"We saw bank-statement import offered and the app's 'being parsed' status. We did not see a parsed result, so everything after that point is our proposal, on synthetic statements."

## Optional extras (only if there is time)
- **4 · Damaged text, repaired:** repairs listed with their evidence.
- **5 · Scanned image:** `UNSUPPORTED`; no OCR, so no guessing.
- A statement with no printed opening/closing balance shows a two-field card; wrong typed balances are rejected by the checks.
- Toggle **Compare with a parser that has no checks** for a side-by-side.

## Fallback if the live demo fails (30 seconds, screenshots)
Open these in order (captured from this app in Edge):
0. `docs/img/demo/00_two_statements.png`: one ready, one held with the reason.
1. `docs/img/demo/01_clean_ready.png`: clean statement, ready.
2. `docs/img/demo/02_simple_parser_ready_but_wrong.png`: imported without checks, money out ₹0.00.
3. `docs/img/demo/03_same_parser_with_checks_held.png`: held, with the source line.
4. `docs/img/demo/05b_review_card_crop.png`: the ₹1,000 gap and the next step.
5. `docs/img/demo/06_reviewed_ready.png`: ready after human review.

Command-line fallback:
```
python -m statement_guard.cli fixtures/samples/6_plausible_but_wrong.pdf --mode baseline
python -m statement_guard.cli fixtures/samples/6_plausible_but_wrong.pdf --mode validated
python -m statement_guard.cli fixtures/samples/2_amount_mismatch_caught.pdf
```
(Exit code 0 = importable, 2 = held.)

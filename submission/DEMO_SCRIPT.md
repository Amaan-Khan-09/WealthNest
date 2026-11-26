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
| 0:00 | Click **1 · Clean statement** | "Every row's balance follows from the one above, and the totals reconcile. Ready." |
| 0:10 | Click **6 · Plausible but wrong**, set **Pipeline → baseline** | "A correct statement, read by a simple parser with no checks. It says imported. Money out: zero. This rent payment is shown as money received. Every line looks normal." |
| 0:30 | **Pipeline → validated** | "Same parser, our checks added. Held. Row 2: the printed balance went down, but the reading says money came in. Here is the line." |
| 0:50 | **Pipeline → full_fixed** | "Our reader learns where the columns are from the page: ₹13,06,760.05 in, ₹5,05,372.51 out, every row verified." |
| 1:00 | Click **2 · Amount does not add up** | "Now the statement itself is inconsistent. Source line, what we read, what the balances imply, a ₹1,000 gap." |
| 1:15 | Tick **I checked this row against the bank's record**, click **Set credit to ₹77,036.78 and run the checks again** | "Software will not choose a number on its own. The user confirms, the same checks run again, the edit is logged. Ready, human-reviewed." |
| 1:30 | Stop | "Before a statement touches a family's net worth it has to add up, and when it does not, you see exactly which line." |

**Say if asked:** sample 6 was chosen to illustrate the failure; the measured rates are on slide 3. The simple parser is ours, not WealthNest's.

## Framing sentence about the real app
"In the app, the Investment tab asks users to upload bank statements. I did not get as far as choosing a bank file, so what you just saw is a proposed improvement on synthetic statements."

## Optional extras (only if there is time)
- **4 · Damaged text, repaired:** repairs listed with their evidence.
- **5 · Scanned image:** `UNSUPPORTED`; no OCR, so no guessing.
- A statement with no printed opening/closing balance shows a two-field card; wrong typed balances are rejected by the checks.
- Toggle **Compare with a parser that has no checks** for a side-by-side.

## Fallback if the live demo fails (30 seconds, screenshots)
Open these in order (captured from this app in Edge):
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

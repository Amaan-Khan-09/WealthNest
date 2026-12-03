# 90-second demo

## Setup (before you present)
From a clean checkout:

```
git clone https://github.com/Amaan-Khan-09/WealthNest.git
cd WealthNest
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Open `http://localhost:8501`, or the live link https://statement-guard.streamlit.app/ as a backup (open it a few minutes early: a sleeping app takes a while to wake). Leave **Pipeline = full_fixed**. All files are synthetic. Rehearse twice so the browser is warm and the typing is quick.

**Keep this beside you** (the "bank record" you will type for the missing line):

| Field | Value |
|---|---|
| Money in or out | money in (credit) |
| Amount | `1,43,554.84` |
| Date | `2025/05/21` (press Enter) |
| Description | `NEFT salary` |
| Amount of the transaction just before the red line | `1,43,554.84` |

## Script (90 seconds)

| Time | Do | Say |
|---|---|---|
| 0:00 | Click **1 · Clean statement** | "A normal statement. Every running balance and the totals add up, so it is ready." |
| 0:10 | Click **Two statements at once** | "The app showed '2 Statements are being parsed'. This is what we propose it says when parsing ends: one ready, one held, with the row and the reason." |
| 0:18 | **Open** the held file | "Here is the line, cut from the PDF. It says ₹1,172.93 went out, but the balance went up by ₹1.42 lakh." |
| 0:30 | Point at the yellow box and the two bullets | "Two explanations would each make this add up. Arithmetic cannot choose. Our earlier version offered the first one as a button, and it would have turned this payment into a receipt." |
| 0:45 | Choose **A transaction is missing just above this line**, then **money in**, type amount, date, description, and the **amount just before it** | "The record shows a salary on the 21st. I type it. It also asks what my record shows just before this line; if I had chosen the wrong explanation, this would not fit." |
| 1:05 | Tick **I checked this against the bank's record**, click **Apply and run the checks again** | "Same checks again." |
| 1:12 | Point at **What changed after your correction** | "26 rows to 27, money in corrected, failed checks 2 to 0, marked human-reviewed, edit logged." |
| 1:22 | Stop | "If I copy that answer from the screen instead of my record, a wrong choice still passes: 20 of 21. Balancing is not the same as being right." |

## Fallback if typing fails
Leave the choice on **I can't confirm it yet: keep it held** and say: "Without the record it stays held. That is the correct outcome."

## Optional extras (Q&A time only)
- **Why hold anything:** click **6 · Plausible but wrong**, set **Pipeline → baseline** (imported without checks, money out ₹0.00), then **validated** (held), then **full_fixed** (correct). Sample 6 was chosen to illustrate; the simple parser is ours.
- **Family net worth quarantine:** inside **Two statements at once**, point at the **Verified family cash balance** vs **Quarantined (held out of net worth)** metrics—showing why holding defective PDFs protects family totals.
- **CAS & Demat Holdings (PoC):** open the **CAS Holdings (PoC)** tab and click **Sample: Valuation mismatch** or **Sample: Demat equity break** to show unit rollforward and `units × NAV = market_value` checks with red-box row crops.
- **2 · Amount does not add up:** the case where the amount explanation is the true one.
- **4 · Damaged text, repaired:** repairs listed with their evidence.
- **5 · Scanned image:** held as `UNSUPPORTED` by default, with scan diagnostics. If `requirements-ocr.txt` is installed, switch on **Read scanned PDFs with OCR** in the sidebar (about 20 to 60 s): the same file is read and checked.
- **Compare with a parser that has no checks** toggle for a side-by-side.

## Framing sentence about the real app
"We uploaded synthetic statements to WealthNest. One clean file failed with only a toast. A statement with a missing salary reached Accept & import with no warning. We have not seen how it works inside, so what you are about to see is our proposal, on synthetic statements."

## Fallback if the live demo fails (30 seconds, screenshots)
Real screenshots of this app, in `docs/img/demo/`, in this order:

1. `01_clean_ready.png`: clean statement, ready.
2. `02_two_statements.png`: one ready, one held with the reason.
3. `03_break_card.png`: the line, the gap, two explanations.
4. `04_record_form.png`: the user types the record.
5. `05_what_changed.png`: before and after.
6. `before_1_previous_card.png` and `before_2_previous_ready_wrong.png`: the earlier version making the same file "ready" and wrong.

Command-line fallback:
```
python -m statement_guard.cli fixtures/samples/1_clean_statement.pdf
python -m statement_guard.cli fixtures/samples/3_missing_row_caught.pdf
python -m statement_guard.cli fixtures/samples/6_plausible_but_wrong.pdf --mode baseline
```
(Exit code 0 = importable, 2 = held.)

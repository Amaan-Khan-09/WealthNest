# App audit evidence

**Status: full end-to-end statement import observed (file picker → parsing status → terminal failure / account review → accept/decline → exclude/refresh) across ~34 minutes of exploration.**

Sources (synthetic test files only; raw PDFs contain personal email/phone details and are **deliberately not in this repository**):
1. **Session 1 (26 Nov 2026, ~8:34–8:50, ~16 min):** 50 phone screenshots on WealthNest `v3.0.2` (Google sign-in, PAN skipped, money-personality quiz completed). Sanitized crops in `img/obs1*`, `obs2*`, `obs3*`.
2. **Session 2 (short follow-up, 9:58–9:59):** Bank Accounts import path and `"2 Statements are being parsed"` (`img/obs4a*`, `obs4b*`, `obs5*`).
3. **Session 3 (30 Nov 2026, 5:36–5:54, 18 min; 49 screenshots):** End-to-end upload of three synthetic sample PDFs (`1_clean_statement.pdf`, `3_missing_row_caught.pdf`, `5_scanned_image_only.pdf`), account review/edit/exclude actions, and opening Sherpa (Beta).

## [OBSERVED] Session 3 results by synthetic file (30 Nov 2026, 5:36–5:54)

| Time | Action / File | What appeared (verbatim) | Outcome / What was missing |
|---|---|---|---|
| 5:36 | Investment tab (prior batch) | `"Parsing failed for 2 statements"` (bottom toast) | No file name, no error reason, no retry button. |
| 5:39–5:41 | Bank Accounts → `+` → Add via statement import → Import Bank statement → **`1_clean_statement.pdf`** (2-page text PDF, Northbridge Bank) | `"1 Statement is being parsed"` (5:39) → ~2 min later `"Parsing failed for 1 statement"` toast (5:41) | Clean synthetic PDF failed silently with no diagnostic, file name, or recovery action. |
| 5:41–5:45 | Same path → **`3_missing_row_caught.pdf`** (1-page text PDF, ₹1,43,554.84 salary missing on 21 May, broken running balance) | `"1 account discovered"` → **`Review >`** → `Northbridge Bank`, `Deposit A/c XX4321`, `₹7.79L` (`7,79,210`), active **`Accept & import`** / `Decline` | Transaction feed jumps from `19th May '25` (`₹26,086.66`) to `22nd May '25` (`STREAMBOX -₹1,172.93`). **Zero warning** about the missing row or broken running balance. Pencil icon opens `Edit Account details` (bank, account no., Savings/Current, holder, current balance)—**cannot edit/add transactions**. User tapped **`Decline`**. |
| 5:46–5:51 | Same path → **`5_scanned_image_only.pdf`** (2-page image-only scan, Kaveri Co-op Bank, `₹18,73,894.32`) | Parsed to `Kaveri Co-op Bank`, `Savings A/c XX4321`, `₹18.74L` (`18,73,894`). User tapped **`Accept & import`** → Net Worth became `₹18.74L` (`Bank Accounts 100%`) | Confirms WealthNest backend parses scanned image PDFs (unlike our key-free local prototype, which returns `UNSUPPORTED`). Tapping a transaction opens `Transaction Details` (Debit/Credit, rounded amount, Reference, Date, Description). |
| 5:51–5:52 | Opened **`Sherpa (Beta)`** (`"AI can make mistakes, please cross verify the result"`), asked `"what is my net worth?"` | Starter prompts shown (`Which fund house...`, `What are my top 5 holdings...`). Reply screens (pages 43–45) captured blank white | Likely Android screen-capture protection; **no claim made** about Sherpa's reply text. |
| 5:54 | Account card `⋮` → `Actions` (`Information`, `Exclude`, `Delete`) → **`Exclude Account`** | Bank Accounts updated to `"Bank Accounts • 1 excluded"` + toast `"No Bank Accounts found"`, while top header still showed `₹18.74L` until manually refreshed (then dropped to `0`) | Delayed UI refresh on Net Worth total after excluding an account. |

## [OBSERVED] Core observations used in the deck and form

1. **Silent parsing failures without file names or reasons:** `"Parsing failed for 2 statements"` (5:36) and `"Parsing failed for 1 statement"` (5:41, on `1_clean_statement.pdf` after ~2 minutes of `"1 Statement is being parsed"`) give the user no file name, row, reason, or retry action.
2. **Defective statements reach `"Accept & import"` with zero balance check:** Uploading `3_missing_row_caught.pdf` (missing a ₹1,43,554.84 salary credit) produced `1 account discovered → Review >` with an active `Accept & import` button and no arithmetic warning; account editing covers metadata only, not transactions.
3. **Upload entry & onboarding friction:** Header copy says `"upload your bank statements to get started"` while linking only `Add PAN`; import sits under `Bank Accounts → + → Add via statement import → Import Bank statement` (other options seen at 5:46: NSDL/CDSL, Deposit, EPF Passbook, Savings Scheme). At onboarding (26 Nov), three NPS sources and KFintech mutual funds were `"currently down"`.
4. **Slow parsing & delayed Net Worth refresh (speed / UX notes):** Clean 2-page PDF took ~2 minutes before failing silently; excluding an imported scan account (`Kaveri Co-op Bank`) took a manual refresh before the top Net Worth header updated from `₹18.74L` to `0`.

**Sanitized crops (top bar with the account name removed):** `img/s3_parsing_failed_toast.png` (observation 1), `img/s3_account_discovered_review.png` and
`img/s3_accept_and_import.png` (observation 2), `img/s3_feed_jump_19_to_22_may.png` (the list goes 23 May, 22 May, 19 May; no 21 May credit).
Per-line **balance is not shown** in the account feed or in `Transaction Details` (Debit/Credit, amount, Reference, Date, Description only), so a missing line leaves no visible gap in the balance.

## [OBSERVED] Session 4 (2 Dec 2026, about 5:36 to 5:48 pm; 7 screenshots of the account feed and edit screen)

| File | What happened | Time |
|---|---|---|
| `1_clean_statement.pdf` (2 pages, 45 rows) | "Parsing failed for 1 statement" on **both** attempts today (same toast as on 30 Nov) | 85 to 90 s each |
| `3_missing_row_caught.pdf` (1 page, 26 rows) | Parsed; `Northbridge Bank`, `₹7.79L`, `Accept & import` active | 65 to 75 s |

**Checked line by line against the PDF:** all 26 lines were read correctly (dates, amounts, Dr/Cr, descriptions), and the account balance equals the printed closing balance.
What the app did **not** do: notice that the lines do not add up (they are ₹1,43,554.84 short) or show any warning. The feed has no balance column.
The `Edit Account details` screen shows `Current balance 7,79,210` for a printed 7,79,209.90 (`img/s4_balance_rounded_edit.png`); account type and holder name are blank.
`1_clean_statement.pdf` has therefore failed in **3 of 3** attempts (30 Nov once, 2 Dec twice). The cause is **not known**; our own pipeline reads it in about 60 ms.
**`5_scanned_image_only.pdf` (2 pages, image only), 2 Dec, about 5:58 to 6:00 pm, 12 screenshots.** All 51 lines are present. Compared one by one with the file's ground truth, **49 of 51 are exact** (date, amount, direction, description). Two are wrong:
(1) the 1 Apr 2026 salary **credit** of ₹25,423.33 is shown as a **debit** (`-₹25,423.33 Dr`, `img/s4_scan_direction_error.png`); (2) a reference in a description is misread (`N369999018` for `N369899018`, 20 Apr).
Within the same day the feed lists lines in reverse statement order here, but in statement order for the text file, so the two files are ordered differently.
Because opening + the lines as shown = ₹18,23,047.66, **₹50,846.66 (2 × 25,423.33) short of the printed closing balance**, a check would have caught it. The app showed the printed closing balance (`₹18.74L`) and offered `Accept & import` with no warning.
The edit screen shows `Current balance 18,73,894` for a printed 18,73,894.32 (paise dropped again). Account type `Savings` was pre-filled; the holder name has to be chosen from the family list (that screenshot shows a personal name and is not used anywhere).
Our pipeline holds this file because it cannot read scans; given the app's reading, our checks hold it at row 31 (`balance_break`).

**Size test, 2 Dec evening.** `variant_1page_26rows.pdf` (clean, adds up): **failed**. `variant_1page_32rows.pdf` (clean, adds up): **parsed**; all 32 lines read exactly (date, amount, direction, reference), header `₹14.96L`, account holder shown as `Xxxxxx4321`, edit screen `Current balance 14,95,684` for a printed 14,95,684.03 (paise dropped again), account type left blank, `Accept & import` active.
So a clean 1-page file failed and a larger clean 1-page file passed: **page count and row count do not explain the failures.** 

**Full size/content test, 2 Dec evening (all uploaded under Bank Accounts → Import Bank statement; every file is a clean statement that adds up unless noted):**

| File | Pages / rows | First line | Result |
|---|---|---|---|
| `1_clean_statement.pdf` | 2 / 45 | debit | failed, 3 of 3 |
| `variant_1page_26rows.pdf` | 1 / 26 | debit | failed |
| `variant_2pages_36rows.pdf` | 2 / 36 | debit | failed |
| `diag_first_debit.pdf` (the 32-row file minus its first 2 lines) | 1 / 32 | debit | failed |
| `diag_first_credit.pdf` | 1 / 28 | credit | failed |
| `variant_1page_32rows.pdf` | 1 / 32 | credit | parsed |
| `3_missing_row_caught.pdf` (does not add up) | 1 / 26 | credit | parsed |

**Repeats:** `1_clean_statement.pdf` failed 3 of 3. Re-uploading files gave the same results as before (team member's report, 2 Dec evening); a per-file repeat count was not recorded for the others. A pattern we predicted (first line a debit) was refuted by `diag_first_credit.pdf`.
5 of 6 clean text files failed with the same toast and no reason (the seventh text file, which does not add up, parsed). A copy of the parsed clean file with its first two lines removed failed. We do not know what in the file decides the outcome, and make no claim about it.
`variant_2pages_45rows.pdf`, `diag_3_restored_27rows.pdf` and `diag_variant26_missing_row.pdf` were not uploaded.

`fixtures/audit/variant_*.pdf` (1 and 2 pages, 26 to 45 rows) were made to find out whether rows or pages matter; results go below once run.

## [INFERENCE] & [PROPOSED]
- **[INFERENCE]:** WealthNest appears to run backend parsing (including OCR/VLM on scanned PDFs such as `5_scanned_image_only.pdf`), **without** deterministic balance-chain / opening-to-closing reconciliation gating `Accept & import`.
- **[PROPOSED]:** Gate `1 account discovered → Review` behind Statement Guard's arithmetic checks: never offer `Accept & import` on a broken balance; show the exact broken row, every consistent explanation, and require confirmation from the user's bank record.

## NOT observed (no claim made)
- Sherpa (Beta)'s reply text (screenshots blanked out on Android)
- Password-protected PDFs or NSDL/CDSL / EPF / Savings Scheme file uploads
- How `1_clean_statement.pdf` behaved internally (only the user-facing `"Parsing failed for 1 statement"` toast was visible)

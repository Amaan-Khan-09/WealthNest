# Phone audit walkthrough (short)

> **Update 26 Nov 2026:** partial audit done from screenshots (see [`AUDIT_EVIDENCE.md`](AUDIT_EVIDENCE.md)). What remains is the Bank Accounts import check at the end of that file.

Full run sheet: [`AUDIT_HANDOFF.md`](AUDIT_HANDOFF.md). Synthetic files only. Never link a real bank account or upload a real statement.

## 0. Install
Open on your phone: https://wealthnest.sng.link/D7wl6/n0lh6?_smtype=3
(Android → Google Play "WealthNest: Grow Family Wealth", iPhone → App Store, publisher Tatvartha WealthNest AI Pvt Ltd.) Sign in with your own account. **Do not link any account.**

## 1. First: record which document types the app OFFERS (no file yet)
Find the import entry point (try the **Add** button, onboarding, "import", "CAS", "statement"). **Do not pick a file yet.**
Take notes or a screenshot of:
- the path you tapped (e.g. Home → Add → ...);
- **every document type listed on screen**, word for word (bank statement? CAS? PPF? NPS? ...);
- any text about supported formats, banks, size, or passwords.
If you hit a gate (OTP, account linking, "connect a bank first"), screenshot the **exact message and screen** and stop.

**→ Send me this first.** I will tell you which file to use. This avoids testing a file type the app does not offer.

## 2. Then use the matching synthetic file (download links)
Tap the link, or long-press → *Download link* (Android) / *Share → Save to Files* (iPhone).

| Offered type | File | Direct download |
|---|---|---|
| Bank statement PDF | clean (45 rows) | https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/1_clean_statement.pdf |
| Bank statement PDF | short (3 rows) | https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/audit/short_statement_synthetic.pdf |
| Bank statement PDF | one amount 1,000.00 off at row 4 | https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/2_amount_mismatch_caught.pdf |
| any PDF | image-only scan | https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/5_scanned_image_only.pdf |
| any PDF, "password-protected works" | short, password `synthetic1` | https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/audit/short_statement_password_protected.pdf |
| **CAS, PPF, NPS, Sukanya, post-office scheme** | **no fixture yet** | **tell me the type; I will build a synthetic one before you test** |

If the app offers **only** CAS/scheme types, do **not** upload the bank files as if they matched. Optionally try file 1 once to see how it rejects an unsupported type, and record the exact message.

## 3. The three most useful screenshots / notes
1. **Entry point + offered types** (step 1): the path and the full list of document types on screen.
2. **After selecting a supported synthetic PDF**: every screen from selection to result, with the **exact status or error text** (progress, success, "failed", any code).
3. **What you can do next**: whether you can **see the extracted rows**, **correct a value**, **retry**, or contact support; and anything flagged "needs attention". If there is nothing, say "no review step visible".
Blur names, phone numbers, account numbers, balances. Send text and screenshots here.

## 4. What I do with your evidence
| What you found | What I do |
|---|---|
| App **offers bank-statement PDF import** | Tie the demo to your strongest observation (e.g. wrong/partial import accepted silently, or vague error). Update deck slide 2/5, demo script, form. Keep bank scope |
| App offers **CAS or scheme PDFs only** | Recommend **one narrow check** for one offered type, built and measured **separately** from the locked bank benchmark (see below). Claim an improvement for that format only if built and measured |
| **Blocked before file selection** | Document the gate verbatim; keep the demo labelled "proposed improvement, synthetic scenario" |

### If CAS or scheme statements only: candidate narrow checks (nothing built yet)
- **CAS (mutual funds):** per folio, `opening units + purchases − redemptions ± switches = closing units`, and `closing units × NAV ≈ closing value` (tolerance for NAV rounding), plus per-transaction `units × NAV ≈ amount`. Needs a synthetic CAS built from public format guidance with invented AMC/folio names.
- **PPF / Sukanya / post-office passbooks:** `opening + deposits − withdrawals + interest = closing` and a date-order check. (Interest *rates* are not checked; that would need rate tables.)
- **NPS:** `units × NAV ≈ value` per scheme; contribution totals.

**What transfers from our prototype:** exact `Decimal` money and Indian grouping, evidence kept per row (page, box, source text), the validate → recover → route status machine, fail-safe on bad files, the reviewer flow, the fuzz/robustness tests and the benchmark method (independent ground truth, held-out layouts, lock, intervals).
**What is bank-specific:** the running-balance chain, debit/credit columns and Dr/Cr suffixes, opening/closing anchoring, the balance-implied-amount hint and the blank-date/carry-forward handling. A new type needs its own parser and invariants.

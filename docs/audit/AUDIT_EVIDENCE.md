# App audit evidence

**Status: 3 observations recorded from the team member's own use of the app. File selection, extraction, and review were NOT observed.**

Source: 50 phone screenshots captured by Mohammed Amaan Khan and shared on 26 Nov 2026 as a single PDF. The raw PDF contains personal
details (including a phone number) and is **deliberately not in this repository**. Only the sanitized crops in `img/` are included.
The assistant did not operate the app; it read the screenshots. "Page N" refers to the page in that private PDF.

## Metadata
| Item | Value |
|---|---|
| Date / time on screen | 26 Nov 2026, about 8:34 to 8:50 (about 16 minutes captured; the brief asks for at least 30 minutes of use) |
| App version | v3.0.2 (side menu, page 17) |
| Sign-in | Google; PAN step skipped ("I'll do it later"); money-personality questionnaire completed |
| Files imported | none |
| Accounts linked | none observed |

## [OBSERVED] Observations used in the deck and form

### 1. The app asks for bank statements; the message has no upload action
- **Path:** Investment tab, header (pages 10-13, 42).
- **On screen:** "Auto-sync your investments by linking PAN through Account Aggregator, or upload your bank statements to get started." The only link under it is "Add PAN".
- **Where import appears instead:** an "Add account" sheet with "Add via statement import" (pages 30-40).
- **Why it matters:** someone holding a family member's PDF statement is told to upload it but gets no upload action at that spot.
- **Crop:** `img/obs1_dashboard_copy.png`

### 2. "Add account" names no category and offers different options
- **Path:** Investment tab, "Add account" sheet (pages 30-40).
- **On screen:** title "Add account" only. Some captures show "Add via account aggregator" and "Add via statement import" (pages 30, 33, 35, 37); others only "Add via statement import" (pages 31, 39, 40). One "Add via statement import" submenu was captured: it listed only "Import EPF Passbook" (page 34). On the Insurance tab, the "Import insurance policy" sheet lists "Import general insurance" or "Import life insurance" (pages 43-45).
- **Why it matters:** the sheet does not say which documents will be accepted until a further tap.
- **Not known:** which category row opened which sheet (the taps are not shown). **Do not state it.**
- **Crops:** `img/obs2a_sheet_two_options.png`, `img/obs2b_sheet_import_only.png`, `img/obs2c_epf_only.png`

### 3. Some sources are reported down at the linking step
- **Path:** onboarding, "Enter mobile number" (page 8).
- **On screen:** "Some financial institutions and accounts aren't supported currently." and "Following Financial Institutions are currently down and will be operational shortly: Nps - CAMS, Mutual Funds - KFintech, Nps - KFintech, Nps - Protean".
- **Why it matters (inference):** when linking is unavailable, document import is the other way in. The outage was a snapshot in time.
- **Crop:** `img/obs3_institutions_down.png`

## [OBSERVED] Supporting text
- Insurance tab: "Upload your policy documents and we'll pull out the details - cover, premiums, renewals, so you can spot the gaps and get Smart Insights" (page 14).
- Skipping PAN: "We need your PAN to fetch your financial details ... you can always link your PAN later from the dashboard." (page 7).
- Linking flow states PAN, date of birth and mobile number, then Account Aggregator consent (pages 6, 38).

## [OBSERVED] Other things seen, outside this sub-track (not used in the deck)
- "Refer a friend: Rs 50 each, Diwali offer, till 15 Nov" was still shown on 26 Nov (pages 17, 50).
- "Add Vehicle" says to "choose the family member it belongs to", but no member selector is visible (page 41). [HYPOTHESIS] it may be hidden because only one member exists.
- The PAN field's example text is barely legible on the white field (pages 6, 38).
- On "Insurance Services", the capture after "Claim your free consultation" shows "Thank you for your interest! Our expert will contact you soon." (pages 46-47). No confirmation step appears between the two captures.

## NOT observed (no claim may be made about these)
- Whether bank statement PDFs can actually be selected, or which formats or banks are accepted
- File picker, upload progress, success or error messages
- Whether extracted rows can be seen, whether doubtful values are flagged, correction or retry
- Duplicate re-import behaviour, effect on family net worth

## [HYPOTHESIS]
- The bank-statement option probably sits behind the "Bank Accounts" row. Unverified.
- A wrong or partial read of a document would carry into family net worth and Smart Insights.

## [STORE LISTING] public claims, kept separate (not observations, never in the form)
- "Link your accounts securely, or import your CAS."
- v3.0.2 notes: "Import your PPF, NPS, Sukanya, Senior Citizen and post office scheme statements. Just upload the PDF; password-protected ones work too."
- "Statement import shows clearer status messages."

## One check that would settle the scope (about 5 minutes)

**Taps:** Investment tab → **+** on the **Bank Accounts** row → "Add account" sheet → **Add via statement import**. Screenshot the list of document types.
If a bank statement is offered, choose it and select this synthetic file (download first):
https://raw.githubusercontent.com/Amaan-Khan-09/WealthNest/main/fixtures/samples/2_amount_mismatch_caught.pdf

**The one result needed:** the first screen after the file is selected and processed (status, error, extracted rows or review prompt), with its exact words.
Its row 4 amount is deliberately 1,000.00 off the printed balances, so we learn whether the app accepts it silently, flags it, or rejects the file.

Note: if the app accepts it, synthetic transactions may appear in your own WealthNest account; delete them afterwards if the app allows. Blur personal details.
If no bank option is offered, screenshot that list: it is the result.

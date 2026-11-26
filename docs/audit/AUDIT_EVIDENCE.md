# App audit evidence

**Status: bank-statement import is confirmed as offered, and a parsing status was observed. The file picker, parsed result and any review step were NOT observed.**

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

## [OBSERVED] Follow-up session (three screenshots, 9:58 to 9:59 on screen; the date is not shown)
| Screen | What appeared (verbatim) | Crop |
|---|---|---|
| Team member tapped **Bank Accounts** on the Investment tab | "Add account": "Add via account aggregator", "Add via statement import" | `img/obs4a_bank_add_account.png` |
| After "Add via statement import" | "Add via statement import": one option, "**Import Bank statement**" | `img/obs4b_import_bank_statement.png` |
| Investment tab, about a minute later | "**2 Statements are being parsed**" with an hourglass and a refresh icon, under "...or upload your bank statements to get started." | `img/obs5_parsing_status.png` |

**To confirm before relying on it:** which two files were selected (they must be synthetic for anything further to be shared), and that the status appeared because of this upload.
The screenshots do not show the file picker or the selection.

## [OBSERVED] Observations used in the deck and form

### 1. Bank-statement upload is invited and offered, but the invitation has no upload action
- **Path:** Investment tab header (first session, pages 10-13, 42) and **+ on Bank Accounts → Add via statement import → Import Bank statement** (follow-up).
- **On screen:** "Auto-sync your investments by linking PAN through Account Aggregator, or upload your bank statements to get started." The only link under it is "Add PAN".
- **Why it matters:** someone holding a family member's PDF is told to upload it but has to find the route under a category.
- **Crops:** `img/obs1_dashboard_copy.png`, `img/obs4a_bank_add_account.png`, `img/obs4b_import_bank_statement.png`

### 2. While parsing, the screen shown gives only a count
- **Path:** Investment tab, after the import option was used (follow-up).
- **On screen:** "2 Statements are being parsed" with a refresh icon. No file name, account, member, progress or estimate appears on that screen.
- **Why it matters:** with two statements in flight, the user cannot tell from this screen which file is which, or whether one needs attention.
- **Not known:** what a tap on the status shows, how long parsing takes, and what appears when it ends.
- **Crop:** `img/obs5_parsing_status.png`

### 3. Some sources are reported down at the linking step
- **Path:** onboarding, "Enter mobile number" (first session, page 8).
- **On screen:** "Following Financial Institutions are currently down and will be operational shortly: Nps - CAMS, Mutual Funds - KFintech, Nps - KFintech, Nps - Protean".
- **Why it matters (inference):** when linking is unavailable, document import is the other way in. A snapshot in time.
- **Crop:** `img/obs3_institutions_down.png`

### Also seen (earlier session)
- The "Add account" sheet names no category and its options differ between captures: Account Aggregator plus statement import, or statement import only (pages 30-40).
  One "statement import" submenu listed only "Import EPF Passbook" (page 34). Insurance has "Import life insurance" and "Import general insurance" (pages 43-45).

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
- The file picker, accepted formats, banks, size or password handling
- The parsed result: success or error messages, extracted rows, balances
- Whether doubtful values are flagged, whether rows can be corrected, retried or removed
- Duplicate re-import behaviour, effect on family net worth

## [HYPOTHESIS]
- A wrong or partial read of a document would carry into family net worth and Smart Insights.

## [STORE LISTING] public claims, kept separate (not observations, never in the form)
- "Link your accounts securely, or import your CAS."
- v3.0.2 notes: "Import your PPF, NPS, Sukanya, Senior Citizen and post office scheme statements. Just upload the PDF; password-protected ones work too."
- "Statement import shows clearer status messages."

## Where the captured walkthrough stops
**No screen shows a bank file being chosen**, the accepted formats, or anything after parsing. The follow-up status screen
("2 Statements are being parsed") is used only for the words visible on it. Which files it refers to, whether this user's action
produced it, how long it lasted and what the result was are all **unverified**.

## The one capture that would change the deck (about 1 minute, no upload needed)
1. Open WealthNest and go to the **Investment** tab.
2. Look for the line that read "2 Statements are being parsed" (or whatever has replaced it).
3. Tap the **refresh icon** beside it, then tap **the line itself**.
4. **Screenshot the screen that opens.** If nothing opens, screenshot the Investment tab as it now looks.

Blur names, phone and account numbers. If the files behind that status were real statements, do not share the screen; describe only the labels and buttons.
Do not upload anything new for this check and do not link an account.

**Why it matters:** if the app already shows a per-file result or a review step, slide 2's proposal must be reframed around what it
shows. If it shows nothing or a plain failure, the observation gets much stronger. Either way, claim only what the screenshot shows.

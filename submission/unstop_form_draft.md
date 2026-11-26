# Unstop submission form: DRAFT (nothing here is submitted)

## Before anything else: dates
- **Case submission closes Sun 6 Dec 2026, 11:59 PM IST** (case brief and Unstop stage).
- The Unstop listing also shows a **Registration Deadline of "06 Dec 26, 12:00 AM IST"**, which is midnight at the *start* of 6 Dec, almost 24 hours earlier.
  **Register your team on Unstop now**, and plan to upload by 5 Dec.

## File
- Upload: `submission/TeamName_Tech.pdf`, renamed to `<YourTeam>_Tech.pdf`. 12 slides.
- The brief says **max 12 slides** (cover and thank-you not counted) and `TeamName_Tech.pdf`. The Unstop listing says max 15 slides and `TeamName_Track.pdf`.
  This deck is 12 including the cover and follows the brief's name, which satisfies both limits. If the upload form insists on another name, follow the form.
- Re-upload is allowed until the deadline; only the last upload counts.

## Link field (GitHub / Figma / PoC)
`https://github.com/Amaan-Khan-09/WealthNest`

The same link is on slides 1 and 12. **Push the local commits first** (see below), otherwise the repository judges open does not contain the version the deck describes.

```
git push origin main
```
Then open the link in a private window, confirm it loads without login, and confirm the GitHub Actions run on the new tip passes.

## "Top 3 observations from using the app" (max 100 words)
**Ready to paste: 65 words** (list numbers not counted). Paste only what you remember seeing, and edit it into your own voice. For observation 2, confirm the status followed your own upload.

```
1. After I skipped PAN, the Investment tab said "upload your bank statements" but linked only "Add PAN". Import was under Bank Accounts, "Add via statement import", "Import Bank statement".
2. It later showed "2 Statements are being parsed" with a refresh icon, but no file names, account or progress on that screen.
3. At the mobile-number step, three NPS sources and KFintech mutual funds were "currently down".
```

Source: your screenshots (first session 26 Nov 2026, app v3.0.2; follow-up session, date not on screen). Evidence and limits: `docs/audit/AUDIT_EVIDENCE.md`. No file selection or parsed result was observed and none is claimed.

## Self-check before you submit
- [ ] Registered on Unstop (see dates above)
- [ ] Team name on slide 1; second member added or the tag removed; "DRAFT" mark removed (`submission/deck/slides.html`, then `python submission/deck/build_deck.py`)
- [ ] PDF renamed with your team name
- [ ] Commits pushed; repository opens without login; CI passes on the pushed tip
- [ ] Observations confirmed by you; they match slide 2
- [ ] Deck text read through and rewritten where it does not sound like you (the brief says unedited AI output will not be shortlisted)
- [ ] No real statements, balances or screenshots with personal details anywhere
- [ ] Your individual contribution added to `submission/QA_PREP.md` (not drafted for you)

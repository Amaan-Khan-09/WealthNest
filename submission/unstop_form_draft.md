# Unstop submission form: DRAFT (ready for final team name & upload)

## Dates
- **Case submission closes Sun 6 Dec 2026, 11:59 PM IST** (plan final upload by Sat 5 Dec night).
- **Registration:** Confirmed registered on Unstop (`24 Nov 2026`, screenshot verified `29 Nov 2026`).

## File
- Upload: `submission/TeamName_Tech.pdf`, renamed to `<YourTeam>_Tech.pdf` (or `<YourTeam>_Track.pdf` if the Unstop upload form requires `_Track`). **12 slides** (fits both the brief's 12-slide cap and listing's 15-slide cap).
- Re-upload is allowed until the deadline; only the last upload counts.

## Link field (GitHub / Figma / PoC)
`https://github.com/Amaan-Khan-09/WealthNest`
*(Add your live Streamlit Community Cloud URL beside it once deployed.)*

## "Top 3 observations from using the app" (max 100 words)
**Ready to paste (93 words, list numbers not counted). Edit into your own voice.**

```
1. Uploading our clean synthetic statement showed "1 Statement is being parsed" for about 2 minutes, then only a toast: "Parsing failed for 1 statement". No file name, reason or retry.
2. A synthetic statement missing a ₹1,43,554.84 salary credit reached "1 account discovered → Review" with an active "Accept & import". The list jumps from 22 May to 19 May, shows no balance per line, and editing covers only account details.
3. A synthetic image-only scan parsed, and accepting it set Net Worth to ₹18.74L. After excluding it, the total stayed until a manual refresh.
```

Source: Android walkthroughs on `26 Nov 2026` (~16 min) and `30 Nov 2026` (`5:36–5:54`, 18 min) = ~34 min total (`docs/audit/AUDIT_EVIDENCE.md`).

## Self-check before you submit
- [x] Registered on Unstop
- [ ] Team name on slide 1; second member added or tag removed; "DRAFT" mark removed (`submission/deck/slides.html`, then `python submission/deck/build_deck.py`)
- [ ] PDF renamed with your team name
- [ ] 5-person user test (`submission/USER_TEST.md`) added to Slide 6
- [ ] Final commits pushed; repository opens without login; CI passes on the pushed tip
- [ ] Deck text read through and rewritten where it does not sound like you (anti-AI screening rule)
- [ ] No real statements, balances, emails, or phone numbers anywhere
- [ ] Your individual contribution added to `submission/QA_PREP.md`

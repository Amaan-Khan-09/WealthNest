# Unstop submission form: DRAFT (team BalanceLens; ready for final review and upload)

## Dates
- **Case submission closes Sun 6 Dec 2026, 11:59 PM IST** (plan final upload by Sat 5 Dec night).
- **Registration:** Confirmed registered on Unstop (`24 Nov 2026`, screenshot verified `29 Nov 2026`).

## File
- Upload: `submission/BalanceLens_Tech.pdf` (use `BalanceLens_Track.pdf` only if the Unstop upload form requires `_Track`). **12 slides** (fits both the brief's 12-slide cap and listing's 15-slide cap).
- Re-upload is allowed until the deadline; only the last upload counts.

## Link field (GitHub / Figma / PoC)
`https://github.com/Amaan-Khan-09/WealthNest`
Live demo (add if the field takes two links): `https://statement-guard.streamlit.app/`

## "Top 3 observations from using the app" (max 100 words)
**Ready to paste (86 words, list numbers not counted). Edit into your own voice.**

```
1. A synthetic statement missing a ₹1,43,554.84 salary credit was read correctly in about 70 seconds, yet reached "Accept & import" with no warning. The list shows no balance per line.
2. Our clean synthetic 2-page statement failed on all 3 attempts after 85 seconds to 2 minutes, with only a toast: "Parsing failed for 1 statement". No file name, reason or retry.
3. In a synthetic scan, 49 of 51 lines were exact, but a ₹25,423.33 salary credit appeared as a debit and Accept & import stayed active.
```

Source: Android walkthroughs on `26 Nov 2026` (~16 min), `30 Nov 2026` (18 min) and `2 Dec 2026` (~12 min) (`docs/audit/AUDIT_EVIDENCE.md`).

## Self-check before you submit
- [x] Registered on Unstop
- [x] Team name and both members on slide 1; "DRAFT" mark removed
- [ ] Unstop team is named BalanceLens and includes Mukkam Nithish Kumar
- [ ] PDF renamed with your team name
- [ ] 5-person user test (`submission/USER_TEST.md`) added to Slide 6
- [ ] Final commits pushed; repository opens without login; CI passes on the pushed tip
- [ ] Deck text read through and rewritten where it does not sound like you (anti-AI screening rule)
- [ ] No real statements, balances, emails, or phone numbers anywhere
- [ ] Your individual contribution added to `submission/QA_PREP.md`

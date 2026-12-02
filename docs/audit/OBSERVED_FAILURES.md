# What we saw go wrong, and what our project does about each

Observations are from our own uploads of synthetic files to the WealthNest Android app (see `AUDIT_EVIDENCE.md`). We report what was on screen,
not how the app works inside. Each row below is turned into a requirement for our own project, with a test where it can be tested.

| # | Observed in the live app | Our requirement | Test |
|---|---|---|---|
| 1 | A statement 1,43,554.84 short reached **Accept & import** with no warning, although every line was read correctly | Check that opening + in − out = closing and that every running balance follows; hold the file and name the row and the gap | `test_statement_that_does_not_add_up_is_held_and_names_the_row_and_the_gap` |
| 2 | The line list shows no balance per line, so the gap is invisible | Show the line cut from the PDF, the balance before it and after it, and the unexplained amount | `tests/test_app_smoke.py` (review card) |
| 3 | The edit screen covers account details only, not transactions | Let the user add, remove or correct a line, then re-run the same checks | `tests/test_resolve.py` |
| 4 | Our clean 2-page statement failed 3 of 3 times with only "Parsing failed for 1 statement", after 85 s to 2 min | A failure names the file and gives a reason; nothing waits two minutes in silence; the user can retry or fix | `test_a_file_that_cannot_be_read_says_which_file_and_why` |
| 5 | The edit screen showed the balance as 7,79,210 for a printed 7,79,209.90 | Money is exact to the paisa everywhere, including exports | `test_paise_are_never_rounded_in_any_export` |
| 6 | Parsing a 1-page, 26-line file took 65 to 75 s | Reading is fast enough to answer in the same screen (about 60 ms in our pipeline; see `results/load_test.json`) | `bench/load_test.py` |
| 7 | A scanned file parsed and, once accepted, set Net Worth to ₹18.74L | By default we hold scans with a reason. With the optional OCR path on, our pipeline read the same scan 51 of 51 exact (`results/app_comparison.md`), and any reader's output must pass the same checks before import | `tests/test_ocr_gate.py` |
| 9 | A scanned file was read with 49 of 51 lines exact, but a salary **credit** was shown as a **debit**, and the app still offered Accept & import. The displayed lines then disagree with the closing balance by ₹50,846.66 | Whatever reads a file, the same checks decide whether it is ready; a wrong direction breaks the running balance at that row | `test_a_scan_read_with_one_salary_shown_as_a_debit_is_held_at_that_row`, `tests/test_ocr_gate.py` |
| 10 | A reference number in a description was misread (`N369999018` for `N369899018`) | Arithmetic cannot see text errors; we say so (slide 10) and keep the source line next to every value so a person can check it | stated limit, not testable by arithmetic |
| 8 | What WealthNest did right: all 26 lines of the text file, and 49 of 51 of the scan, were read exactly | Our reader must do at least as well, even on files we hold | `test_every_line_of_the_held_statement_is_still_read_correctly` |

`tests/test_observed_cases.py` also checks that the clean 2-page statement imports with 45 rows and exact totals, and that clean statements of
26 to 45 rows on 1 or 2 pages (`fixtures/audit/variant_*.pdf`) are all read exactly.

**Limit:** these are our synthetic files. A passing test shows our pipeline handles them; it says nothing about why the live app failed on one of them.

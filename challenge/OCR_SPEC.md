# Reading scanned statements: pre-registration

Written before any OCR code, and before the reserved scans were generated or run. Code reference point: commit `38c3bfb`.

## Why
In our own uploads, WealthNest read a scanned statement (49 of 51 lines exact, one credit shown as a debit) while our pipeline holds every image-only file as
`UNSUPPORTED`. A judge can fairly say that the case we cannot read is the one the app does read. The aim is not to out-read an app. It is to show that a reader
which can make mistakes is safe to use when its output goes through the same checks.

## Proposed change (opt-in, off by default)
`statement_guard/ocr_reader.py`: render each page, run an offline OCR engine (RapidOCR, ONNX, no network, no key), write the words and boxes
into an invisible text layer on a copy of the page, then run the **unchanged** pipeline on that copy. Status, checks and review card are the same as for any other file.
Not installed → the file stays `UNSUPPORTED` with a reason saying how to enable it. The locked benchmark path (`full`, `full_fixed`) does not call it.

## What informed development (not reserved)
The 3 scanned files in the development split (`B_scan_only_2011`, `C_scan_only_3008`, `D_scan_only_4005`). The 4 in the holdout split are **not** used, so the
locked holdout numbers stay clean.

## Reserved cases (generated only after the OCR code is committed)
`bench.generator.make_fixture(layout, 980000 + 10*i + k, "scan_only")`, layouts A to H, i = 0 to 7, k = 0 to 2: 24 scans as the generator draws them
(110 dpi grey), and the same 24 degraded with `bench.ocr_eval.degrade` (lower resolution, blur, slight rotation): 48 files. No code change after generation.

## Measures
Per file and per row, against the generator's ledger: rows found; rows with date, amount and direction all exact; files fully exact.
Then, with the checks: files marked **ready and wrong**; files **ready and exact**; files held. Also: of the files that are not exact, how many were held.
The reader and checks use no information from the ledger.

## Predictions (written now)
| Set | Files fully exact | Ready and wrong |
|---|---|---|
| clean scans (24) | most, at least 18 of 24 | **0** (a single misread digit breaks a running balance) |
| degraded scans (24) | clearly fewer than clean; at most 14 of 24 | **0 to 2**; any number above 0 is reported, and means the checks missed an error |

Layouts without a running balance (G) can only be checked by totals, so errors that cancel are possible there. Unanchored layouts (H) are held by policy even when exact.

Keep the OCR path only if it turns held scans into correct ready files without producing ready-and-wrong ones. Otherwise leave it disabled and say so.

## Design choice added before the reserved files were generated
Development on the 3 development scans showed one file held and two ready. A reader that can misread digits should not be trusted on totals alone, so an
OCR-read file is ready only when a **running balance confirms every row**; otherwise it is held with the flag `ocr_weak_verification`. This means layout G
(no running balance) is held even when the reading is exact, which costs review but removes the cancelling-errors case. Measured in the reserved set as held, not as a reading error.

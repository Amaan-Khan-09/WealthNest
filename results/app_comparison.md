# Same synthetic files: WealthNest app (observed) and our pipeline (computed)

| File | WealthNest app, as we saw it | Statement Guard (this repo) |
|---|---|---|
| `1_clean_statement.pdf` | failed, 3 of 3 (toast only) | **ready**: 45 rows; opening + in - out = closing |
| `variant_1page_26rows.pdf` | failed (toast only) | **ready**: 26 rows; opening + in - out = closing |
| `variant_2pages_36rows.pdf` | failed (toast only) | **ready**: 36 rows; opening + in - out = closing |
| `diag_first_debit.pdf` | failed (toast only) | **ready**: 32 rows; opening + in - out = closing |
| `diag_first_credit.pdf` | failed (toast only) | **ready**: 28 rows; opening + in - out = closing |
| `variant_1page_32rows.pdf` | parsed; all 32 lines exact; Accept & import | **ready**: 32 rows; opening + in - out = closing |
| `3_missing_row_caught.pdf` | parsed; all 26 lines exact; Accept & import with no warning, though 1,43,554.84 short | **held (does not add up)**: 26 rows; first break at row 6 |
| `5_scanned_image_only.pdf` | parsed; 49 of 51 lines exact; a credit shown as a debit; Accept & import | **held (cannot read)**: Image-only PDF (no text layer). OCR is not implemented in this prototype, so the statement |

Our files, our layouts; the app may handle real bank formats we have not tried. Neither column measures real statements.

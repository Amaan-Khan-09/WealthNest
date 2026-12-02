"""Our pipeline on the same synthetic files we uploaded to the WealthNest Android app (observations, 30 Nov and 2 Dec 2026).

    python -m bench.app_comparison        # writes results/app_comparison.md

The 'app' column is what we saw on screen (docs/audit/AUDIT_EVIDENCE.md); it is typed here from those notes and is not re-measured.
The 'ours' column is computed now. Both columns use our own synthetic files, so this says nothing about real bank PDFs.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent
D = Decimal
# file: (folder, what we saw in the app)
OBSERVED = {
    "1_clean_statement.pdf": ("samples", "failed, 3 of 3 (toast only)"),
    "variant_1page_26rows.pdf": ("audit", "failed (toast only)"),
    "variant_2pages_36rows.pdf": ("audit", "failed (toast only)"),
    "diag_first_debit.pdf": ("audit", "failed (toast only)"),
    "diag_first_credit.pdf": ("audit", "failed (toast only)"),
    "variant_1page_32rows.pdf": ("audit", "parsed; all 32 lines exact; Accept & import"),
    "3_missing_row_caught.pdf": ("samples", "parsed; all 26 lines exact; Accept & import with no warning, though 1,43,554.84 short"),
    "5_scanned_image_only.pdf": ("samples", "parsed; 49 of 51 lines exact; a credit shown as a debit; Accept & import"),
}


def ours(folder: str, name: str) -> tuple[str, str]:
    data = (ROOT / "fixtures" / folder / name).read_bytes()
    st = process(data, name=name)
    if st.status.value == "UNSUPPORTED":
        from statement_guard.ocr_reader import available
        if available():                                   # optional OCR installed: report that reading too
            o = process(data, name=name, ocr=True)
            return f"OCR off: held. OCR on: {'ready' if o.importable else 'held'}", f"{len(o.txns)} rows read by OCR; " + ("every running balance confirms them" if o.importable else "; ".join(sorted({f.code for f in o.errors()})))
        return "held (scan; OCR is optional and off)", "no text layer"
    rows = f"{len(st.txns)} rows"
    if st.importable:
        return "ready", f"{rows}; opening + in - out = closing"
    gap = next((f for f in st.errors() if f.code == "balance_break" and f.row_idx is not None), None)
    where = f"; first break at row {gap.row_idx + 1}" if gap else ""
    return "held (does not add up)", rows + where


def main() -> None:
    lines = ["# Same synthetic files: WealthNest app (observed) and our pipeline (computed)", "",
             "| File | WealthNest app, as we saw it | Statement Guard (this repo) |", "|---|---|---|"]
    summary = {}
    for name, (folder, seen) in OBSERVED.items():
        verdict, detail = ours(folder, name)
        summary[name] = {"app": seen, "ours": verdict, "detail": detail}
        lines.append(f"| `{name}` | {seen} | **{verdict}**: {detail} |")
    lines += ["", "Our files, our layouts; the app may handle real bank formats we have not tried. Neither column measures real statements.", ""]
    (ROOT / "results" / "app_comparison.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    (ROOT / "results" / "app_comparison.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

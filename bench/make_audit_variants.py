"""Four clean synthetic statements that differ only in rows and pages, to find what makes a statement fail in a live import.

    python -m bench.make_audit_variants        # writes fixtures/audit/variant_*.pdf and variant_*.truth.json

Why: `1_clean_statement.pdf` (2 pages, 45 rows) failed to import every time we tried it, while `3_missing_row_caught.pdf`
(1 page, 26 rows) imported. These files separate "number of rows" from "number of pages". Same bank layout, same wording,
nothing defective. Nothing here is a real statement.
"""
from __future__ import annotations

import json
import random
from decimal import Decimal
from pathlib import Path

import pymupdf

from .generator import LAYOUTS, build_ledger, render_pdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fixtures" / "audit"
SPECS = {"variant_1page_26rows": (26, 970001), "variant_1page_32rows": (32, 970002),
         "variant_2pages_36rows": (36, 970003), "variant_2pages_45rows": (45, 970004)}


def build(n_rows: int, seed: int) -> tuple[bytes, dict]:
    opening, rows = build_ledger(random.Random(seed), n_rows, wide=False, overdraft=False)
    d = sum((r.debit or Decimal(0) for r in rows), Decimal(0))
    c = sum((r.credit or Decimal(0) for r in rows), Decimal(0))
    pdf = render_pdf(LAYOUTS["A"], opening, rows[-1].balance, rows, d, c, "clean", seed)
    truth = {"rows": n_rows, "pages": len(pymupdf.open(stream=pdf, filetype="pdf")), "opening": str(opening),
             "closing": str(rows[-1].balance), "money_in": str(c), "money_out": str(d),
             "first": rows[0].to_json(), "last": rows[-1].to_json()}
    return pdf, truth


def diagnostics() -> dict[str, tuple[bytes, str]]:
    """Two files built to test one idea: does the live app's result depend on whether the statement adds up?
    `diag_3_restored_27rows` is the ledger behind 3_missing_row_caught.pdf with the missing salary put back (it adds up).
    `diag_variant26_missing_row` is variant_1page_26rows.pdf with one printed line removed (it does not add up)."""
    from .generator import make_fixture
    restored = make_fixture("A", 120217, "clean")
    opening, rows = build_ledger(random.Random(970001), 26, wide=False, overdraft=False)
    d = sum((r.debit or Decimal(0) for r in rows), Decimal(0))
    c = sum((r.credit or Decimal(0) for r in rows), Decimal(0))
    printed = rows[:10] + rows[11:]
    broken = render_pdf(LAYOUTS["A"], opening, rows[-1].balance, printed, d, c, "clean", 970001)
    def trimmed(seed: int, n: int, want_debit_first: bool, note: str):
        """Same ledger with leading lines dropped (and the opening balance moved up to match) until the first line is the wanted kind. Still adds up."""
        op, rs = build_ledger(random.Random(seed), n, wide=False, overdraft=False)
        k = 0
        while (rs[k].debit is not None) != want_debit_first:
            k += 1
        op2, rs2 = rs[k - 1].balance if k else op, rs[k:]
        d2 = sum((r.debit or Decimal(0) for r in rs2), Decimal(0))
        c2 = sum((r.credit or Decimal(0) for r in rs2), Decimal(0))
        return render_pdf(LAYOUTS["A"], op2, rs2[-1].balance, rs2, d2, c2, "clean", seed), note
    first_debit = trimmed(970002, 34, True, "clean, adds up, FIRST line is a debit (built from the 32-row file that parsed)")
    first_credit = trimmed(970001, 30, False, "clean, adds up, FIRST line is a credit (built from the 26-row file that failed)")
    return {"diag_first_debit": first_debit, "diag_first_credit": first_credit, "diag_3_restored_27rows": (restored.pdf, "adds up; same ledger as 3_missing_row_caught.pdf with the missing salary restored"),
            "diag_variant26_missing_row": (broken, "does not add up; variant_1page_26rows.pdf with its 11th line removed")}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (n, seed) in SPECS.items():
        pdf, truth = build(n, seed)
        (OUT / f"{name}.pdf").write_bytes(pdf)
        (OUT / f"{name}.truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
        print(f"{name}.pdf: {truth['rows']} rows, {truth['pages']} page(s), opening {truth['opening']}, closing {truth['closing']}")
    for name, (pdf, note) in diagnostics().items():
        (OUT / f"{name}.pdf").write_bytes(pdf)
        print(f"{name}.pdf: {note}")


if __name__ == "__main__":
    main()

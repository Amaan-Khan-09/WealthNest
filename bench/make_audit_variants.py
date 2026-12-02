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


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (n, seed) in SPECS.items():
        pdf, truth = build(n, seed)
        (OUT / f"{name}.pdf").write_bytes(pdf)
        (OUT / f"{name}.truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
        print(f"{name}.pdf: {truth['rows']} rows, {truth['pages']} page(s), opening {truth['opening']}, closing {truth['closing']}")


if __name__ == "__main__":
    main()

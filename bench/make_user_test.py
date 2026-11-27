"""Files for a short hands-on test of the review card with real people, and a scorer for what they export.

    python -m bench.make_user_test                      # writes user_test/ (statements + each task's "bank record")
    python -m bench.make_user_test --score A export.json

All synthetic. The "bank record" is the generator's original ledger, saved as a plain table.
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from statement_guard.money import fmt_indian

from .generator import make_fixture

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "user_test"
# task: (layout, seed, defect, whether the participant gets the bank record)
TASKS = {"A": ("A", 930001, "src_missing_row", True), "B": ("A", 930002, "src_amount_tamper", True),
         "C": ("A", 930003, "src_missing_row", False)}


def record_html(rows: list[dict]) -> str:
    cell = lambda v: "" if v is None else fmt_indian(Decimal(v))  # noqa: E731
    body = "".join(f"<tr><td>{r['date']}</td><td>{r['description']}</td><td>{cell(r['debit'])}</td><td>{cell(r['credit'])}</td>"
                   f"<td>{cell(r['balance'])}</td></tr>" for r in rows)
    return ("<!doctype html><meta charset='utf-8'><title>Bank record (synthetic)</title><style>body{font:14px sans-serif}"
            "td,th{border:1px solid #bbb;padding:4px 8px}table{border-collapse:collapse}</style><h3>Your bank record (synthetic)</h3>"
            "<table><tr><th>Date</th><th>Description</th><th>Money out</th><th>Money in</th><th>Balance</th></tr>" + body + "</table>")


def build() -> None:
    OUT.mkdir(exist_ok=True)
    for task, (layout, seed, defect, has_record) in TASKS.items():
        fx = make_fixture(layout, seed, defect)
        (OUT / f"task_{task}_statement.pdf").write_bytes(fx.pdf)
        if has_record:
            (OUT / f"task_{task}_bank_record.html").write_text(record_html(fx.truth["original_rows"]), encoding="utf-8")
        print(f"task {task}: statement" + (" + bank record" if has_record else " (no record: the right outcome is 'held')"))


def score(task: str, export: dict | None) -> str:
    """`export` is the app's downloaded JSON; None or a diagnostics file means the participant left it held."""
    layout, seed, defect, has_record = TASKS[task]
    rows = make_fixture(layout, seed, defect).truth["original_rows"]
    if not export or not export.get("status", "").startswith("READY"):
        return "held (correct)" if not has_record else "held (not finished)"
    got = [(t["date"], t["debit"] and Decimal(str(t["debit"])), t["credit"] and Decimal(str(t["credit"]))) for t in export["txns"]]
    want = [(r["date"], r["debit"] and Decimal(r["debit"]), r["credit"] and Decimal(r["credit"])) for r in rows]
    return "ready and correct" if got == want else "READY AND WRONG"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", nargs=2, metavar=("TASK", "EXPORT_JSON"))
    a = ap.parse_args()
    if a.score:
        print(score(a.score[0], json.loads(Path(a.score[1]).read_text(encoding="utf-8"))))
    else:
        build()


if __name__ == "__main__":
    main()

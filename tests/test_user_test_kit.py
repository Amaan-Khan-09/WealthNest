"""The scorer used for hands-on tests with people."""
import json
from datetime import date
from decimal import Decimal

from bench.make_user_test import TASKS, score
from bench.generator import make_fixture
from statement_guard.export import to_json
from statement_guard.pipeline import process
from statement_guard.resolve import apply_amount, apply_missing_row, explain


def test_scorer_tells_correct_wrong_and_held_apart():
    layout, seed, defect, _ = TASKS["A"]
    fx = make_fixture(layout, seed, defect)
    st = process(fx.pdf)
    flag = next(f for f in st.errors() if f.code == "balance_break")
    gone = fx.truth["source_defect"]["removed"]
    side = "debit" if gone["debit"] else "credit"
    right = apply_missing_row(st, flag.row_idx, date.fromisoformat(gone["date"]), "x", side, Decimal(gone[side]))
    amount = next(e for e in explain(st, flag) if e.kind == "amount")
    wrong = apply_amount(st, flag.row_idx, amount.direction, amount.amount)
    assert score("A", json.loads(to_json(right))) == "ready and correct"
    assert score("A", json.loads(to_json(wrong))) == "READY AND WRONG"
    assert score("A", json.loads(to_json(st))) == "held (not finished)"
    assert score("C", None) == "held (correct)"

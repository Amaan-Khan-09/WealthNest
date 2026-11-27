"""Guided resolution: every explanation that balances is listed, nothing is applied without values from the user."""
from datetime import date
from decimal import Decimal

import pytest

from bench.generator import make_fixture
from statement_guard.models import Status, Statement, Txn
from statement_guard.pipeline import process
from statement_guard.resolve import (AMOUNT, BALANCE, DUPLICATE, MISSING, apply_amount, apply_balance, apply_missing_row,
                                     apply_remove, confirm_previous, explain, read_break)
from statement_guard.validate import validate

D = Decimal


def held(layout, seed, category):
    fx = make_fixture(layout, seed, category)
    st = process(fx.pdf, mode="full_fixed")
    flag = next(f for f in st.errors() if f.code == "balance_break")
    return fx, st, flag, {e.kind: e for e in explain(st, flag)}


def matches_ledger(st, fx) -> bool:
    rows = fx.truth["original_rows"]
    return len(st.txns) == len(rows) and all(
        (t.date.isoformat(), t.debit, t.credit) == (r["date"], D(r["debit"]) if r["debit"] else None,
                                                    D(r["credit"]) if r["credit"] else None)
        for t, r in zip(st.txns, rows))


def test_missing_salary_has_two_explanations_that_both_balance():
    fx, st, flag, ex = held("A", 120217, "src_missing_row")
    assert flag.row_idx == fx.truth["source_defect"]["row"]
    assert ex[AMOUNT].clears_all and ex[MISSING].clears_all
    assert ex[MISSING].amount == D("143554.84") and ex[MISSING].direction == "credit"


def test_informed_reviewer_adds_the_missing_row_and_gets_the_true_ledger():
    fx, st, flag, _ = held("A", 120217, "src_missing_row")
    gone = fx.truth["source_defect"]["removed"]
    new = apply_missing_row(st, flag.row_idx, date.fromisoformat(gone["date"]), gone["description"], "credit", D(gone["credit"]))
    assert new.status == Status.READY_REVIEWED and matches_ledger(new, fx) and new.reviewer_edits


def test_known_limit_balancing_number_under_the_wrong_explanation_is_accepted_and_wrong():
    """Arithmetic cannot tell the two apart. This is why nothing is pre-filled and a record check is required."""
    fx, st, flag, ex = held("A", 120217, "src_missing_row")
    new = apply_amount(st, flag.row_idx, ex[AMOUNT].direction, ex[AMOUNT].amount)
    assert new.importable and not matches_ledger(new, fx)


def test_a_mistyped_amount_stays_held():
    fx, st, flag, _ = held("A", 120217, "src_missing_row")
    gone = fx.truth["source_defect"]["removed"]
    new = apply_missing_row(st, flag.row_idx, date.fromisoformat(gone["date"]), "x", "credit", D(gone["credit"]) + 1000)
    assert not new.importable


def test_altered_amount_resolved_with_the_recorded_amount():
    fx, st, flag, ex = held("A", 1011, "src_amount_tamper")
    row = fx.truth["original_rows"][flag.row_idx]
    side = "debit" if row["debit"] else "credit"
    new = apply_amount(st, flag.row_idx, side, D(row[side]))
    assert new.status == Status.READY_REVIEWED and matches_ledger(new, fx)
    assert AMOUNT in ex


def test_duplicated_line_can_be_removed():
    fx = make_fixture("A", 1008, "src_dup_row")
    st = process(fx.pdf, mode="full_fixed")
    flag = next(f for f in st.errors() if f.code == "balance_break")
    ex = {e.kind: e for e in explain(st, flag)}
    assert ex[DUPLICATE].clears_all
    new = apply_remove(st, flag.row_idx)
    assert new.importable and matches_ledger(new, fx)


def test_wrong_printed_balance_is_offered_only_when_the_next_line_confirms_it():
    bal, rows = D("1000.00"), []
    for i in range(5):
        bal -= D("10.00")
        rows.append(Txn(idx=i, page=1, date=date(2026, 1, i + 1), debit=D("10.00"), balance=bal, raw={"balance": "x"}))
    st = Statement(opening=D("1000.00"), closing=bal, txns=rows)
    st.txns[2].balance += D("500.00")
    st = validate(st)
    flag = next(f for f in st.errors() if f.code == "balance_break")
    ex = {e.kind: e for e in explain(st, flag)}
    assert ex[BALANCE].clears_all and ex[BALANCE].amount == D("970.00")
    assert apply_balance(st, 2, D("970.00")).importable


@pytest.mark.parametrize("side,amount", [("sideways", D(5)), ("debit", D(0)), ("debit", D(-3)), ("debit", D("NaN"))])
def test_invalid_input_is_rejected(side, amount):
    _, st, flag, _ = held("A", 120217, "src_missing_row")
    with pytest.raises(ValueError):
        apply_amount(st, flag.row_idx, side, amount)


def test_non_balance_flags_have_no_break_explanations():
    _, st, _, _ = held("A", 120217, "src_missing_row")
    other = next(f for f in st.errors() if f.code != "balance_break")
    assert explain(st, other) == [] and read_break(st, other) is None


def test_previous_line_from_the_record_rejects_the_wrong_explanation_and_accepts_the_true_one():
    fx, st, flag, ex = held("A", 120217, "src_missing_row")
    gone = fx.truth["source_defect"]["removed"]
    i = flag.row_idx
    wrong = apply_amount(st, i, ex[AMOUNT].direction, ex[AMOUNT].amount)
    with pytest.raises(ValueError) as err:
        confirm_previous(wrong, i, D(gone["credit"]))        # the record shows the salary just before the payment
    assert "142" not in str(err.value) and "143" not in str(err.value)
    right = apply_missing_row(st, i, date.fromisoformat(gone["date"]), "x", "credit", D(gone["credit"]))
    confirm_previous(right, i + 1, D(gone["credit"]))


def test_copying_the_previous_line_from_the_statement_defeats_the_check():
    """Stated limit: the fact has to come from the record."""
    _, st, flag, ex = held("A", 120217, "src_missing_row")
    i = flag.row_idx
    above = st.txns[i - 1]
    wrong = apply_amount(st, i, ex[AMOUNT].direction, ex[AMOUNT].amount)
    confirm_previous(wrong, i, above.debit if above.debit is not None else above.credit)

"""Guided resolution of a broken running balance.

A wrong amount, a missing transaction, a wrong printed balance and a repeated line can all show up as the same
break in the running balance. Arithmetic cannot say which happened. So this module
  * lists every explanation that WOULD make the statement add up (each is tried and re-checked),
  * pre-fills nothing: the user picks one and supplies the values from their bank record,
  * applies it through the same validation as everything else.
It never decides which explanation is true.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .models import Flag, Statement
from .money import fmt_indian
from .review import apply_table_edits, table_rows

ZERO = Decimal(0)
AMOUNT, MISSING, BALANCE, DUPLICATE = "amount", "missing_row", "balance", "duplicate"


@dataclass(frozen=True)
class Explanation:
    kind: str
    title: str
    needs: str                      # what the printed balances would require if this explanation is true
    direction: str | None = None    # information for the user; never pre-filled into an input
    amount: Decimal | None = None
    clears_all: bool = False        # applying it makes the whole statement pass every check


@dataclass(frozen=True)
class Break:
    row_idx: int
    previous_balance: Decimal
    printed_balance: Decimal
    movement: Decimal               # printed_balance - previous_balance
    row_signed: Decimal             # what the line itself says
    gap: Decimal                    # movement - row_signed


def _direction(signed: Decimal) -> str:
    return "credit" if signed > 0 else "debit"


def _money(v: Decimal) -> str:
    return ("-" if v < 0 else "") + f"₹{fmt_indian(abs(v))}"


WORDS = {"credit": "money in", "debit": "money out"}


def read_break(stmt: Statement, flag: Flag) -> Break | None:
    if flag.code != "balance_break" or flag.row_idx is None:
        return None
    t = stmt.txns[flag.row_idx]
    prev = stmt.txns[t.idx - 1].balance if t.idx > 0 else stmt.opening
    if prev is None or t.balance is None or t.signed is None:
        return None
    movement = t.balance - prev
    return Break(t.idx, prev, t.balance, movement, t.signed, movement - t.signed)


def _is_repeat(stmt: Statement, i: int) -> bool:
    if i == 0:
        return False
    a, b = stmt.txns[i - 1], stmt.txns[i]
    return (a.date, a.debit, a.credit, a.balance) == (b.date, b.debit, b.credit, b.balance)


# ----------------------------------------------------------------------------- applying one explanation
def apply_amount(stmt: Statement, i: int, direction: str, amount: Decimal) -> Statement:
    _check(direction, amount)
    rows = table_rows(stmt)
    rows[i]["debit"] = rows[i]["credit"] = None
    rows[i][direction] = amount
    return apply_table_edits(stmt, rows)


def apply_missing_row(stmt: Statement, i: int, when: date, description: str, direction: str, amount: Decimal) -> Statement:
    """Insert a transaction just above row i. Its running balance follows from the row above it."""
    _check(direction, amount)
    prev = stmt.txns[i - 1].balance if i > 0 else stmt.opening
    if prev is None:
        raise ValueError("no balance above this line to continue from")
    new = {"_orig": None, "date": when, "description": description, "debit": None, "credit": None,
           "balance": prev + (amount if direction == "credit" else -amount)}
    new[direction] = amount
    rows = table_rows(stmt)
    rows.insert(i, new)
    return apply_table_edits(stmt, rows)


def apply_balance(stmt: Statement, i: int, balance: Decimal) -> Statement:
    rows = table_rows(stmt)
    rows[i]["balance"] = balance
    return apply_table_edits(stmt, rows)


def apply_remove(stmt: Statement, i: int) -> Statement:
    rows = table_rows(stmt)
    del rows[i]
    return apply_table_edits(stmt, rows)


def _check(direction: str, amount: Decimal) -> None:
    if direction not in ("debit", "credit"):
        raise ValueError("direction must be debit or credit")
    if amount is None or not amount.is_finite() or amount <= 0:
        raise ValueError("amount must be a positive number")


# ----------------------------------------------------------------------------- one independent fact from the record
def confirm_previous(corrected: Statement, line: int, amount: Decimal | None) -> None:
    """`line` is where the highlighted transaction sits after the correction. `amount` is what the user's bank record
    shows immediately before it (None: the record shows nothing before it). Raises if the correction implies something
    else. The message never reveals the expected value. Copying the value from the statement defeats this check."""
    before = corrected.txns[line - 1] if line > 0 else None
    implied = None if before is None else (before.debit if before.debit is not None else before.credit)
    if amount != implied:
        raise ValueError("the transaction your record shows just before this one does not fit this explanation; "
                         "check which explanation is true, or keep the file held")


# ----------------------------------------------------------------------------- listing explanations
def explain(stmt: Statement, flag: Flag) -> list[Explanation]:
    b = read_break(stmt, flag)
    if b is None:
        return []
    i, t = b.row_idx, stmt.txns[b.row_idx]
    out: list[Explanation] = []

    if b.movement != 0:
        d, a = _direction(b.movement), abs(b.movement)
        out.append(Explanation(AMOUNT, "This line's amount (or direction) is different",
                               f"this line would have to be {_money(a)} {WORDS[d]}", d, a,
                               apply_amount(stmt, i, d, a).importable))
    if b.gap != 0 and (i > 0 or stmt.opening is not None):
        d, a = _direction(b.gap), abs(b.gap)
        # trial date: the flagged line's own date keeps date order and the printed period satisfied
        when = t.date or (stmt.txns[i - 1].date if i > 0 else stmt.period_start)
        trial = apply_missing_row(stmt, i, when, "(trial)", d, a)
        out.append(Explanation(MISSING, "A transaction is missing just above this line",
                               f"the missing line would be {_money(a)} {WORDS[d]}", d, a, trial.importable))
    # the printed balance itself is wrong: only worth offering if the next line breaks the opposite way
    if i + 1 < len(stmt.txns):
        n = stmt.txns[i + 1]
        fixed = b.previous_balance + b.row_signed
        if n.balance is not None and n.signed is not None and n.balance - fixed == n.signed:
            out.append(Explanation(BALANCE, "This line's printed balance is different",
                                   f"this line's balance would have to be {_money(fixed)}", None, fixed,
                                   apply_balance(stmt, i, fixed).importable))
    if _is_repeat(stmt, i):
        out.append(Explanation(DUPLICATE, "This line appears twice", "removing the repeated line",
                               clears_all=apply_remove(stmt, i).importable))
    return out

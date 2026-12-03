"""Small statements drawn without our generator. Found by an outside review: whole-rupee amounts gave zero rows and the app crashed."""
import io
from decimal import Decimal
from pathlib import Path

import pymupdf
import pytest
from streamlit.testing.v1 import AppTest

from statement_guard.models import Status
from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent
D = Decimal


def statement(rows, opening="1,000.00", closing="1,500.00", headers=("Date", "Description", "Debit", "Credit", "Balance")) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    xs = (50, 130, 340, 420, 500)
    page.insert_text((50, 50), "Example Bank (synthetic)", fontsize=14)
    page.insert_text((50, 80), f"Opening Balance: {opening}", fontsize=10)
    y = 110
    for x, text in zip(xs, headers):
        page.insert_text((x, y), text, fontsize=10)
    for row in rows:
        y += 18
        for x, text in zip(xs, row):
            if text:
                page.insert_text((x, y), text, fontsize=10)
    page.insert_text((50, y + 30), f"Closing Balance: {closing}", fontsize=10)
    return doc.tobytes()


def two(credit="750.00", b1="1,750.00", debit="250.00", b2="1,500.00", blank=""):
    return [("01/01/2026", "Salary credit", blank, credit, b1), ("02/01/2026", "Rent payment", debit, blank, b2)]


@pytest.mark.parametrize("pdf", [
    statement(two()),
    statement(two("750", "1,750", "250", "1,500")),                                    # whole rupees in rows, paise in the summary
    statement(two("750", "1750", "250", "1500"), opening="1000", closing="1500"),      # whole rupees everywhere
    statement(two(blank="0.00")),                                                      # 0.00 printed in the unused column
    statement(two(), headers=("Txn Date", "Particulars", "Withdrawal", "Deposit", "Closing Balance")),
], ids=["decimals", "whole_rows", "whole_everywhere", "zero_in_unused", "other_headers"])
def test_two_row_statement_is_read_exactly(pdf):
    st = process(pdf)
    assert st.status == Status.READY, [f.code for f in st.errors()]
    assert [(t.debit, t.credit, t.balance) for t in st.txns] == [(None, D("750"), D("1750")), (D("250"), None, D("1500"))]


@pytest.mark.parametrize("debit", ["350.00", "350"])
def test_a_changed_amount_is_held(debit):
    rows = two(debit=debit) if "." in debit else two("750", "1,750", debit, "1,500")
    st = process(statement(rows))
    assert st.status == Status.NEEDS_REVIEW and any(f.code == "balance_break" and f.row_idx == 1 for f in st.errors())


def test_a_table_we_cannot_read_is_held_and_the_app_explains_instead_of_crashing():
    pdf = statement([("01/01/2026", "Salary credit", "", "seven fifty", "")])
    st = process(pdf, name="unreadable_table.pdf")
    assert not st.importable and not st.txns
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()
    for key, value in (("pdf", pdf), ("name", "unreadable_table.pdf"), ("stmt", st), ("original", st), ("rev", 1), ("view", None)):
        at.session_state[key] = value
    at.run()
    assert not at.exception
    assert any("Layout not supported" in i.value for i in at.info)

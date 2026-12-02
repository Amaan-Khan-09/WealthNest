"""Behaviours we saw go wrong in a live import app (docs/audit/OBSERVED_FAILURES.md), turned into requirements for our own project."""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from statement_guard.export import to_csv, to_json
from statement_guard.models import Status
from statement_guard.pipeline import process
from statement_guard.resolve import read_break

ROOT = Path(__file__).resolve().parent.parent
D = Decimal


def run(name: str, folder: str = "samples"):
    return process((ROOT / "fixtures" / folder / name).read_bytes(), name=name)


def test_clean_two_page_statement_is_read_completely_and_is_ready():
    st = run("1_clean_statement.pdf")
    assert st.status == Status.READY and len(st.txns) == 45 and st.page_count == 2
    assert (st.opening, st.closing) == (D("1009690.96"), D("2174687.55"))
    assert sum((t.credit or D(0) for t in st.txns), D(0)) == D("1447539.71")
    assert sum((t.debit or D(0) for t in st.txns), D(0)) == D("282543.12")


def test_statement_that_does_not_add_up_is_held_and_names_the_row_and_the_gap():
    """The live app showed 'Accept & import' here, with no warning."""
    st = run("3_missing_row_caught.pdf")
    assert st.status == Status.NEEDS_REVIEW and not st.importable
    flag = next(f for f in st.errors() if f.code == "balance_break")
    b = read_break(st, flag)
    assert b.row_idx == 5 and abs(b.gap) == D("143554.84")


def test_every_line_of_the_held_statement_is_still_read_correctly():
    """The live app read all 26 lines correctly; so must we, even when we hold the file."""
    st = run("3_missing_row_caught.pdf")
    assert len(st.txns) == 26
    assert (st.opening, st.closing) == (D("41356.66"), D("779209.90"))
    assert (st.txns[0].date.isoformat(), st.txns[0].credit) == ("2025-05-12", D("23647.81"))
    assert (st.txns[5].date.isoformat(), st.txns[5].debit) == ("2025-05-22", D("1172.93"))


def test_paise_are_never_rounded_in_any_export():
    """The live app's edit screen showed the closing balance as 7,79,210 for a printed 7,79,209.90."""
    st = run("3_missing_row_caught.pdf")
    assert json.loads(to_json(st))["closing"] == "779209.90"
    assert "1172.93" in to_csv(st) and "23647.81" in to_csv(st)


def test_a_file_that_cannot_be_read_says_which_file_and_why():
    """The live app showed only 'Parsing failed for 1 statement': no file name, no reason."""
    for name, data in (("5_scanned_image_only.pdf", (ROOT / "fixtures/samples/5_scanned_image_only.pdf").read_bytes()),
                       ("broken.pdf", b"%PDF-1.4 not really a pdf")):
        st = process(data, name=name)
        assert st.status == Status.UNSUPPORTED and not st.importable
        assert st.source_name == name
        assert st.errors() and all(f.message.strip() for f in st.errors())


@pytest.mark.parametrize("name", ["variant_1page_26rows", "variant_1page_32rows", "variant_2pages_36rows", "variant_2pages_45rows"])
def test_clean_statements_of_any_size_are_ready_and_exact(name):
    """Rows and pages were varied to find what fails in a live import. None of them may fail here."""
    truth = json.loads((ROOT / "fixtures" / "audit" / f"{name}.truth.json").read_text(encoding="utf-8"))
    st = run(f"{name}.pdf", "audit")
    assert st.status == Status.READY and len(st.txns) == truth["rows"] and st.page_count == truth["pages"]
    assert (str(st.opening), str(st.closing)) == (truth["opening"], truth["closing"])


def test_a_scan_read_with_one_salary_shown_as_a_debit_is_held_at_that_row():
    """The live app showed the 1 Apr salary credit of 25,423.33 as a debit and still offered Accept & import. The closing balance it
    showed was the printed one, so only a check of the lines against the balances could notice."""
    from statement_guard.ocr_gate import verify_external_extraction

    t = json.loads((ROOT / "fixtures" / "dev" / "B_scan_only_2011.truth.json").read_text(encoding="utf-8"))
    rows = [{k: r[k] for k in ("date", "description", "debit", "credit", "balance")} for r in t["printed_rows"]]
    i = next(k for k, r in enumerate(rows) if "N000298708" in r["description"])
    rows[i]["debit"], rows[i]["credit"] = rows[i]["credit"], rows[i]["debit"]
    st = verify_external_extraction(rows, opening=t["opening"], closing=t["closing"], reader_name="as displayed",
                                    source_name="5_scanned_image_only.pdf")
    assert st.status == Status.NEEDS_REVIEW and not st.importable
    assert any(f.code == "balance_break" and f.row_idx == i for f in st.errors())


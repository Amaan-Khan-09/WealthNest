"""Smoke test of the Streamlit demo's real entry point (no browser needed)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


def banner_text(at: AppTest) -> str:
    return " ".join(m.value for m in (list(at.success) + list(at.error) + list(at.warning)))


def test_landing_then_clean_then_error_sample():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("Pick a sample" in i.value for i in at.info)
    labels = [b.label for b in at.sidebar.button]
    assert len(labels) == 7 and labels[0] == "Two statements at once"
    at.sidebar.button[1].click().run()
    assert not at.exception
    assert "READY TO IMPORT" in banner_text(at)
    at.sidebar.button[2].click().run()          # amount mismatch sample
    assert not at.exception
    assert "NEEDS REVIEW" in banner_text(at)
    at.sidebar.button[5].click().run()          # image-only sample
    assert "UNSUPPORTED" in banner_text(at)


def test_reviewer_can_fix_the_mismatch_and_unlock_import():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[2].click().run()
    assert "NEEDS REVIEW" in banner_text(at)
    from statement_guard.pipeline import process
    st0 = process((Path(__file__).resolve().parent.parent / "fixtures/samples/2_amount_mismatch_caught.pdf").read_bytes())
    bad = min(f.row_idx for f in st0.errors() if f.code == "balance_break")
    t = st0.txns[bad]
    # apply the fix through the same review API the Re-validate button uses
    from statement_guard.review import apply_table_edits, table_rows
    rows = table_rows(st0)
    delta = t.balance - st0.txns[bad - 1].balance
    rows[bad]["debit" if delta < 0 else "credit"] = abs(delta)
    fixed = apply_table_edits(st0, rows)
    assert fixed.importable, [f.message for f in fixed.errors()]


def test_switching_pipeline_reprocesses_the_same_file():
    """The baseline (no checks) imports the defective sample; the guarded pipeline stops it."""
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[2].click().run()
    assert "NEEDS REVIEW" in banner_text(at)
    at.sidebar.selectbox[0].select("baseline").run()
    assert not at.exception
    assert "WITHOUT ANY CHECKS" in banner_text(at)
    assert "Every check passed" not in banner_text(at)          # a no-check mode must never claim checks passed
    at.sidebar.selectbox[0].select("full_fixed").run()
    assert "NEEDS REVIEW" in banner_text(at)


def test_deep_link_opens_a_sample_directly():
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["sample"] = "3"
    at.run()
    assert not at.exception
    assert "NEEDS REVIEW" in banner_text(at)


def test_ninety_second_demo_path():
    """Sample 6: correct file, wrong simple reading is imported unchecked, held with checks, read right by the full pipeline."""
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[6].click().run()
    at.sidebar.selectbox[0].select("baseline").run()
    assert "WITHOUT ANY CHECKS" in banner_text(at)
    assert any(m.label == "Money out (as read)" and m.value == "\u20b90.00" for m in at.metric)
    at.sidebar.selectbox[0].select("validated").run()
    assert "NEEDS REVIEW" in banner_text(at) and any("Check row 2" in h.value for h in at.subheader)
    at.sidebar.selectbox[0].select("full_fixed").run()
    assert "READY TO IMPORT" in banner_text(at)
    assert any(m.label == "Money out (as read)" and m.value == "\u20b95,05,372.51" for m in at.metric)


BEFORE = "Amount of the transaction just before it"


def choose(at, label, value):
    next(r for r in at.radio if r.label == label).set_value(value).run()


def test_review_card_prefills_nothing_and_needs_confirmation():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[2].click().run()                              # amount mismatch sample
    why = next(r for r in at.radio if r.label == "What the record shows")
    assert why.value == "hold"                                      # held is the default
    assert not [b for b in at.button if b.key == "apply_fix"]       # no one-click correction exists
    choose(at, "What the record shows", "amount")
    amount = next(t for t in at.text_input if t.label == "Amount")
    assert amount.value == ""                                       # nothing pre-filled
    assert next(b for b in at.button if b.key == "apply_fix").disabled
    choose(at, "Money in or out?", "credit")
    next(t for t in at.text_input if t.label == "Amount").input("77,036.78").run()
    prev = at.session_state["stmt"].txns[2]
    next(t for t in at.text_input if t.label == BEFORE).input(str(prev.debit or prev.credit)).run()
    next(c for c in at.checkbox if "bank" in c.label).check().run()
    next(b for b in at.button if b.key == "apply_fix").click().run()
    assert not at.exception
    assert "human-reviewed" in banner_text(at)


def test_review_card_offers_both_explanations_for_the_missing_salary_and_applies_the_true_one():
    from datetime import date
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[3].click().run()                              # sample 3
    assert any("different explanations" in w.value for w in at.warning)
    texts = " ".join(t.value for t in at.text)
    assert "amount (or direction) is different" in texts and "transaction is missing" in texts
    choose(at, "What the record shows", "missing_row")
    choose(at, "Money in or out?", "credit")
    next(t for t in at.text_input if t.label == "Amount").input("1,43,554.84").run()
    at.date_input[0].set_value(date(2025, 5, 21)).run()
    next(t for t in at.text_input if t.label == BEFORE).input("1,43,554.84").run()
    next(c for c in at.checkbox if "bank" in c.label).check().run()
    next(b for b in at.button if b.key == "apply_fix").click().run()
    assert not at.exception
    assert "human-reviewed" in banner_text(at)
    assert any("What changed" in m.value for m in at.markdown)


def test_wrong_explanation_is_refused_when_the_record_shows_another_line_before():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[3].click().run()
    choose(at, "What the record shows", "amount")
    choose(at, "Money in or out?", "credit")
    next(t for t in at.text_input if t.label == "Amount").input("1,42,381.91").run()
    next(t for t in at.text_input if t.label == BEFORE).input("1,43,554.84").run()
    next(c for c in at.checkbox if "bank" in c.label).check().run()
    next(b for b in at.button if b.key == "apply_fix").click().run()
    assert not at.exception and "NEEDS REVIEW" in banner_text(at)
    assert any("does not fit this explanation" in e.value for e in at.error)


def test_incomplete_correction_shows_an_error_and_stays_held():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[3].click().run()
    choose(at, "What the record shows", "missing_row")
    next(c for c in at.checkbox if "bank" in c.label).check().run()
    next(b for b in at.button if b.key == "apply_fix").click().run()
    assert not at.exception and "NEEDS REVIEW" in banner_text(at)
    assert any("money in or money out" in e.value for e in at.error)


def test_unanchored_statement_asks_for_two_balances():
    import json
    root = Path(__file__).resolve().parent.parent
    case = sorted((root / "fixtures" / "holdout").glob("H_clean_*.pdf"))[0]
    truth = json.loads(case.with_suffix(".truth.json").read_text())
    from statement_guard.pipeline import process
    from statement_guard.review import apply_table_edits, table_rows
    from decimal import Decimal
    st0 = process(case.read_bytes())
    assert {f.code for f in st0.errors()} == {"unanchored"}
    ok = apply_table_edits(st0, table_rows(st0), opening=Decimal(truth["opening"]), closing=Decimal(truth["closing"]))
    assert ok.importable
    wrong = apply_table_edits(st0, table_rows(st0), opening=Decimal(truth["opening"]) + 1, closing=Decimal(truth["closing"]))
    assert not wrong.importable                                  # a wrong typed balance is rejected by the checks


def test_two_statements_view_says_which_file_is_held_and_why_then_opens_it():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[0].click().run()
    assert not at.exception
    assert any(h.value == "2 statements checked: 1 ready, 1 held" for h in at.subheader)
    assert any(t.value.startswith("Row 6:") for t in at.text)
    next(b for b in at.button if b.key == "open_3_missing_row_caught.pdf").click().run()
    assert not at.exception
    assert "NEEDS REVIEW" in banner_text(at) and any("Check row 6" in h.value for h in at.subheader)


def test_scan_diagnostics_shown_on_image_only_sample():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[5].click().run()
    assert not at.exception
    assert "UNSUPPORTED" in banner_text(at)
    assert any("Scan diagnostics:" in c.value for c in at.caption)

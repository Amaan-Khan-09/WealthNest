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


def test_reviewer_card_applies_the_correction_only_after_confirmation():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.button[2].click().run()
    apply = next(b for b in at.button if b.key == "apply_hint")
    assert apply.disabled
    next(c for c in at.checkbox if "bank" in c.label).check().run()
    next(b for b in at.button if b.key == "apply_hint").click().run()
    assert not at.exception
    assert "human-reviewed" in banner_text(at)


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
    assert any(t.value.startswith("Row 4:") for t in at.text)
    next(b for b in at.button if b.key == "open_2_amount_mismatch_caught.pdf").click().run()
    assert not at.exception
    assert "NEEDS REVIEW" in banner_text(at) and any("Check row 4" in h.value for h in at.subheader)

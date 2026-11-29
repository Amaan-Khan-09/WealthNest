"""Tests for real-world Indian bank formatting variants (trailing minus, 2-line headers, 2-row statements)."""
from __future__ import annotations

from bench.real_format_stress import _render_stress_pdf, run_stress
from statement_guard.models import Status
from statement_guard.pipeline import process


def test_trailing_minus_and_multiline_header_in_full_fixed():
    for variant in ("M1", "M2", "M3", "M4"):
        clean_pdf, meta = _render_stress_pdf(variant, seed=9100, tamper=False)
        st = process(clean_pdf, mode="full_fixed")
        if variant == "M2":
            # M2 prints unsigned credits alongside trailing-minus debits; recover() confirms direction via balances
            assert st.importable, (variant, [f.message for f in st.errors()])
        else:
            assert st.status == Status.READY, (variant, [f.message for f in st.errors()])
        assert len(st.txns) == meta["n_rows"]

        bad_pdf, _ = _render_stress_pdf(variant, seed=9100, tamper=True)
        bad = process(bad_pdf, mode="full_fixed")
        assert bad.status == Status.NEEDS_REVIEW
        assert not bad.importable


def test_real_format_stress_suite_passes_all_24_cases():
    res = run_stress()
    assert res["clean_ready"] == res["clean_total"] == 16
    assert res["tampered_caught"] == res["tampered_total"] == 8
    assert res["tampered_silent_wrong"] == 0

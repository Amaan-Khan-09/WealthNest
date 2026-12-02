"""Verify the independent-renderer HTML/CSS evaluation set reproduces with zero silent wrong imports."""
from __future__ import annotations

from bench.independent_eval import run_independent_eval


def test_independent_html_eval_zero_false_acceptance():
    res = run_independent_eval()
    assert res["total"] == 10
    for mode in ("validated", "full", "full_fixed"):
        assert res["arms"][mode]["false_acceptance"]["k"] == 0
    assert res["arms"]["full_fixed"]["doc_exact_financial"]["k"] == 10

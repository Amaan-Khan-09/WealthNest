"""Unit, PDF extraction, and error-injection tests for mutual-fund CAS holdings invariants."""
from __future__ import annotations

import io
from decimal import Decimal

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from statement_guard.holdings import (HoldingRow, HoldingsStatement, apply_holdings_edits, holdings_to_csv,
                                     process_holdings, validate_holdings)
from statement_guard.models import Status


def _render_cas_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica", 9)
    y = 800
    for ln in lines:
        c.drawString(36, y, ln)
        y -= 16
    c.save()
    return buf.getvalue()


def _clean_rows() -> list[HoldingRow]:
    return [
        HoldingRow(
            idx=0, amc="HDFC Mutual Fund", folio="1029384/12", isin="INF179K01VQ8",
            scheme="HDFC Mid-Cap Opp Dir Gr",
            opening_units=Decimal("100.000"), inflows=Decimal("25.000"), outflows=Decimal("0.000"),
            closing_units=Decimal("125.000"), nav=Decimal("180.5000"), market_value=Decimal("22562.50"),
        ),
        HoldingRow(
            idx=1, amc="PPFAS Mutual Fund", folio="998877/01", isin="INF879O01027",
            scheme="Parag Parikh Flexi Cap Dir Gr",
            opening_units=Decimal("200.000"), inflows=Decimal("50.000"), outflows=Decimal("10.000"),
            closing_units=Decimal("240.000"), nav=Decimal("82.2500"), market_value=Decimal("19740.00"),
        ),
    ]


def test_clean_holdings_pass_all_invariants():
    st = HoldingsStatement(
        holdings=_clean_rows(),
        declared_amc_totals={"HDFC Mutual Fund": Decimal("22562.50"), "PPFAS Mutual Fund": Decimal("19740.00")},
        declared_portfolio_total=Decimal("42302.50"),
    )
    out = validate_holdings(st)
    assert out.status == Status.READY
    assert out.importable
    assert out.errors() == []


def test_catches_valuation_mismatch_and_unit_rollforward_break_and_total_mismatch():
    # 1. Wrong market value (decimal shift / wrong NAV date)
    r1 = _clean_rows()
    r1[0].market_value = Decimal("2256.25")
    s1 = validate_holdings(HoldingsStatement(holdings=r1, declared_portfolio_total=Decimal("21996.25")))
    assert s1.status == Status.NEEDS_REVIEW
    assert "valuation_mismatch" in {f.code for f in s1.errors()}

    # 2. Dropped SIP purchase (inflows missing -> opening + inflows - outflows != closing_units)
    r2 = _clean_rows()
    r2[1].inflows = Decimal("0.000")
    s2 = validate_holdings(HoldingsStatement(holdings=r2, declared_portfolio_total=Decimal("42302.50")))
    assert s2.status == Status.NEEDS_REVIEW
    assert "unit_rollforward_break" in {f.code for f in s2.errors()}

    # 3. Dropped scheme (rows sum to less than declared AMC/portfolio total)
    r3 = [_clean_rows()[0]]
    s3 = validate_holdings(HoldingsStatement(
        holdings=r3,
        declared_amc_totals={"PPFAS Mutual Fund": Decimal("19740.00")},
        declared_portfolio_total=Decimal("42302.50"),
    ))
    assert s3.status == Status.NEEDS_REVIEW
    codes = {f.code for f in s3.errors()}
    assert "portfolio_total_mismatch" in codes and "amc_total_mismatch" in codes


def test_catches_duplicate_holding_and_unanchored_portfolio():
    r = _clean_rows()
    r.append(r[0].model_copy(update={"idx": 2}))
    s = validate_holdings(HoldingsStatement(holdings=r, declared_portfolio_total=None))
    codes = {f.code for f in s.errors()}
    assert "duplicate_holding" in codes
    assert "unanchored_portfolio" in codes
    assert not s.importable


def test_pdf_cas_roundtrip_clean_and_tampered():
    clean_pdf = _render_cas_pdf([
        "Consolidated Account Summary (Synthetic)",
        "AMC: HDFC Mutual Fund",
        "1029384/12 INF179K01VQ8 HDFC Mid-Cap Opp 100.000 25.000 0.000 125.000 180.5000 22,562.50",
        "AMC Total: 22,562.50",
        "AMC: PPFAS Mutual Fund",
        "998877/01 INF879O01027 Parag Parikh Flexi Cap 200.000 50.000 10.000 240.000 82.2500 19,740.00",
        "AMC Total: 19,740.00",
        "Total Portfolio Value: INR 42,302.50",
    ])
    ok = process_holdings(clean_pdf, name="cas_clean.pdf")
    assert ok.status == Status.READY
    assert len(ok.holdings) == 2

    # Tampered PDF: valuation changed on row 1, portfolio total kept matching tampered sum
    bad_pdf = _render_cas_pdf([
        "Consolidated Account Summary (Synthetic)",
        "AMC: HDFC Mutual Fund",
        "1029384/12 INF179K01VQ8 HDFC Mid-Cap Opp 100.000 25.000 0.000 125.000 180.5000 25,562.50",
        "AMC Total: 25,562.50",
        "Total Portfolio Value: INR 25,562.50",
    ])
    bad = process_holdings(bad_pdf, name="cas_bad.pdf")
    assert bad.status == Status.NEEDS_REVIEW
    assert "valuation_mismatch" in {f.code for f in bad.errors()}


def test_corrupt_bytes_fail_safe_to_unsupported():
    out = process_holdings(b"not a pdf", name="corrupt.pdf")
    assert out.status == Status.UNSUPPORTED
    assert not out.importable


def test_multiline_cas_and_demat_and_reviewer_edit_flow():
    multiline_cas = _render_cas_pdf([
        "Consolidated Account Summary (Synthetic)",
        "Folio No: 556677/09",
        "INF179K01VQ8 HDFC Mid-Cap Opp Dir Gr",
        "Opening Units: 100.000 Inflows: 25.000 Outflows: 5.000 Closing Units: 120.000 NAV: 150.0000 Valuation: INR 18,000.00",
        "Total Portfolio Value: INR 18,000.00",
    ])
    ok = process_holdings(multiline_cas, name="multiline_cas.pdf")
    assert ok.status == Status.READY
    assert len(ok.holdings) == 1 and ok.holdings[0].folio == "556677/09"
    assert ok.holdings[0].bbox is not None

    demat_bad = _render_cas_pdf([
        "NSDL Demat Holdings (Synthetic)",
        "INE002A01018 RELIANCE INDUSTRIES LTD 10.000 2,500.0000 30,000.00",
        "Total Portfolio Value: INR 30,000.00",
    ])
    bad = process_holdings(demat_bad, name="demat_bad.pdf")
    assert bad.status == Status.NEEDS_REVIEW
    assert "valuation_mismatch" in {f.code for f in bad.errors()}

    fixed = apply_holdings_edits(
        bad,
        [{"isin": "INE002A01018", "scheme": "RELIANCE", "closing_units": "10.000", "nav": "2500.0000", "market_value": "25000.00"}],
        declared_total=Decimal("25000.00"),
    )
    assert fixed.status == Status.READY_REVIEWED
    assert fixed.importable
    assert "INE002A01018" in holdings_to_csv(fixed)


def test_holdings_benchmark_has_zero_false_acceptance():
    from bench.holdings_eval import run_benchmark
    res = run_benchmark()
    assert res["total_docs"] == 30
    assert res["guarded_false_acceptance"] == 0
    assert res["guarded_recall"] == res["problem_docs"]
    assert res["guarded_false_alarms"] == 0

"""Tests for scan quality diagnostics, bounded OCR recovery, and the OCR/VLM verification gate."""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from statement_guard.models import Status
from statement_guard.ocr_gate import diagnose_scan, verify_external_extraction

SAMPLES = Path(__file__).resolve().parent.parent / "fixtures" / "samples"


def _make_scan_pdf(px_w: int, px_h: int, draw_lines: bool = True) -> bytes:
    img = Image.new("RGB", (px_w, px_h), color=(255, 255, 255))
    if draw_lines:
        d = ImageDraw.Draw(img)
        for y in range(60, px_h - 60, 40):
            d.line([(40, y), (px_w - 40, y)], fill=(20, 20, 20), width=3)
    ibuf = io.BytesIO()
    img.save(ibuf, format="PNG")
    ibuf.seek(0)
    pbuf = io.BytesIO()
    c = canvas.Canvas(pbuf, pagesize=A4)
    c.drawImage(ImageReader(ibuf), 0, 0, width=A4[0], height=A4[1])
    c.save()
    return pbuf.getvalue()


def test_diagnose_scan_distinguishes_text_blank_low_dpi_and_viable_scan():
    text_diag = diagnose_scan(SAMPLES / "1_clean_statement.pdf")
    assert not text_diag.ocr_viable
    assert text_diag.total_words >= 15

    sample_scan = diagnose_scan(SAMPLES / "5_scanned_image_only.pdf")
    assert sample_scan.total_words < 15
    assert sample_scan.image_count >= 1
    assert sample_scan.median_dpi is not None and sample_scan.contrast_std is not None

    blank_scan = diagnose_scan(_make_scan_pdf(1700, 2400, draw_lines=False))
    assert not blank_scan.ocr_viable
    assert "Blank or washed-out" in blank_scan.recommendation

    low_dpi = diagnose_scan(_make_scan_pdf(400, 560, draw_lines=True))   # ~48 DPI on A4
    assert not low_dpi.ocr_viable
    assert "Low-resolution scan" in low_dpi.recommendation

    good_dpi = diagnose_scan(_make_scan_pdf(1700, 2400, draw_lines=True))  # ~205 DPI on A4
    assert good_dpi.ocr_viable
    assert good_dpi.min_dpi is not None and good_dpi.min_dpi >= 150


def test_verify_external_extraction_and_bounded_ocr_recovery():
    good_rows = [
        {"date": "01/05/2025", "description": "UPI/SALARY", "credit": "50,000.00", "debit": None, "balance": "60,000.00"},
        {"date": "02/05/2025", "description": "RENT", "credit": None, "debit": "12,000.00", "balance": "48,000.00"},
    ]
    ok = verify_external_extraction(good_rows, opening="10,000.00", closing="48,000.00", reader_name="vlm_test")
    assert ok.status == Status.READY and ok.importable

    # Real OCR digit confusion ('12,O00.00') held without recovery, repaired with balance evidence when allowed
    bad_tok = [dict(good_rows[0]), {**good_rows[1], "debit": "12,O00.00"}]
    held_tok = verify_external_extraction(bad_tok, opening="10,000.00", closing="48,000.00", reader_name="vlm_test")
    assert held_tok.status == Status.NEEDS_REVIEW
    assert "unparsed_number" in {f.code for f in held_tok.errors()}

    repaired = verify_external_extraction(bad_tok, opening="10,000.00", closing="48,000.00",
                                          reader_name="vlm_test", allow_recovery=True)
    assert repaired.status == Status.READY_AUTOFIXED and repaired.importable
    assert len(repaired.repairs) == 1 and repaired.repairs[0].after == "12000.00"

    # Non-confusable wrong digit ('18,000.00') must stay held even with recovery on
    bad_digit = [dict(good_rows[0]), {**good_rows[1], "debit": "18,000.00"}]
    held_digit = verify_external_extraction(bad_digit, opening="10,000.00", closing="48,000.00",
                                            reader_name="vlm_test", allow_recovery=True)
    assert held_digit.status == Status.NEEDS_REVIEW
    assert "balance_break" in {f.code for f in held_digit.errors()}


def test_ocr_gate_benchmark_zero_silent_errors():
    from bench.ocr_gate_eval import run_benchmark
    res = run_benchmark()
    assert res["total_runs"] == 144
    assert res["gated_silent_wrong"] == 0
    assert res["recovery_silent_wrong"] == 0
    assert res["ocr_confusable_repaired_and_right"] >= 20

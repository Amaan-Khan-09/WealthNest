"""Scan quality diagnostics and reader-agnostic verification gate for OCR / Vision-LLM readers.

Statement Guard deliberately returns UNSUPPORTED for image-only PDFs in the key-free core path so nothing
is guessed. When an external OCR or Vision-LLM reader is plugged in later (as proposed on Slide 9), this
module provides:
  1. ``diagnose_scan``: inspects text coverage, embedded image DPI, and rendered contrast / blank-page
     ink coverage (via PyMuPDF + NumPy) to reject low-res or blank/washed-out scans before OCR.
  2. ``verify_external_extraction``: normalizes any external reader's structured output into ``Statement``,
     optionally applies evidence-gated ``recover()`` for OCR-confusable tokens, and enforces ``validate()``
     so unconfirmed hallucinations are always held.
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import numpy as np

from .extract import UnsupportedPDF, open_pdf
from .models import Statement, Status, Txn
from .money import parse_amount, parse_date, repair_ocr_amount
from .recover import recover
from .validate import validate

MIN_OCR_DPI = 150.0
MIN_INK_RATIO = 0.0015
MIN_CONTRAST_STD = 6.0


@dataclass(frozen=True)
class ScanDiagnostics:
    pages: int
    total_words: int
    image_count: int
    min_dpi: float | None
    median_dpi: float | None
    contrast_std: float | None
    ink_ratio: float | None
    ocr_viable: bool
    recommendation: str


def diagnose_scan(src: bytes | str | Path, min_dpi: float = MIN_OCR_DPI) -> ScanDiagnostics:
    """Inspect text layer, embedded raster DPI, and rendered contrast/ink coverage."""
    try:
        doc = open_pdf(src)
    except UnsupportedPDF as e:
        return ScanDiagnostics(0, 0, 0, None, None, None, None, False, f"Unsupported PDF: {e}")
    except Exception as e:
        return ScanDiagnostics(0, 0, 0, None, None, None, None, False, f"Unreadable PDF ({type(e).__name__})")

    try:
        total_words = 0
        dpis: list[float] = []
        img_count = 0
        contrasts: list[float] = []
        inks: list[float] = []
        for page in doc:
            total_words += len(page.get_text("words"))
            for info in page.get_image_info(xrefs=False):
                img_count += 1
                w_px = info.get("width", 0) or 0
                h_px = info.get("height", 0) or 0
                bbox = info.get("bbox")
                if bbox and w_px > 0 and h_px > 0:
                    w_in = max(1e-3, (bbox[2] - bbox[0]) / 72.0)
                    h_in = max(1e-3, (bbox[3] - bbox[1]) / 72.0)
                    dpis.append(min(w_px / w_in, h_px / h_in))
            pix = page.get_pixmap(dpi=72, colorspace="gray", alpha=False)
            arr = np.frombuffer(pix.samples, dtype=np.uint8)
            if arr.size:
                contrasts.append(float(arr.std()))
                inks.append(float(np.mean(arr < 240)))

        lo = round(min(dpis), 1) if dpis else None
        med = round(statistics.median(dpis), 1) if dpis else None
        c_std = round(statistics.median(contrasts), 2) if contrasts else None
        ink = round(statistics.median(inks), 4) if inks else None

        if total_words >= 15:
            rec = "Text layer present; use deterministic Statement Guard pipeline."
            viable = False
        elif img_count == 0:
            rec = "No text layer and no raster images found; cannot read."
            viable = False
        elif c_std is not None and ink is not None and (c_std < MIN_CONTRAST_STD or ink < MIN_INK_RATIO):
            rec = f"Blank or washed-out scan (contrast std {c_std:.1f}, ink {ink:.4f}); ask user for e-statement PDF."
            viable = False
        elif lo is not None and lo < min_dpi:
            rec = f"Low-resolution scan ({lo:.0f} DPI < {min_dpi:.0f} DPI); ask user for e-statement PDF or >=200 DPI scan."
            viable = False
        else:
            rec = "Image-only scan with adequate DPI and contrast; eligible for gated OCR/VLM reader followed by validate()."
            viable = True
        return ScanDiagnostics(len(doc), total_words, img_count, lo, med, c_std, ink, viable, rec)
    finally:
        doc.close()


def _parse_ext_money(val: Any, field: str, notes: list[str]) -> Decimal | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("null", "none", "-", "n/a"):
        return None
    amt = parse_amount(s)
    if amt is None:
        notes.append(f"{field}: unparseable token '{s}'")
        return None
    if not amt.grouping_ok:
        notes.append(f"{field}: bad_grouping token '{s}'")
        return None
    return -amt.value if (amt.negative or amt.suffix == "Dr") else amt.value


def verify_external_extraction(
    rows: list[dict[str, Any]],
    *,
    opening: Any = None,
    closing: Any = None,
    period_start: date | str | None = None,
    period_end: date | str | None = None,
    declared_total_debits: Any = None,
    declared_total_credits: Any = None,
    reader_name: str = "external_ocr",
    source_name: str = "scan.pdf",
    page_count: int = 1,
    allow_recovery: bool = False,
) -> Statement:
    """Force any external OCR/VLM reader's rows through bounded recovery (optional) + deterministic validation."""
    op_notes: list[str] = []
    op = _parse_ext_money(opening, "opening", op_notes)
    cl = _parse_ext_money(closing, "closing", op_notes)
    dtd = _parse_ext_money(declared_total_debits, "declared_debits", op_notes)
    dtc = _parse_ext_money(declared_total_credits, "declared_credits", op_notes)

    p_start = parse_date(str(period_start)) if isinstance(period_start, str) else period_start
    p_end = parse_date(str(period_end)) if isinstance(period_end, str) else period_end

    txns: list[Txn] = []
    has_ocr_damage = False
    for idx, r in enumerate(rows):
        notes: list[str] = []
        raw_date = str(r.get("date", "") or "")
        dt = parse_date(raw_date) if raw_date else None
        deb = _parse_ext_money(r.get("debit"), "debit", notes)
        cred = _parse_ext_money(r.get("credit"), "credit", notes)
        bal = _parse_ext_money(r.get("balance"), "balance", notes)
        raw = {}
        for k in ("debit", "credit", "balance"):
            if r.get(k) not in (None, ""):
                raw[k] = str(r[k])
                if repair_ocr_amount(str(r[k])) is not None:
                    has_ocr_damage = True
        txns.append(Txn(
            idx=idx,
            page=int(r.get("page") or 1),
            date=dt,
            date_text=raw_date,
            description=str(r.get("description") or ""),
            debit=abs(deb) if deb is not None else None,
            credit=abs(cred) if cred is not None else None,
            balance=bal,
            raw=raw,
            notes=notes,
            source_text=json.dumps(r, ensure_ascii=False),
        ))

    layout_notes = [f"extracted by external reader '{reader_name}', verified by Statement Guard"]
    if has_ocr_damage:
        layout_notes.append("ocr_damaged external tokens detected")

    stmt = Statement(
        source_name=source_name,
        page_count=page_count,
        opening=op,
        closing=cl,
        declared_total_debits=dtd,
        declared_total_credits=dtc,
        period_start=p_start,
        period_end=p_end,
        txns=txns,
        status=Status.NEEDS_REVIEW,
        mode=f"gated:{reader_name}",
        layout_notes=layout_notes,
    )
    if allow_recovery:
        stmt = recover(stmt)
    return validate(stmt)

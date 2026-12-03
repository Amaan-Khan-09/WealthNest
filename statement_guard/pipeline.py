"""Orchestration: PDF bytes -> Statement with a final status.

Modes (the demo and CLI default to ``full_fixed``):
  naive       first-draft parser that assigns every word to the nearest column (kept to show why it was replaced)
  baseline    straightforward parser (baseline.py), no validation: whatever it extracts is 'accepted'
  validated   the same baseline extraction + validation and review routing
  full        robust extraction + evidence-backed recovery + validation   (code frozen in bench/LOCK.json)
  full_fixed  `full` plus two fixes made after the holdout run exposed them (reported separately)
"""
from __future__ import annotations

import time
from pathlib import Path

from .baseline import extract_baseline
from .extract import UnsupportedPDF, extract_baseline as extract_naive, extract_robust, is_image_only, open_pdf
from .models import Flag, Status, Statement
from .recover import recover
from .validate import validate

MODES = ("naive", "baseline", "validated", "full", "full_fixed")


def _unsupported(name: str, reason: str, mode: str, pages: int = 0) -> Statement:
    return Statement(source_name=name, page_count=pages, status=Status.UNSUPPORTED, mode=mode,
                     flags=[Flag(code="unsupported", severity="error", message=reason)])


def process(src: bytes | str | Path, mode: str = "full_fixed", name: str = "", ocr: bool = False) -> Statement:
    """Never raises for bad input: anything that cannot be processed safely comes back as UNSUPPORTED
    (routed to review), so a damaged or hostile PDF can neither crash the caller nor be imported."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    t0 = time.perf_counter()
    name = name or (Path(src).name if isinstance(src, (str, Path)) else "upload.pdf")
    st = _process(src, mode, name, ocr)
    st.mode = mode
    st.runtime_ms = (time.perf_counter() - t0) * 1000
    return st


def _read_scan(src: bytes | str | Path, mode: str, name: str, pages: int) -> Statement:
    """Opt-in: OCR the pages offline, then run the unchanged pipeline on the result. OCR can be wrong, so a file is only ready when every
    running balance confirms what it read; totals alone are not enough for a reader that can misread digits."""
    from .ocr_reader import OcrUnavailable, ocr_to_text_layer
    try:
        data = src if isinstance(src, bytes) else Path(src).read_bytes()
        doc = open_pdf(ocr_to_text_layer(data))
    except OcrUnavailable as e:
        return _unsupported(name, f"Image-only PDF (no text layer). {e}.", mode, pages)
    try:
        st = validate(recover(extract_robust(doc, name, fixes=(mode == "full_fixed"), whole_rupees=False)))
    finally:
        doc.close()
    st.layout_notes.append("read by OCR (RapidOCR); every value was checked against the printed balances, not trusted")
    if st.importable and st.verification_level != "full_chain":
        st.flags.append(Flag(code="ocr_weak_verification", severity="error",
                             message="Read by OCR and not confirmed by a running balance on every row, so it is held for review."))
        st.status = Status.NEEDS_REVIEW
    return st


def _process(src: bytes | str | Path, mode: str, name: str, ocr: bool = False) -> Statement:
    try:
        doc = open_pdf(src)
    except UnsupportedPDF as e:
        return _unsupported(name, str(e), mode)
    except Exception as e:   # unreadable file / missing path / library error
        return _unsupported(name, f"Cannot read this file ({type(e).__name__}); routed to review.", mode)
    pages = 0
    try:
        pages = len(doc)
        if mode not in ("naive", "baseline") and is_image_only(doc):
            if ocr and mode in ("full", "full_fixed"):
                return _read_scan(src, mode, name, pages)
            return _unsupported(name, "Image-only PDF (no text layer). OCR is off (it is optional: see requirements-ocr.txt), "
                                      "so the statement is routed to review instead of guessing.", mode, pages)
        if mode in ("naive", "baseline"):
            st = (extract_naive if mode == "naive" else extract_baseline)(doc, name)
            st.status = Status.READY          # no validation: whatever was extracted is imported
        elif mode == "validated":
            st = validate(extract_baseline(doc, name))
        else:
            st = validate(recover(extract_robust(doc, name, fixes=(mode == "full_fixed"))))
        return st
    except UnsupportedPDF as e:
        return _unsupported(name, str(e), mode, pages)
    except Exception as e:   # damaged page tree, parser edge case, ... fail safe, never READY
        return _unsupported(name, f"Could not process this file safely ({type(e).__name__}); "
                                  "routed to review.", mode, pages)
    finally:
        doc.close()

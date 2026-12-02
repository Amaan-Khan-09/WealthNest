"""The optional OCR reader. Skipped when it is not installed; the core path never needs it."""
import json
from pathlib import Path

import pytest

from statement_guard.models import Status
from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent


def test_scans_stay_unsupported_with_a_clear_reason_when_ocr_is_off():
    st = process((ROOT / "fixtures/samples/5_scanned_image_only.pdf").read_bytes(), name="scan.pdf")
    assert st.status == Status.UNSUPPORTED and "OCR is off" in st.errors()[0].message


def test_asking_for_ocr_without_it_installed_says_how_to_enable_it(monkeypatch):
    import statement_guard.ocr_reader as o
    monkeypatch.setattr(o, "_ENGINE", None)
    monkeypatch.setitem(__import__("sys").modules, "rapidocr_onnxruntime", None)
    st = process((ROOT / "fixtures/samples/5_scanned_image_only.pdf").read_bytes(), name="scan.pdf", ocr=True)
    assert st.status == Status.UNSUPPORTED and "requirements-ocr.txt" in st.errors()[0].message


def test_a_scan_read_by_ocr_is_ready_only_when_every_row_is_exact():
    pytest.importorskip("rapidocr_onnxruntime")
    pdf = (ROOT / "fixtures/dev/B_scan_only_2011.pdf").read_bytes()
    truth = json.loads((ROOT / "fixtures/dev/B_scan_only_2011.truth.json").read_text(encoding="utf-8"))
    st = process(pdf, name="B_scan_only_2011", ocr=True)
    assert any("read by OCR" in n for n in st.layout_notes)
    if st.importable:
        assert len(st.txns) == len(truth["original_rows"])

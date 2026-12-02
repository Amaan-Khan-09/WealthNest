"""Optional reader for image-only statements: OCR the pages offline, then let the normal pipeline read the result.

RapidOCR (ONNX models, no network, no key) finds text boxes. Each word is written back, at the position OCR found it, as invisible text on a copy of the
page, so the unchanged extractor, checks and review card handle it exactly like a file that had a text layer. OCR is a reader that can be wrong; the
checks decide whether its output may be imported.

Not installed by default: `pip install -r requirements-ocr.txt`. Without it, scans stay UNSUPPORTED.
"""
from __future__ import annotations

import io

import pymupdf

RENDER_DPI = 200
MAX_PAGES = 12


class OcrUnavailable(Exception):
    pass


_ENGINE = None


def _engine():
    global _ENGINE
    if _ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as e:
            raise OcrUnavailable("OCR is not installed (pip install -r requirements-ocr.txt)") from e
        _ENGINE = RapidOCR()
    return _ENGINE


def available() -> bool:
    try:
        _engine()
        return True
    except OcrUnavailable:
        return False


def _words(box: list[list[float]], text: str, scale: float) -> list[tuple[float, float, float, float, str]]:
    """Split one OCR box into words; the box width is shared out in proportion to the characters."""
    xs = [p[0] for p in box]
    ys = [p[1] for p in box]
    x0, x1, y0, y1 = min(xs) / scale, max(xs) / scale, min(ys) / scale, max(ys) / scale
    parts = text.split()
    if not parts:
        return []
    total = sum(len(p) for p in parts) + (len(parts) - 1)
    unit = (x1 - x0) / max(total, 1)
    out, cursor = [], 0
    for p in parts:
        out.append((x0 + cursor * unit, y0, x0 + (cursor + len(p)) * unit, y1, p))
        cursor += len(p) + 1
    return out


def ocr_to_text_layer(pdf: bytes, max_pages: int = MAX_PAGES) -> bytes:
    """Return a copy of the PDF with an invisible OCR text layer on every page."""
    import numpy as np

    engine = _engine()
    src = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        if len(src) > max_pages:
            raise OcrUnavailable(f"more than {max_pages} pages")
        scale = RENDER_DPI / 72.0
        for page in src:
            pix = page.get_pixmap(dpi=RENDER_DPI, colorspace=pymupdf.csRGB, alpha=False)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            result, _ = engine(img)
            for box, text, _score in result or []:
                for x0, y0, x1, y1, word in _words(box, text, scale):
                    width = max(x1 - x0, 1.0)
                    natural = pymupdf.get_text_length(word, fontname="helv", fontsize=1)
                    size = max(2.0, min(width / max(natural, 1e-6), (y1 - y0) * 1.6))
                    page.insert_text((x0, y1 - (y1 - y0) * 0.2), word, fontname="helv", fontsize=size, render_mode=3)
        return src.tobytes()
    finally:
        src.close()

"""Scanned statements through the optional OCR reader, on files generated after the code was frozen. Plan: challenge/OCR_SPEC.md.

    python -m bench.ocr_eval --set dev        # the 3 development scans (informed the design)
    python -m bench.ocr_eval --set reserved   # 48 new files: 24 as drawn + 24 degraded (needs requirements-ocr.txt)

Needs `pip install -r requirements-ocr.txt`. About 30 to 100 s per file on one laptop CPU.
"""
from __future__ import annotations

import argparse
import io
import json
import time
from collections import Counter
from pathlib import Path

import pymupdf
from PIL import Image, ImageFilter

from statement_guard.models import Status
from statement_guard.ocr_reader import available
from statement_guard.pipeline import process

from .generator import LAYOUTS, make_fixture
from .metrics import score_doc

ROOT = Path(__file__).resolve().parent.parent


def degrade(pdf: bytes, dpi: int = 80, blur: float = 0.9, angle: float = 0.8) -> bytes:
    """What a phone scan does to a page: lower resolution, a little blur, a slight tilt. Deterministic."""
    src = pymupdf.open(stream=pdf, filetype="pdf")
    out = pymupdf.open()
    for page in src:
        pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L").filter(ImageFilter.GaussianBlur(blur))
        img = img.rotate(angle, resample=Image.BILINEAR, fillcolor=255)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=70)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, stream=buf.getvalue())
    return out.tobytes()


def reserved() -> list[tuple[str, bytes, dict]]:
    items = []
    for i, lay in enumerate(sorted(LAYOUTS)):
        for k in range(3):
            fx = make_fixture(lay, 980000 + 10 * i + k, "scan_only")
            items.append((f"{fx.name}__drawn", fx.pdf, fx.truth))
            items.append((f"{fx.name}__degraded", degrade(fx.pdf), fx.truth))
    return items


def development() -> list[tuple[str, bytes, dict]]:
    out = []
    for name in ("B_scan_only_2011", "C_scan_only_3008", "D_scan_only_4005"):
        p = ROOT / "fixtures" / "dev" / f"{name}.pdf"
        out.append((name, p.read_bytes(), json.loads(p.with_suffix(".truth.json").read_text(encoding="utf-8"))))
    return out


def exact(truth: dict, st) -> bool:
    rows = truth["original_rows"]
    from decimal import Decimal as D
    return len(st.txns) == len(rows) and all(
        t.date and t.date.isoformat() == r["date"] and t.debit == (D(r["debit"]) if r["debit"] else None)
        and t.credit == (D(r["credit"]) if r["credit"] else None) for t, r in zip(st.txns, rows))


def run(items) -> dict:
    cases = []
    for name, pdf, truth in items:
        t0 = time.time()
        st = process(pdf, mode="full_fixed", name=name, ocr=True)
        sc = score_doc(truth, st)
        ok = exact(truth, st)
        outcome = ("ready_exact" if ok else "ready_WRONG") if st.importable else "held"
        cases.append({"name": name, "variant": "degraded" if name.endswith("degraded") else "drawn", "layout": truth["layout"],
                      "status": st.status.value, "outcome": outcome, "reading_exact": ok, "rows": f"{len(st.txns)}/{len(truth['original_rows'])}",
                      "flags": sorted({f.code for f in st.errors()}), "seconds": round(time.time() - t0, 1)})
    summary = {}
    for v in ("drawn", "degraded"):
        cs = [c for c in cases if c["variant"] == v]
        if not cs:
            continue
        summary[v] = {"files": len(cs), "reading_exact": sum(c["reading_exact"] for c in cs),
                      "outcomes": dict(Counter(c["outcome"] for c in cs)),
                      "not_exact_and_held": sum((not c["reading_exact"]) and c["outcome"] == "held" for c in cs),
                      "not_exact_total": sum(not c["reading_exact"] for c in cs)}
    return {"summary": summary, "cases": cases}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "reserved"], default="reserved")
    a = ap.parse_args()
    if not available():
        raise SystemExit("OCR is not installed: pip install -r requirements-ocr.txt")
    res = run(development() if a.set == "dev" else reserved())
    (ROOT / "results" / f"ocr_eval_{a.set}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res["summary"], indent=1))
    for c in res["cases"]:
        print(f"{c['name']:34s} {c['status']:16s} {c['outcome']:12s} rows {c['rows']:>7s} exact={c['reading_exact']} {c['flags']} {c['seconds']}s")


if __name__ == "__main__":
    main()

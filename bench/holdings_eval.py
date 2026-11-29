"""Seeded multi-layout CAS & Demat holdings benchmark (30 synthetic PDFs).

    python -m bench.holdings_eval

Measures unchecked extraction vs guarded invariant validation across:
  * Layouts: C1 (single-line CAS), C2 (multi-line wrapped CAS), D1 (demat equity/ETF)
  * Categories: clean, valuation_mismatch, unit_rollforward_break, dropped_scheme, duplicate_folio, scan_only
"""
from __future__ import annotations

import io
import json
import random
from decimal import Decimal
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from statement_guard.holdings import process_holdings

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "results" / "holdings_eval.json"
OUT_MD = ROOT / "results" / "holdings_eval.md"

AMCS = ["HDFC Mutual Fund", "PPFAS Mutual Fund", "ICICI Pru Mutual Fund"]
ISINS_MF = ["INF179K01VQ8", "INF879O01027", "INF109K01Z48", "INF204K01XI3", "INF769K01101"]
ISINS_EQ = ["INE002A01018", "INE040A01034", "INE467B01029", "INE009A01021", "INE062A01020"]


def _render_lines_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica", 9)
    y = 800
    for ln in lines:
        c.drawString(36, y, ln)
        y -= 15
        if y < 60:
            c.showPage()
            c.setFont("Helvetica", 9)
            y = 800
    c.save()
    return buf.getvalue()


def _render_scan_pdf(lines: list[str]) -> bytes:
    img = Image.new("RGB", (800, 1100), color=(255, 255, 255))
    ibuf = io.BytesIO()
    img.save(ibuf, format="PNG")
    ibuf.seek(0)
    pbuf = io.BytesIO()
    c = canvas.Canvas(pbuf, pagesize=A4)
    c.drawImage(ImageReader(ibuf), 0, 0, width=A4[0], height=A4[1])
    c.save()
    return pbuf.getvalue()


def make_holdings_case(layout: str, category: str, seed: int) -> tuple[bytes, dict]:
    rng = random.Random(seed)
    n_rows = rng.randint(3, 5)
    rows = []
    for i in range(n_rows):
        amc = AMCS[i % len(AMCS)]
        folio = f"{rng.randint(100000, 999999)}/{rng.randint(10, 99)}"
        isin = (ISINS_EQ if layout == "D1" else ISINS_MF)[i % 5]
        op = Decimal(str(rng.randint(50, 300))) + Decimal("0.000")
        inf = Decimal(str(rng.randint(10, 60))) + Decimal("0.000")
        out = Decimal(str(rng.randint(0, 15))) + Decimal("0.000")
        cu = (op + inf - out) if layout != "D1" else Decimal(str(rng.randint(10, 250))) + Decimal("0.000")
        nav = (Decimal(rng.randint(2500, 45000)) / Decimal("100")).quantize(Decimal("0.0001"))
        mv = (cu * nav).quantize(Decimal("0.01"))
        rows.append({"amc": amc, "folio": folio, "isin": isin, "scheme": f"Synthetic Scheme {i+1}",
                     "op": op, "inf": inf, "out": out, "cu": cu, "nav": nav, "mv": mv})

    total_true = sum((r["mv"] for r in rows), Decimal("0"))
    amc_totals: dict[str, Decimal] = {}
    for r in rows:
        amc_totals[r["amc"]] = amc_totals.get(r["amc"], Decimal("0")) + r["mv"]

    # Inject target defect
    is_problem = category != "clean"
    printed_rows = [dict(r) for r in rows]
    printed_total = total_true
    if category == "valuation_mismatch":
        printed_rows[0]["mv"] = (printed_rows[0]["mv"] + Decimal("1500.00")).quantize(Decimal("0.01"))
        printed_total = sum((r["mv"] for r in printed_rows), Decimal("0"))
        amc_totals[printed_rows[0]["amc"]] += Decimal("1500.00")
    elif category == "unit_rollforward_break":
        if layout == "D1":
            printed_rows[0]["cu"] = printed_rows[0]["cu"] + Decimal("5.000")
        else:
            printed_rows[0]["inf"] = Decimal("0.000")
    elif category == "dropped_scheme":
        printed_rows = printed_rows[:-1]
    elif category == "duplicate_folio":
        printed_rows.append(dict(printed_rows[0]))
        printed_total = sum((r["mv"] for r in printed_rows), Decimal("0"))

    lines = [f"Consolidated Holdings Statement (Synthetic {layout} - {category})"]
    if layout == "C1":
        for amc in sorted({r["amc"] for r in printed_rows}):
            lines.append(f"AMC: {amc}")
            for r in [x for x in printed_rows if x["amc"] == amc]:
                lines.append(
                    f"{r['folio']} {r['isin']} {r['scheme']} "
                    f"{r['op']} {r['inf']} {r['out']} {r['cu']} {r['nav']} {r['mv']:,.2f}"
                )
            lines.append(f"AMC Total: {amc_totals[amc]:,.2f}")
    elif layout == "C2":
        for r in printed_rows:
            lines.append(f"Folio No: {r['folio']}")
            lines.append(f"{r['isin']} {r['scheme']}")
            lines.append(
                f"Opening Units: {r['op']} Inflows: {r['inf']} Outflows: {r['out']} "
                f"Closing Units: {r['cu']} NAV: {r['nav']} Valuation: INR {r['mv']:,.2f}"
            )
    else:  # D1 Demat
        for r in printed_rows:
            lines.append(f"{r['isin']} {r['scheme']} {r['cu']} {r['nav']} {r['mv']:,.2f}")

    lines.append(f"Total Portfolio Value: INR {printed_total:,.2f}")
    pdf = _render_scan_pdf(lines) if category == "scan_only" else _render_lines_pdf(lines)
    truth = {"layout": layout, "category": category, "is_problem": is_problem,
             "n_rows": len(rows), "total": str(total_true)}
    return pdf, truth


def run_benchmark() -> dict:
    cases = []
    layouts = ("C1", "C2", "D1")
    categories = ("clean", "valuation_mismatch", "unit_rollforward_break", "dropped_scheme", "duplicate_folio", "scan_only")
    seed = 5000
    for lay in layouts:
        for cat in categories:
            for rep in range(2 if cat == "clean" else 1):
                seed += 1
                pdf, truth = make_holdings_case(lay, cat, seed)
                unchecked = process_holdings(pdf, name=f"{lay}_{cat}_{rep}.pdf", check=False)
                guarded = process_holdings(pdf, name=f"{lay}_{cat}_{rep}.pdf", check=True)
                cases.append({
                    "name": f"{lay}_{cat}_{rep}",
                    "layout": lay,
                    "category": cat,
                    "is_problem": truth["is_problem"],
                    "unchecked_importable": unchecked.importable,
                    "guarded_importable": guarded.importable,
                    "guarded_status": guarded.status.value,
                    "guarded_codes": [f.code for f in guarded.errors()],
                    "rows_extracted": len(guarded.holdings),
                })
    # Add 9 more clean cases across layouts to make 30 total
    for lay in layouts:
        for rep in range(3):
            seed += 1
            pdf, truth = make_holdings_case(lay, "clean", seed)
            unchecked = process_holdings(pdf, name=f"{lay}_extra_clean_{rep}.pdf", check=False)
            guarded = process_holdings(pdf, name=f"{lay}_extra_clean_{rep}.pdf", check=True)
            cases.append({
                "name": f"{lay}_extra_clean_{rep}",
                "layout": lay,
                "category": "clean",
                "is_problem": False,
                "unchecked_importable": unchecked.importable,
                "guarded_importable": guarded.importable,
                "guarded_status": guarded.status.value,
                "guarded_codes": [f.code for f in guarded.errors()],
                "rows_extracted": len(guarded.holdings),
            })

    probs = [c for c in cases if c["is_problem"]]
    clean = [c for c in cases if not c["is_problem"]]
    res = {
        "total_docs": len(cases),
        "clean_docs": len(clean),
        "problem_docs": len(probs),
        "unchecked_false_acceptance": sum(c["unchecked_importable"] for c in probs),
        "guarded_recall": sum(not c["guarded_importable"] for c in probs),
        "guarded_false_acceptance": sum(c["guarded_importable"] for c in probs),
        "guarded_false_alarms": sum(not c["guarded_importable"] for c in clean),
        "clean_straight_through": sum(c["guarded_importable"] for c in clean),
        "cases": cases,
    }
    OUT_JSON.write_text(json.dumps(res, indent=1), encoding="utf-8")
    md = [
        f"# Synthetic CAS & Demat Holdings Benchmark ({res['total_docs']} PDFs across C1, C2, D1)",
        "",
        "| Metric | Unchecked extractor | Guarded holdings validator |",
        "|---|---|---|",
        f"| Problem docs silently imported | {res['unchecked_false_acceptance']}/{res['problem_docs']} | **{res['guarded_false_acceptance']}/{res['problem_docs']}** |",
        f"| Problem docs caught / held | 0/{res['problem_docs']} | **{res['guarded_recall']}/{res['problem_docs']}** |",
        f"| Clean docs straight-through ready | {len(clean)}/{len(clean)} | **{res['clean_straight_through']}/{len(clean)}** |",
        f"| Clean docs false-alarm held | 0/{len(clean)} | **{res['guarded_false_alarms']}/{len(clean)}** |",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    r = run_benchmark()
    print(OUT_MD.read_text(encoding="utf-8"))

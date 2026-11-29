"""Real-world Indian bank format stress suite (100% synthetic data).

    python -m bench.real_format_stress

Tests edge cases absent from the locked synthetic layouts A-H:
  * M1: two-line wrapped headers ('Txn\\nDate', 'Withdrawal\\n(INR)', 'Deposit\\n(INR)', 'Closing\\nBalance')
  * M2: single Amount column with trailing-minus debits ('5,000.00-') and overdrawn balances
  * M3: long 3-line UPI/NEFT narrations + mixed DD-MMM-YYYY dates
  * M4: ultra-short 2-row statements with only 1 debit and 1 credit
"""
from __future__ import annotations

import io
import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "results" / "real_format_stress.json"
OUT_MD = ROOT / "results" / "real_format_stress.md"


def _fmt(v: Decimal) -> str:
    return f"{v:,.2f}"


def _build_rows(seed: int, n: int, tamper: bool = False) -> tuple[Decimal, list[dict], Decimal]:
    rng = random.Random(seed)
    bal = Decimal("45000.00")
    opening = bal
    d0 = date(2025, 8, 1)
    rows = []
    for i in range(n):
        dt = d0 + timedelta(days=i * 2)
        amt = Decimal(f"{rng.randint(250, 18000)}.{rng.randint(0, 99):02d}")
        is_credit = (i % 3 == 0)
        if is_credit:
            bal += amt
            rows.append({"date": dt, "desc": f"NEFT/CR/SAL-{1000+i}", "debit": None, "credit": amt, "bal": bal})
        else:
            bal -= amt
            rows.append({"date": dt, "desc": f"UPI/P2M/MERCHANT-{200+i}/PAYTM", "debit": amt, "credit": None, "bal": bal})
    closing = bal
    if tamper and rows:
        idx = min(1, len(rows) - 1)
        if rows[idx]["debit"] is not None:
            rows[idx]["debit"] += Decimal("500.00")
        elif rows[idx]["credit"] is not None:
            rows[idx]["credit"] += Decimal("500.00")
    return opening, rows, closing


def _render_stress_pdf(variant: str, seed: int, tamper: bool = False) -> tuple[bytes, dict]:
    n = 2 if variant == "M4" else 12
    opening, rows, closing = _build_rows(seed, n, tamper=tamper)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, 805, f"Synthetic Stress Bank ({variant})")
    c.setFont("Helvetica", 9)
    c.drawString(40, 788, f"Opening Balance: INR {_fmt(opening)}")
    c.drawString(260, 788, f"Closing Balance: INR {_fmt(closing)}")

    y = 755
    if variant == "M1":
        # Two-line wrapped header
        for x, top, bot in [(40, "Txn", "Date"), (115, "Particulars", ""), (310, "Withdrawal", "(INR)"),
                            (400, "Deposit", "(INR)"), (495, "Closing", "Balance")]:
            c.drawString(x, y, top)
            if bot:
                c.drawString(x, y - 11, bot)
        y -= 28
        for r in rows:
            c.drawString(40, y, r["date"].strftime("%d/%m/%Y"))
            c.drawString(115, y, r["desc"])
            if r["debit"] is not None:
                c.drawRightString(365, y, _fmt(r["debit"]))
            if r["credit"] is not None:
                c.drawRightString(455, y, _fmt(r["credit"]))
            c.drawRightString(555, y, _fmt(r["bal"]))
            y -= 16
    elif variant == "M2":
        # Trailing-minus single amount column
        c.drawString(40, y, "Date")
        c.drawString(120, y, "Description")
        c.drawRightString(440, y, "Amount")
        c.drawRightString(555, y, "Balance")
        y -= 18
        for r in rows:
            c.drawString(40, y, r["date"].strftime("%d/%m/%Y"))
            c.drawString(120, y, r["desc"])
            amt_txt = f"{_fmt(r['debit'])}-" if r["debit"] is not None else _fmt(r["credit"])
            c.drawRightString(440, y, amt_txt)
            bal_txt = f"{_fmt(abs(r['bal']))}-" if r["bal"] < 0 else _fmt(r["bal"])
            c.drawRightString(555, y, bal_txt)
            y -= 16
    elif variant == "M3":
        # Mixed DD-MMM-YYYY dates + multi-line wrapped UPI narrations
        c.drawString(40, y, "Date")
        c.drawString(120, y, "Narration")
        c.drawRightString(365, y, "Debit")
        c.drawRightString(455, y, "Credit")
        c.drawRightString(555, y, "Balance")
        y -= 18
        for r in rows:
            c.drawString(40, y, r["date"].strftime("%d-%b-%Y"))
            c.drawString(120, y, r["desc"])
            if r["debit"] is not None:
                c.drawRightString(365, y, _fmt(r["debit"]))
            if r["credit"] is not None:
                c.drawRightString(455, y, _fmt(r["credit"]))
            c.drawRightString(555, y, _fmt(r["bal"]))
            c.drawString(120, y - 10, "REF/UPI/987654321098/OKAXIS")
            y -= 24
    else:  # M4: ultra-short 2-row statement
        c.drawString(40, y, "Date")
        c.drawString(120, y, "Narration")
        c.drawRightString(365, y, "Debit")
        c.drawRightString(455, y, "Credit")
        c.drawRightString(555, y, "Balance")
        y -= 18
        for r in rows:
            c.drawString(40, y, r["date"].strftime("%d/%m/%Y"))
            c.drawString(120, y, r["desc"])
            if r["debit"] is not None:
                c.drawRightString(365, y, _fmt(r["debit"]))
            if r["credit"] is not None:
                c.drawRightString(455, y, _fmt(r["credit"]))
            c.drawRightString(555, y, _fmt(r["bal"]))
            y -= 16

    c.save()
    return buf.getvalue(), {"variant": variant, "tampered": tamper, "n_rows": n, "closing": str(closing)}


def run_stress() -> dict:
    cases = []
    seed = 9000
    for variant in ("M1", "M2", "M3", "M4"):
        for tamper in (False, False, False, False, True, True):
            seed += 1
            pdf, meta = _render_stress_pdf(variant, seed, tamper=tamper)
            base = process(pdf, mode="baseline", name=f"{variant}_{seed}.pdf")
            fixed = process(pdf, mode="full_fixed", name=f"{variant}_{seed}.pdf")
            cases.append({
                "variant": variant,
                "tampered": tamper,
                "baseline_importable": base.importable,
                "fixed_status": fixed.status.value,
                "fixed_importable": fixed.importable,
                "fixed_rows": len(fixed.txns),
                "expected_rows": meta["n_rows"],
            })

    clean = [c for c in cases if not c["tampered"]]
    bad = [c for c in cases if c["tampered"]]
    res = {
        "total": len(cases),
        "clean_ready": sum(c["fixed_importable"] and c["fixed_rows"] == c["expected_rows"] for c in clean),
        "clean_total": len(clean),
        "tampered_caught": sum(not c["fixed_importable"] for c in bad),
        "tampered_silent_wrong": sum(c["fixed_importable"] for c in bad),
        "tampered_total": len(bad),
        "baseline_tampered_silent_wrong": sum(c["baseline_importable"] for c in bad),
    }
    OUT_JSON.write_text(json.dumps(res, indent=1), encoding="utf-8")
    md = [
        f"# Real-World Format Stress Suite ({res['total']} synthetic PDFs across M1-M4)",
        "",
        "| Metric | Baseline (no checks) | `full_fixed` |",
        "|---|---|---|",
        f"| Clean edge-case docs ready & exact rows | — | **{res['clean_ready']}/{res['clean_total']}** |",
        f"| Tampered docs silently imported | {res['baseline_tampered_silent_wrong']}/{res['tampered_total']} | **{res['tampered_silent_wrong']}/{res['tampered_total']}** |",
        f"| Tampered docs caught / held | 0/{res['tampered_total']} | **{res['tampered_caught']}/{res['tampered_total']}** |",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    run_stress()
    print(OUT_MD.read_text(encoding="utf-8"))

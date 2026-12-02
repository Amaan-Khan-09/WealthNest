"""Independent-format evaluation set (10 bank-like PDFs rendered via PyMuPDF Story HTML/CSS).

    python -m bench.independent_eval

Why this exists:
  The locked 100-doc benchmark uses ReportLab templates authored in bench/generator.py.
  This set uses a completely different PDF renderer (HTML/CSS -> PyMuPDF Story) and 10 distinct
  Indian bank-like table structures with explicitly prepared ground-truth ledgers.

Protocol:
  statement_guard/extract.py was not changed after this set was created (its last change, commit 422d838, is earlier).
  Report all passes and failures in results/independent_eval.md.
  Caveats: we wrote the set after the parser, and ind_10 targets two features (two-line headers, trailing minus) added the day
  before. It tests a different renderer, not an unseen author, so it is not a blind test.
"""
from __future__ import annotations

import html
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pymupdf

from bench.metrics import score_doc, summarize
from statement_guard.money import fmt_indian
from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "fixtures" / "independent"
OUT_JSON = ROOT / "results" / "independent_eval.json"
OUT_MD = ROOT / "results" / "independent_eval.md"


def _render_html_pdf(html_src: str) -> bytes:
    story = pymupdf.Story(html=html_src)
    buf = pymupdf.DocumentWriter(bio := pymupdf.io.BytesIO() if hasattr(pymupdf, "io") else __import__("io").BytesIO())
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)
    more = True
    while more:
        dev = buf.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, pymupdf.Identity)
        buf.end_page()
    buf.close()
    return bio.getvalue()


def _ledger(n: int, start_bal: Decimal, start_date: date, overdraft: bool = False,
            defect: str | None = None) -> tuple[Decimal, list[dict], list[dict], Decimal]:
    """Return (opening, original_rows, printed_rows, closing)."""
    bal = start_bal
    orig: list[dict] = []
    specs = [
        ("NEFT/CR/ACME PAYROLL", None, Decimal("48500.00")),
        ("UPI/DR/BIGBASKET/OKAXIS", Decimal("1845.50"), None),
        ("ACH/DR/HDFC HOME LOAN EMI", Decimal("22400.00"), None),
        ("IMPS/CR/FREELANCE CONSULT", None, Decimal("18500.00")),
        ("POS/DR/APOLLO PHARMACY", Decimal("742.25"), None),
        ("UPI/DR/AIRTEL POSTPAID", Decimal("999.00"), None),
        ("NEFT/CR/DIVIDEND PAYOUT", None, Decimal("3250.00")),
        ("ATM/WDL/MG ROAD BRANCH", Decimal("5000.00"), None),
        ("UPI/DR/SWIGGY INSTAMART", Decimal("615.80"), None),
        ("RTGS/CR/VENDOR SETTLEMENT", None, Decimal("64000.00")),
        ("ECS/DR/MUTUAL FUND SIP", Decimal("15000.00"), None),
        ("UPI/DR/BESCOM ELECTRICITY", Decimal("2180.40"), None),
    ]
    for i in range(n):
        desc, deb, cred = specs[i % len(specs)]
        if overdraft and i == 1:
            deb, cred = start_bal + Decimal("18500.00"), None
        dt = start_date + timedelta(days=i * 2)
        bal = bal + (cred or Decimal("0")) - (deb or Decimal("0"))
        orig.append({
            "date": dt.isoformat(),
            "description": f"{desc} #{i+1}",
            "ref": f"REF{900100 + i}",
            "debit": f"{deb:.2f}" if deb is not None else None,
            "credit": f"{cred:.2f}" if cred is not None else None,
            "balance": f"{bal:.2f}",
        })
    closing = bal
    printed = [dict(r) for r in orig]
    if defect == "src_amount_tamper":
        idx = 2
        if printed[idx]["debit"] is not None:
            printed[idx]["debit"] = f"{Decimal(printed[idx]['debit']) + Decimal('2000.00'):.2f}"
        else:
            printed[idx]["credit"] = f"{Decimal(printed[idx]['credit']) + Decimal('2000.00'):.2f}"
    elif defect == "src_missing_row":
        del printed[3]
    return start_bal, orig, printed, closing


BASE_CSS = """
<style>
  body { font-family: Helvetica, Arial, sans-serif; font-size: 9pt; color: #111; }
  h2 { margin: 0 0 4pt; font-size: 13pt; }
  .sub { font-size: 8.5pt; color: #444; margin-bottom: 10pt; }
  .box { border: 1px solid #bbb; padding: 6pt 8pt; margin-bottom: 10pt; background: #f8f9fa; }
  table { width: 100%; border-collapse: collapse; margin-top: 6pt; }
  th { background: #e9ecef; border-bottom: 1.5px solid #333; padding: 4pt 5pt; text-align: left; font-size: 8pt; }
  td { border-bottom: 0.5px solid #ddd; padding: 3.5pt 5pt; vertical-align: top; font-size: 8.2pt; }
  .r { text-align: right; }
  .c { text-align: center; }
</style>
"""


def _fmt_date(iso: str, fmt: str) -> str:
    d = date.fromisoformat(iso)
    if fmt == "dmy_mon":
        return d.strftime("%d %b %Y")
    if fmt == "dmy_dash":
        return d.strftime("%d-%m-%Y")
    return d.strftime("%d/%m/%Y")


def _build_cases() -> list[tuple[str, bytes, dict]]:
    specs = [
        ("ind_01_sbi_classic", "clean", True, "dmy_mon", 8, Decimal("85420.50"), False, None),
        ("ind_02_hdfc_box", "clean", True, "dmy_slash", 8, Decimal("142300.00"), False, None),
        ("ind_03_icici_drcr", "clean", True, "dmy_dash", 8, Decimal("61250.75"), False, None),
        ("ind_04_axis_multipage", "clean", True, "dmy_slash", 28, Decimal("1245678.90"), False, None),
        ("ind_05_kotak_suffix", "clean", True, "dmy_mon", 7, Decimal("54000.00"), False, None),
        ("ind_06_psu_no_hdr_nobal", "clean", False, "dmy_slash", 7, Decimal("32500.00"), False, None),
        ("ind_07_corporate_od", "overdraft", True, "dmy_dash", 7, Decimal("20000.00"), True, None),
        ("ind_08_defective_tamper", "src_amount_tamper", True, "dmy_mon", 8, Decimal("95000.00"), False, "src_amount_tamper"),
        ("ind_09_defective_missing", "src_missing_row", True, "dmy_slash", 8, Decimal("110000.00"), False, "src_missing_row"),
        ("ind_10_two_line_hdr_minus", "clean", True, "dmy_slash", 7, Decimal("76500.00"), False, None),
    ]

    cases = []
    for name, cat, has_bal, dfmt, n, op, od, defect in specs:
        opening, orig, printed, closing = _ledger(n, op, date(2025, 4, 2), overdraft=od, defect=defect)
        p_start, p_end = date(2025, 4, 1), date(2025, 5, 31)
        tot_deb = sum((Decimal(r["debit"]) for r in orig if r["debit"]), Decimal("0"))
        tot_cred = sum((Decimal(r["credit"]) for r in orig if r["credit"]), Decimal("0"))

        rows_html = []
        for r in printed:
            dt_s = _fmt_date(r["date"], dfmt)
            desc = html.escape(r["description"])
            deb = fmt_indian(Decimal(r["debit"])) if r["debit"] else ""
            cred = fmt_indian(Decimal(r["credit"])) if r["credit"] else ""
            b_val = Decimal(r["balance"])
            bal_s = (f"{fmt_indian(abs(b_val))} Dr" if (b_val < 0 and name == "ind_05_kotak_suffix")
                     else (f"-{fmt_indian(abs(b_val))}" if b_val < 0 else fmt_indian(b_val)))

            if name in ("ind_01_sbi_classic", "ind_04_axis_multipage", "ind_08_defective_tamper"):
                rows_html.append(f"<tr><td>{dt_s}</td><td>{dt_s}</td><td>{desc}</td><td>{r['ref']}</td>"
                                 f"<td class='r'>{deb}</td><td class='r'>{cred}</td><td class='r'>{bal_s}</td></tr>")
            elif name in ("ind_02_hdfc_box", "ind_09_defective_missing"):
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}<br><span style='color:#666'>{r['ref']}</span></td>"
                                 f"<td class='r'>{deb}</td><td class='r'>{cred}</td><td class='r'>{bal_s}</td></tr>")
            elif name == "ind_03_icici_drcr":
                typ = "DR" if deb else "CR"
                amt = deb or cred
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}</td><td>{r['ref']}</td><td class='c'>{typ}</td>"
                                 f"<td class='r'>{amt}</td><td class='r'>{bal_s}</td></tr>")
            elif name == "ind_05_kotak_suffix":
                amt = f"{deb} Dr" if deb else f"{cred} Cr"
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}</td><td class='r'>{amt}</td><td class='r'>{bal_s}</td></tr>")
            elif name == "ind_06_psu_no_hdr_nobal":
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}</td><td class='r'>{deb}</td><td class='r'>{cred}</td></tr>")
            elif name == "ind_07_corporate_od":
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}</td><td class='r'>{deb}</td><td class='r'>{cred}</td>"
                                 f"<td class='r'>{bal_s}</td></tr>")
            elif name == "ind_10_two_line_hdr_minus":
                amt = f"{deb}-" if deb else cred
                rows_html.append(f"<tr><td>{dt_s}</td><td>{desc}</td><td class='r'>{amt}</td><td class='r'>{bal_s}</td></tr>")

        if name in ("ind_01_sbi_classic", "ind_04_axis_multipage", "ind_08_defective_tamper"):
            hdr = "<tr><th>Txn Date</th><th>Value Date</th><th>Description</th><th>Ref No</th><th class='r'>Debit</th><th class='r'>Credit</th><th class='r'>Balance</th></tr>"
        elif name in ("ind_02_hdfc_box", "ind_09_defective_missing"):
            hdr = "<tr><th>Date</th><th>Narration</th><th class='r'>Withdrawal</th><th class='r'>Deposit</th><th class='r'>Closing Balance</th></tr>"
        elif name == "ind_03_icici_drcr":
            hdr = "<tr><th>Date</th><th>Particulars</th><th>Ref</th><th class='c'>Type</th><th class='r'>Amount</th><th class='r'>Balance</th></tr>"
        elif name == "ind_05_kotak_suffix":
            hdr = "<tr><th>Date</th><th>Particulars</th><th class='r'>Amount</th><th class='r'>Balance</th></tr>"
        elif name == "ind_06_psu_no_hdr_nobal":
            hdr = ""
        elif name == "ind_07_corporate_od":
            hdr = "<tr><th>Date</th><th>Description</th><th class='r'>Debit</th><th class='r'>Credit</th><th class='r'>Balance</th></tr>"
        else:
            hdr = "<tr><th>Txn<br>Date</th><th>Narration</th><th class='r'>Amount<br>(INR)</th><th class='r'>Closing<br>Balance</th></tr>"

        op_str = fmt_indian(opening)
        cl_str = (f"-{fmt_indian(abs(closing))}" if closing < 0 else fmt_indian(closing))
        head_html = (
            f"<h2>Synthetic Independent Bank Statement ({html.escape(name)})</h2>"
            f"<div class='sub'>Statement Period: {p_start:%d %b %Y} to {p_end:%d %b %Y}</div>"
            f"<div class='box'>Opening Balance: INR {op_str} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Closing Balance: INR {cl_str} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Total Debits: INR {fmt_indian(tot_deb)} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Total Credits: INR {fmt_indian(tot_cred)}</div>"
        )
        body = f"<!doctype html><html><head>{BASE_CSS}</head><body>{head_html}<table><thead>{hdr}</thead><tbody>{''.join(rows_html)}</tbody></table></body></html>"
        pdf_bytes = _render_html_pdf(body)
        truth = {
            "layout": name,
            "category": cat,
            "split": "independent",
            "has_balance": has_bal,
            "summary_printed": True,
            "expected_review": defect is not None,
            "image_only": False,
            "source_defect": (
                {"type": "tampered_amount" if defect == "src_amount_tamper" else "missing_row",
                 "row": 2 if defect == "src_amount_tamper" else 3}
                if defect else None
            ),
            "opening": f"{opening:.2f}",
            "closing": f"{closing:.2f}",
            "original_rows": orig,
            "printed_rows": printed,
        }
        cases.append((name, pdf_bytes, truth))
    return cases


def run_independent_eval() -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cases = _build_cases()
    for name, pdf, truth in cases:
        (OUT_DIR / f"{name}.pdf").write_bytes(pdf)
        (OUT_DIR / f"{name}.truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")

    arms = {}
    per_case = {}
    for mode in ("baseline", "validated", "full", "full_fixed"):
        scores = []
        for name, pdf, truth in cases:
            sc = score_doc(truth, process(pdf, mode=mode, name=f"{name}.pdf"))
            sc["name"] = name
            scores.append(sc)
        arms[mode] = summarize(scores)
        per_case[mode] = scores

    res = {"total": len(cases), "arms": arms, "per_case": per_case}
    OUT_JSON.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")

    md = [
        f"# Independent-Renderer Evaluation ({len(cases)} HTML/CSS PDFs via PyMuPDF Story, non-ReportLab)",
        "",
        "| Arm | Exact financial docs | Problem docs caught | Silently imported wrong | Review rate |",
        "|---|---|---|---|---|",
    ]
    for mode in ("baseline", "validated", "full", "full_fixed"):
        s = arms[mode]
        md.append(
            f"| `{mode}` | {s['doc_exact_financial']['k']}/{s['docs']} | "
            f"{s['recall']['k']}/{s['recall']['n']} | "
            f"**{s['false_acceptance']['k']}/{s['false_acceptance']['n']}** | "
            f"{s['review_rate']['rate']:.0%} |"
        )
    md += [
        "",
        "## Per-document breakdown (`full` vs `full_fixed`)",
        "",
        "| Case | Category | `full` exact? · status | `full_fixed` exact? · status |",
        "|---|---|---|---|",
    ]
    for c_full, c_fix in zip(per_case["full"], per_case["full_fixed"]):
        md.append(
            f"| `{c_full['name']}` | {c_full['category']} | "
            f"{'yes' if not c_full['fin_error'] else 'no'} · `{c_full['status']}` | "
            f"{'yes' if not c_fix['fin_error'] else 'no'} · `{c_fix['status']}` |"
        )
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    run_independent_eval()
    print(OUT_MD.read_text(encoding="utf-8"))

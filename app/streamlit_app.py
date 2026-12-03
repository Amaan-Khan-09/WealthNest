"""Statement Guard demo.  Run:  streamlit run app/streamlit_app.py

Synthetic statements only. Uploaded files are held in memory for the session and never written to disk."""
from __future__ import annotations

import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import pymupdf  # noqa: E402
import streamlit as st  # noqa: E402

from statement_guard.export import to_aa_like, to_csv, to_json  # noqa: E402
from statement_guard.holdings import holdings_to_csv, holdings_to_json, process_holdings  # noqa: E402
from statement_guard.models import Status  # noqa: E402
from statement_guard.money import fmt_indian  # noqa: E402
from statement_guard.ocr_gate import diagnose_scan  # noqa: E402
from statement_guard.pipeline import MODES, process  # noqa: E402
from statement_guard.resolve import (AMOUNT, BALANCE, DUPLICATE, MISSING, apply_amount, apply_balance,  # noqa: E402
                                     apply_missing_row, apply_remove, confirm_previous, explain, read_break)
from statement_guard.review import apply_table_edits, table_rows  # noqa: E402
from app.ui_theme import inject_theme, render_batch_vault_header, render_landing_hero, render_stage_strip  # noqa: E402

SAMPLES = ROOT / "fixtures" / "samples"
MAX_UPLOAD_MB = 10
SAMPLE_LABELS = {
    "1": "1 · Clean statement",
    "2": "2 · Amount does not add up",
    "3": "3 · A credit is missing",
    "4": "4 · Damaged text, repaired",
    "5": "5 · Scanned image",
    "6": "6 · Plausible but wrong (parser test)",
}
UNCHECKED = ("warning", "IMPORTED WITHOUT ANY CHECKS",
             "This mode runs no verification. Whatever it read would reach the dashboard.")
# the first problem worth showing a reviewer, most informative first
CARD_ORDER = ["balance_break", "date_outside_period", "date_order", "unparsed_number", "direction_unknown",
              "amount_missing", "layout_bleed"]

st.set_page_config(page_title="Statement Guard", page_icon="🧾", layout="wide")
inject_theme()

BANNER = {
    Status.READY: ("success", "READY TO IMPORT", "Every check passed. Nothing was auto-changed."),
    Status.READY_AUTOFIXED: ("warning", "READY TO IMPORT, with auto-corrections",
                             "Passed after evidence-backed repairs. Each repair is listed below; spot-check them."),
    Status.READY_REVIEWED: ("success", "READY TO IMPORT (human-reviewed)", "A reviewer edited this and it passed the same checks again."),
    Status.NEEDS_REVIEW: ("error", "NEEDS REVIEW. Not import-ready", "At least one check failed. Nothing is imported until it is fixed."),
    Status.UNSUPPORTED: ("error", "UNSUPPORTED. Routed to review", "This file cannot be read reliably, so nothing was guessed."),
}


def inr(v: Decimal | None) -> str:
    return "not found" if v is None else f"₹{fmt_indian(v)}"


def signed_inr(v: Decimal) -> str:
    return ("+" if v > 0 else "−" if v < 0 else "") + f"₹{fmt_indian(abs(v))}"


@st.cache_resource
def sample_bytes() -> frozenset:
    return frozenset(p.read_bytes() for p in SAMPLES.glob("*.pdf"))


@st.cache_data(show_spinner=False, max_entries=64)
def _process_sample(data: bytes, mode: str, name: str, ocr: bool):
    return process(data, mode=mode, name=name, ocr=ocr)


def process_cached(data: bytes, mode: str, name: str, ocr: bool = False):
    """Cache only the bundled samples. The cache is shared by every visitor, so an uploaded file is never put in it."""
    if data in sample_bytes():
        return _process_sample(data, mode, name, ocr)
    return process(data, mode=mode, name=name, ocr=ocr)


def load(name: str, data: bytes) -> None:
    st.session_state.view = None
    st.session_state.pdf = data
    st.session_state.name = name
    st.session_state.stmt = process_cached(data, mode=st.session_state.get("mode", "full_fixed"), name=name,
                                                  ocr=bool(st.session_state.get("ocr", False)))
    st.session_state.original = st.session_state.stmt
    st.session_state.rev = st.session_state.get("rev", 0) + 1


def replace_stmt(new) -> None:
    st.session_state.stmt = new
    st.session_state.rev = st.session_state.get("rev", 0) + 1
    st.rerun()


def crop_png(pdf: bytes, page_no: int, bbox, prev_bbox=None) -> bytes:
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        page = doc[page_no - 1]
        x0, y0, x1, y1 = bbox
        top = min(y0, prev_bbox[1]) if prev_bbox else y0
        r = pymupdf.Rect(24, max(0, top - 24), page.rect.width - 24, min(page.rect.height, y1 + 14))
        sh = page.new_shape()
        sh.draw_rect(pymupdf.Rect(x0 - 2, y0 - 1.5, x1 + 2, y1 + 1.5))
        sh.finish(color=(0.85, 0.1, 0.1), width=1.3)
        sh.commit()
        return page.get_pixmap(clip=r, dpi=150).tobytes("png")
    finally:
        doc.close()


def revalidate(stmt, mutate) -> None:
    rows = table_rows(stmt)
    mutate(rows)
    replace_stmt(apply_table_edits(stmt, rows))


# ---------------------------------------------------------------------------- review cards
def first_problem(stmt):
    for code in CARD_ORDER:
        hits = [f for f in stmt.errors() if f.code == code and f.row_idx is not None]
        if hits:
            return min(hits, key=lambda f: f.row_idx)
    return next((f for f in stmt.errors() if f.row_idx is not None), None)


HOLD = "hold"


def source_line(stmt, row_idx: int) -> None:
    t = stmt.txns[row_idx]
    pdf = st.session_state.get("pdf")
    if t.bbox and pdf:
        prev = stmt.txns[t.idx - 1].bbox if t.idx > 0 and stmt.txns[t.idx - 1].page == t.page else None
        st.image(crop_png(pdf, t.page, t.bbox, prev), caption=f"Page {t.page}. Red box = this row; the row above gives the starting balance.")


def money_input(label: str, key: str) -> str:
    return st.text_input(label, value="", placeholder="type it from your bank record", key=key)


def parse_money(text: str) -> Decimal:
    try:
        return Decimal(text.replace(",", "").replace("₹", "").strip())
    except InvalidOperation as e:
        raise ValueError("enter the amount as a number") from e


def break_card(stmt, flag) -> None:
    """The balance does not follow: show the line, the gap, every explanation that would balance it, and apply only
    what the user chooses, types and confirms."""
    b = read_break(stmt, flag)
    i = b.row_idx
    rev = st.session_state.get("rev", 0)
    n_rows = len({f.row_idx for f in stmt.errors() if f.row_idx is not None})
    with st.container(border=True):
        st.subheader(f"Check row {i + 1}" + (f"  ·  {n_rows} rows need attention" if n_rows > 1 else ""))
        st.markdown("**1. Where it stops adding up**")
        source_line(stmt, i)
        direction = "money in" if b.row_signed > 0 else "money out"
        t = stmt.txns[i]
        st.text(f"Read from the red line: {t.date:%d %b %Y} · {direction} {inr(abs(b.row_signed))} · balance {inr(t.balance)}"
                if t.date else f"Read from the red line: no date · {direction} {inr(abs(b.row_signed))} · balance {inr(t.balance)}")
        st.caption("If the PDF shows something different, the reading is wrong. If it shows the same, compare with your bank's record.")
        c1, c2, c3 = st.columns(3)
        c1.metric("Balance moved by", signed_inr(b.movement))
        c2.metric(f"This line says ({direction})", signed_inr(b.row_signed))
        c3.metric("Unexplained gap", inr(abs(b.gap)))
        st.markdown("**2. What could explain it**")
        options = explain(stmt, flag)
        working = [e for e in options if e.clears_all]
        if len(working) > 1:
            st.warning(f"{len(working)} different explanations would each make this statement add up. "
                       "Arithmetic cannot tell which is true. Only your bank record can.")
        for e in options:
            st.text(f"• {e.title}: {e.needs}." + ("  Would then pass every check." if e.clears_all else "  Other checks would still fail."))
        st.markdown("**3. What does your bank record show?**")
        titles = {HOLD: "I can't confirm it yet: keep it held"} | {e.kind: e.title for e in options}
        choice = st.radio("What the record shows", list(titles), format_func=titles.get, index=0, key=f"why_{rev}",
                          label_visibility="collapsed")
        if choice == HOLD:
            st.caption("The statement stays held and nothing is imported.")
            return
        side = when = None
        text = description = ""
        if choice in (AMOUNT, MISSING):
            side = st.radio("Money in or out?", ["credit", "debit"], index=None, horizontal=True, key=f"side_{rev}",
                            format_func={"credit": "money in (credit)", "debit": "money out (debit)"}.get)
            text = money_input("Amount", f"amt_{rev}")
        if choice == MISSING:
            when = st.date_input("Date of the missing transaction", value=None, key=f"when_{rev}")
            description = st.text_input("Description", value="", key=f"desc_{rev}")
        if choice == BALANCE:
            text = money_input("Correct balance on this line", f"bal_{rev}")
        before_text, nothing_before = "", False
        if choice in (AMOUNT, MISSING):
            st.markdown("**One more fact, from your bank record (not from the picture above)**")
            what = f"{t.date:%d %b} · {t.description[:40]}" if t.date else t.description[:40]
            st.text(f"Find this transaction in your record: {what}")
            if i == 0:
                nothing_before = st.checkbox("My record shows no earlier transaction in this period", key=f"none_{rev}")
            if not nothing_before:
                before_text = money_input("Amount of the transaction just before it", f"prev_{rev}")
        ok = st.checkbox("I checked this against the bank's record", key=f"ok_{rev}")
        if st.button("Apply and run the checks again", type="primary", disabled=not ok, key="apply_fix"):
            try:
                if choice in (AMOUNT, MISSING) and side is None:
                    raise ValueError("choose money in or money out")
                if choice == MISSING and when is None:
                    raise ValueError("enter the date of the missing transaction")
                if choice == AMOUNT:
                    new = apply_amount(stmt, i, side, parse_money(text))
                    confirm_previous(new, i, None if nothing_before else parse_money(before_text))
                elif choice == MISSING:
                    new = apply_missing_row(stmt, i, when, description or "(added by reviewer)", side, parse_money(text))
                    confirm_previous(new, i + 1, None if nothing_before else parse_money(before_text))
                elif choice == BALANCE:
                    new = apply_balance(stmt, i, parse_money(text))
                else:
                    new = apply_remove(stmt, i)
            except ValueError as e:
                st.error(str(e))
            else:
                replace_stmt(new)


def row_card(stmt, flag) -> None:
    if flag.code == "balance_break" and read_break(stmt, flag):
        break_card(stmt, flag)
        return
    t = stmt.txns[flag.row_idx]
    n_rows = len({f.row_idx for f in stmt.errors() if f.row_idx is not None})
    with st.container(border=True):
        st.subheader(f"Check row {flag.row_idx + 1}" + (f"  ·  {n_rows} rows need attention" if n_rows > 1 else ""))
        st.markdown("**1. The line in the statement**")
        source_line(stmt, flag.row_idx)
        st.text(flag.message)                                  # plain text: messages can echo PDF content
        st.markdown("**2. What you can do**")
        if flag.code in ("date_outside_period", "date_order"):
            new = st.date_input("Correct date (from the bank's record)", value=t.date, key=f"dt_{st.session_state.get('rev', 0)}")
            if st.button("Save this date and run the checks again", type="primary", key="apply_date"):
                revalidate(stmt, lambda rows: rows[flag.row_idx].__setitem__("date", new))
        else:
            st.caption("Correct the value in the **Review & edit** tab, then re-validate.")
        st.caption("Or do nothing: the statement stays held and nothing is imported.")


def changes_panel(stmt) -> None:
    """What a correction changed, so the effect is visible before anything is exported."""
    first = st.session_state.original
    total = lambda s, f: sum((getattr(t, f) or Decimal(0) for t in s.txns), Decimal(0))  # noqa: E731
    label = lambda s: "ready" if s.importable else "held"  # noqa: E731
    st.markdown("**What changed after your correction**")
    st.dataframe(pd.DataFrame([
        {"": "Status", "As read": label(first), "Now": label(stmt)},
        {"": "Rows", "As read": str(len(first.txns)), "Now": str(len(stmt.txns))},
        {"": "Money in", "As read": inr(total(first, "credit")), "Now": inr(total(stmt, "credit"))},
        {"": "Money out", "As read": inr(total(first, "debit")), "Now": inr(total(stmt, "debit"))},
        {"": "Failed checks", "As read": str(len(first.errors())), "Now": str(len(stmt.errors()))},
    ]), hide_index=True, width="stretch")
    st.text("\n".join(stmt.reviewer_edits))


def anchor_card(stmt) -> None:
    with st.container(border=True):
        st.subheader("Two numbers would verify this statement")
        st.write("It prints a running balance but no opening or closing balance, so the first row cannot be checked. "
                 "Enter both from your bank's record. They are checked against every row.")
        c1, c2 = st.columns(2)
        op = c1.text_input("Opening balance", value="" if stmt.opening is None else str(stmt.opening), key="anchor_open")
        cl = c2.text_input("Closing balance", value="" if stmt.closing is None else str(stmt.closing), key="anchor_close")
        if st.button("Verify with these balances", type="primary", key="apply_anchor"):
            try:
                new = apply_table_edits(stmt, table_rows(stmt), opening=Decimal(op.replace(",", "")),
                                        closing=Decimal(cl.replace(",", "")))
            except (InvalidOperation, ValueError):
                st.error("Enter both balances as numbers.")
            else:
                replace_stmt(new)


def compare_panel(stmt) -> None:
    pdf = st.session_state.get("pdf")
    base = process_cached(pdf, mode="baseline", name=stmt.source_name)
    guard = st.session_state.original
    money = lambda s, f: sum((getattr(t, f) or Decimal(0) for t in s.txns), Decimal(0))  # noqa: E731
    keys = lambda s: [(t.date, t.debit, t.credit) for t in s.txns]  # noqa: E731
    a, b = keys(base), keys(guard)
    differ = sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))
    c1, c2 = st.columns(2)
    for col, label, s in ((c1, "Straightforward parser, no checks", base), (c2, "Statement Guard", guard)):
        with col, st.container(border=True):
            st.markdown(f"**{label}**")
            st.write(f"Status: `{s.status.value}`  ·  {len(s.txns)} rows")
            st.metric("Money in", inr(money(s, "credit")))
            st.metric("Money out", inr(money(s, "debit")))
    if differ:
        st.warning(f"The two readings differ on {differ} of {max(len(a), len(b))} rows. The parser without checks would import its version as it is.")
    else:
        st.info("Both read the same rows from this file; the difference is whether anything checks them.")
    st.caption("The comparison parser is our own reproduction for this prototype. It says nothing about how any real app parses files.")


BATCH = ("1_clean_statement.pdf", "3_missing_row_caught.pdf")


def why(stmt) -> str:
    """One plain sentence a user can act on."""
    if stmt.importable:
        return f"{len(stmt.txns)} rows. Every running balance and the totals add up."
    f = first_problem(stmt)
    b = f and read_break(stmt, f)
    if b:
        side = "money in" if b.row_signed > 0 else "money out"
        return (f"Row {b.row_idx + 1}: the balance moved by {signed_inr(b.movement)}, but this line says {side} "
                f"{inr(abs(b.row_signed))}. {inr(abs(b.gap))} is unexplained.")
    if f:
        return f"Row {f.row_idx + 1}: {f.message}"
    return stmt.errors()[0].message if stmt.errors() else "Held for review."


def batch_view() -> None:
    """Proposed result screen for several statements: which file is ready, which is held, and why."""
    mode = st.session_state.get("mode", "full_fixed")
    results = [(n, (SAMPLES / n).read_bytes()) for n in BATCH]
    checked = [(n, data, process_cached(data, mode=mode, name=n)) for n, data in results]
    ready = sum(s.importable for _, _, s in checked)
    st.subheader(f"{len(checked)} statements checked: {ready} ready, {len(checked) - ready} held")
    render_batch_vault_header(ready, len(checked))
    st.caption("A proposed result screen, shown with two synthetic statements. Nothing held is imported.")

    def _family_rollup(items) -> None:
        verified_bal = sum(((s.closing or Decimal(0)) for _, _, s in items if s.importable), Decimal(0))
        held_bal = sum(((s.closing or Decimal(0)) for _, _, s in items if not s.importable), Decimal(0))
        f1, f2, f3 = st.columns(3)
        f1.metric("Verified family cash balance", inr(verified_bal))
        f2.metric("Quarantined (held out of net worth)", inr(held_bal))
        f3.metric("Protected accounts", f"{sum(s.importable for _, _, s in items)} / {len(items)} ready")

    _family_rollup(checked)
    for name, data, s in checked:
        with st.container(border=True):
            left, right = st.columns([5, 1])
            left.markdown(f"{'✅ **Ready**' if s.importable else '⛔ **Held**'}  ·  `{name}`")
            left.text(why(s))
            if right.button("Open", key=f"open_{name}", width="stretch"):
                load(name, data)
                st.rerun()

    st.divider()
    st.markdown("**Check your own synthetic batch (multiple PDFs)**")
    uploads = st.file_uploader("Upload multiple synthetic bank-statement PDFs", type=["pdf"],
                               accept_multiple_files=True, key="batch_uploads")
    if uploads:
        up_results = []
        for idx, up in enumerate(uploads):
            if up.size > MAX_UPLOAD_MB * 1_000_000:
                st.error(f"`{up.name}` is larger than {MAX_UPLOAD_MB} MB.")
                continue
            raw = up.getvalue()
            up_results.append((idx, up.name, raw, process_cached(raw, mode=mode, name=up.name)))
        if up_results:
            up_ready = sum(s.importable for _, _, _, s in up_results)
            st.caption(f"Uploaded batch: {up_ready} ready, {len(up_results) - up_ready} held.")
            _family_rollup([(n, raw, s) for _, n, raw, s in up_results])
            for idx, name, raw, s in up_results:
                with st.container(border=True):
                    left, right = st.columns([5, 1])
                    left.markdown(f"{'✅ **Ready**' if s.importable else '⛔ **Held**'}  ·  `{name}`")
                    left.text(why(s))
                    if right.button("Open", key=f"open_up_{idx}_{name}", width="stretch"):
                        load(name, raw)
                        st.rerun()


# ---------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Statement Guard")
    st.caption("Bank-statement PDF → checked transactions, or the exact reason it cannot be trusted. "
               "**Synthetic data only. Do not upload real statements.**")
    st.selectbox("Pipeline", MODES, index=MODES.index("full_fixed"), key="mode",
                 help="full_fixed = the demo pipeline. baseline/naive show what happens without checks.")
    from statement_guard.ocr_reader import available as ocr_available
    if ocr_available():
        st.toggle("Read scanned PDFs with OCR (slow, optional)", key="ocr",
                  help="Offline OCR reads the picture; every value is then checked against the printed balances.")
    else:
        st.caption("Scanned PDFs are held. Optional OCR: see requirements-ocr.txt.")
    if st.button("Two statements at once", key="batch", width="stretch", type="primary"):
        st.session_state.view = "batch"
    st.subheader("Try a sample")
    labels = {p.name: p for p in sorted(SAMPLES.glob("*.pdf"))}
    for fname, p in labels.items():
        if st.button(SAMPLE_LABELS.get(fname.split("_")[0], fname), key=f"s_{fname}", width="stretch"):
            load(fname, p.read_bytes())
    st.subheader("Or upload")
    up = st.file_uploader("PDF (synthetic only)", type=["pdf"], label_visibility="collapsed")
    if up is not None and st.session_state.get("name") != up.name:
        if up.size > MAX_UPLOAD_MB * 1_000_000:
            st.error(f"File larger than {MAX_UPLOAD_MB} MB.")
        else:
            load(up.name, up.getvalue())

_q = st.query_params.get("sample")
if _q and st.session_state.get("loaded_q") != _q:          # deep link: ?sample=2 opens the 2nd sample
    st.session_state.loaded_q = _q
    _hit = [p for n, p in labels.items() if n.startswith(f"{_q}_")]
    if _hit:
        load(_hit[0].name, _hit[0].read_bytes())
_cfg = (st.session_state["mode"], bool(st.session_state.get("ocr", False)))
if st.session_state.get("pdf") and st.session_state.get("stmt_cfg", _cfg) != _cfg:
    load(st.session_state.name, st.session_state.pdf)          # pipeline or OCR switch changed: re-run on the same file
st.session_state.stmt_cfg = _cfg
st.session_state.stmt_mode = st.session_state["mode"]
stmt = st.session_state.get("stmt")
st.title("Statement Guard")
if st.session_state.get("view") == "batch":
    batch_view()
    st.stop()
if stmt is None:
    render_landing_hero()
    st.info("Pick a sample on the left. For the 90-second demo start with **Two statements at once**.")
    st.stop()

# ---------------------------------------------------------------------------- result
kind, title, sub = BANNER[stmt.status]
if stmt.mode in ("baseline", "naive") and stmt.status == Status.READY:
    kind, title, sub = UNCHECKED
getattr(st, kind)(f"**{title}**  \n{sub}")
render_stage_strip(stmt)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows extracted", len(stmt.txns))
c2.metric("Opening balance", inr(stmt.opening))
c3.metric("Closing balance", inr(stmt.closing))
c4.metric("Verification", {"full_chain": "row by row", "totals_only": "totals only", "none": "none"}[stmt.verification_level])
if stmt.txns:
    m1, m2, _, _ = st.columns(4)
    suffix = "" if stmt.reviewer_edits else " (as read)"
    m1.metric("Money in" + suffix, inr(sum((t.credit or Decimal(0) for t in stmt.txns), Decimal(0))))
    m2.metric("Money out" + suffix, inr(sum((t.debit or Decimal(0) for t in stmt.txns), Decimal(0))))
    if stmt.mode in ("baseline", "naive") and len(stmt.txns) > 1:
        with st.expander("First rows as this parser read them", expanded=True):
            st.dataframe(pd.DataFrame([{"date": t.date, "narration": t.description[:48], "money out": inr(t.debit) if t.debit is not None else "",
                                        "money in": inr(t.credit) if t.credit is not None else ""} for t in stmt.txns[:6]]),
                         hide_index=True, width="stretch")

if stmt.reviewer_edits:
    changes_panel(stmt)

if st.session_state.get("name") == "6_plausible_but_wrong.pdf":
    st.info("**What this sample shows.** The statement is correct: money in ₹13,06,760.05, money out ₹5,05,372.51. "
            "**full_fixed** reads it that way. Switch Pipeline to **baseline** to see a simple parser import it with money out ₹0.00, "
            "then to **validated** to see the same reading held by the checks.")

if not stmt.txns and stmt.status != Status.UNSUPPORTED:
    found = [name for name, value in (("opening balance", stmt.opening), ("closing balance", stmt.closing)) if value is not None]
    st.info(f"**Layout not supported.** Read from this file: {' and '.join(found) if found else 'no balances'}. "
            "Not read: the transaction table, so nothing is imported. Next step: ask the bank for the e-statement PDF with a "
            "table that has Date, Description, Debit, Credit and Balance columns, or enter the transactions by hand.")

if stmt.status == Status.NEEDS_REVIEW and stmt.mode not in ("baseline", "naive"):
    if any(f.code == "unanchored" for f in stmt.errors()) and not first_problem(stmt):
        anchor_card(stmt)
    elif first_problem(stmt):
        row_card(stmt, first_problem(stmt))

if st.session_state.get("pdf") and stmt.status != Status.UNSUPPORTED and stmt.mode == "full_fixed":
    if st.toggle("Compare with a parser that has no checks", key="compare"):
        compare_panel(stmt)

tab_res, tab_fix, tab_exp, tab_cas = st.tabs(["All checks", "Review & edit", "Export", "CAS Holdings (PoC)"])

with tab_res:
    errs = stmt.errors()
    if errs:
        st.subheader(f"{len(errs)} check(s) failed")
        st.dataframe(pd.DataFrame([{"row": (str(f.row_idx + 1) if f.row_idx is not None else "whole statement"),
                                    "check": f.code, "why": f.message} for f in errs]),
                     column_config={"row": st.column_config.TextColumn(width="small"),
                                    "check": st.column_config.TextColumn(width="small"),
                                    "why": st.column_config.TextColumn(width="large")},
                     hide_index=True, width="stretch")
    elif stmt.mode in ("baseline", "naive"):
        st.warning("This pipeline runs **no checks**: whatever it read would be imported.")
    else:
        st.success("All checks passed: opening + credits − debits = closing, and every running balance follows from its row.")
    for f in stmt.flags:
        if f.severity == "info":
            st.caption(f"ℹ️ {f.message}")
    if stmt.period_start:
        st.caption(f"Dates checked against the printed period {stmt.period_start:%d %b %Y} to {stmt.period_end:%d %b %Y}. "
                   "A wrong date that stays inside the period and in order cannot be detected.")
    if stmt.mode == "full_fixed" and stmt.status != Status.UNSUPPORTED:
        with st.expander("What is read, what is checked, and what can slip through"):
            st.markdown(
                "- **Read from the PDF:** each line's date, description, money in or out and balance, plus the printed "
                "opening and closing balance, totals and period.\n"
                "- **Checked against each other:** every running balance, opening + money in − money out = closing, "
                "printed totals, date order and the printed period. A statement with no running balance only gets the totals check.\n"
                "- **Not verified:** descriptions, a wrong date that stays in order and inside the period, amounts and balances "
                "changed so that they still agree, and whether the statement is genuine.")
    if stmt.repairs:
        st.subheader("Auto-corrections (each confirmed by the printed balances)")
        st.dataframe(pd.DataFrame([{"row": str(r.row_idx + 1) if r.row_idx is not None else "-", "kind": r.kind, "field": r.field,
                                    "printed": r.before, "corrected to": r.after, "evidence": r.evidence}
                                   for r in stmt.repairs]), hide_index=True, width="stretch")
    if stmt.layout_notes:
        st.caption("Layout notes: " + "; ".join(stmt.layout_notes))
    if stmt.status == Status.UNSUPPORTED and st.session_state.get("pdf"):
        diag = diagnose_scan(st.session_state["pdf"])
        dpi_str = f"{diag.median_dpi:.0f} median DPI" if diag.median_dpi is not None else "no raster DPI"
        st.caption(f"Scan diagnostics: {diag.pages} page(s), {diag.total_words} text-layer words, "
                   f"{diag.image_count} image(s) ({dpi_str}). {diag.recommendation}")
    st.caption(f"Pipeline: {stmt.mode} · {stmt.runtime_ms:.0f} ms · {stmt.page_count} page(s)")

with tab_fix:
    if stmt.status == Status.UNSUPPORTED:
        st.warning("Nothing to edit: the file could not be read. Re-export a text-based PDF from the bank, "
                   "or enter the statement manually.")
    elif not stmt.txns:
        st.warning("No transaction rows were read, so there is nothing to edit. The file stays held.")
    else:
        st.caption("Add, delete or change rows. Re-validation applies the same checks; only a clean result unlocks import.")
        df = pd.DataFrame(table_rows(stmt))
        for col in ("debit", "credit", "balance"):
            df[col] = df[col].map(lambda v: None if v is None else str(v))
        edited = st.data_editor(
            df, num_rows="dynamic", hide_index=True, width="stretch", key=f"ed_{st.session_state.get('rev', 0)}",
            column_config={"_orig": None, "page": st.column_config.NumberColumn(disabled=True),
                           "date": st.column_config.DateColumn(format="YYYY-MM-DD"),
                           "debit": st.column_config.TextColumn(), "credit": st.column_config.TextColumn(),
                           "balance": st.column_config.TextColumn()})
        cc1, cc2 = st.columns(2)
        with cc1:
            op = st.text_input("Opening balance", value="" if stmt.opening is None else str(stmt.opening))
        with cc2:
            cl = st.text_input("Closing balance", value="" if stmt.closing is None else str(stmt.closing))
        if st.button("Re-validate", key="revalidate"):
            try:
                new = apply_table_edits(stmt, edited.to_dict("records"),
                                        opening=Decimal(op.replace(",", "")) if op.strip() else None,
                                        closing=Decimal(cl.replace(",", "")) if cl.strip() else None)
            except (ValueError, ArithmeticError) as e:
                st.error(f"Could not apply edits: {e}")
            else:
                replace_stmt(new)
        if st.session_state.get("original") is not stmt and st.button("Reset to extracted result"):
            replace_stmt(st.session_state.original)

with tab_exp:
    if stmt.importable:
        st.success("Import-ready export")
        st.download_button("Download JSON (import-ready)", to_json(stmt), file_name="statement.json", mime="application/json")
        st.download_button("Download CSV", to_csv(stmt), file_name="statement.csv", mime="text/csv")
        with st.expander("Illustrative canonical shape (modelled on the public AA deposit schema)"):
            st.json(to_aa_like(stmt))
    else:
        st.warning("Import export is disabled while the statement is unresolved.")
        st.download_button("Download diagnostics JSON (NOT import-ready)", to_json(stmt), file_name="diagnostics.json",
                           mime="application/json")

with tab_cas:
    st.caption("Mutual-fund CAS & Demat holdings verification: checks unit rollforward, "
               "units × NAV/price = market value, and AMC/portfolio totals. Separate from the locked bank benchmark.")
    from bench.holdings_eval import make_holdings_case

    hc1, hc2, hc3 = st.columns(3)
    if hc1.button("Sample: Clean CAS", key="cas_sample_clean", width="stretch"):
        cas_pdf, _ = make_holdings_case("C2", "clean", 5001)
        st.session_state["cas_pdf"] = cas_pdf
        st.session_state["cas_stmt"] = process_holdings(cas_pdf, name="cas_multiline_clean.pdf")
    if hc2.button("Sample: Valuation mismatch", key="cas_sample_val", width="stretch"):
        cas_pdf, _ = make_holdings_case("C1", "valuation_mismatch", 5003)
        st.session_state["cas_pdf"] = cas_pdf
        st.session_state["cas_stmt"] = process_holdings(cas_pdf, name="cas_valuation_mismatch.pdf")
    if hc3.button("Sample: Demat equity break", key="cas_sample_demat", width="stretch"):
        cas_pdf, _ = make_holdings_case("D1", "unit_rollforward_break", 5015)
        st.session_state["cas_pdf"] = cas_pdf
        st.session_state["cas_stmt"] = process_holdings(cas_pdf, name="demat_break.pdf")

    cas_up = st.file_uploader("Or upload a synthetic CAS/Demat PDF", type=["pdf"], key="cas_upload")
    if cas_up is not None:
        cas_bytes = cas_up.getvalue()
        st.session_state["cas_pdf"] = cas_bytes
        st.session_state["cas_stmt"] = process_holdings(cas_bytes, name=cas_up.name)
    cas = st.session_state.get("cas_stmt")
    if cas is not None:
        st.info(f"Holdings status: `{cas.status.value}` · {len(cas.holdings)} holding(s) · "
                f"declared total {inr(cas.declared_portfolio_total)} · {len(cas.errors())} error(s)")
        first_err = next((f for f in cas.errors() if f.row_idx is not None), None)
        if first_err is not None and first_err.row_idx < len(cas.holdings):
            bad_h = cas.holdings[first_err.row_idx]
            if bad_h.bbox and st.session_state.get("cas_pdf"):
                st.image(crop_png(st.session_state["cas_pdf"], bad_h.page, bad_h.bbox),
                         caption=f"Page {bad_h.page} · {first_err.code}: {first_err.message}")
        if cas.holdings:
            st.dataframe(pd.DataFrame([{
                "amc": h.amc, "folio": h.folio, "isin": h.isin,
                "closing_units": str(h.closing_units), "nav": str(h.nav), "market_value": str(h.market_value),
            } for h in cas.holdings]), hide_index=True, width="stretch")
        if cas.errors():
            st.dataframe(pd.DataFrame([{"row": (str(f.row_idx + 1) if f.row_idx is not None else "summary"),
                                        "check": f.code, "why": f.message} for f in cas.errors()]),
                         hide_index=True, width="stretch")
        if cas.importable:
            st.download_button("Download CAS JSON (import-ready)", holdings_to_json(cas),
                               file_name="holdings.json", mime="application/json", key="dl_cas_json")
            st.download_button("Download CAS CSV", holdings_to_csv(cas),
                               file_name="holdings.csv", mime="text/csv", key="dl_cas_csv")

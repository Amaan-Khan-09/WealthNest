"""Mutual-fund CAS & Demat holdings extractor, invariant validator, and review helpers.

Bank statements verify row amounts against running balances. Holdings statements (CAMS/KFintech CAS
and NSDL/CDSL demat summaries) do not have a transaction running balance; instead they carry three
independent arithmetic invariants:

  1. Unit / quantity rollforward: opening_units + inflows - outflows == closing_units
  2. Valuation identity:          closing_units * nav == market_value  (within rounding tolerance)
  3. Section / portfolio totals:  sum(holding market_value) == declared AMC / portfolio total

Supports three text-layer layouts:
  * Single-line CAS tabular rows (folio, ISIN, scheme, units/NAV/value)
  * Multi-line CAMS/KFintech CAS blocks (Folio header + ISIN line + wrapped metric line)
  * NSDL/CDSL Demat summary rows (INE... / INF... ISIN, security, qty, price, market value)
"""
from __future__ import annotations

import csv
import io
import json
import re
from decimal import Decimal
from pathlib import Path

import pymupdf
from pydantic import BaseModel, Field

from .export import csv_safe
from .extract import UnsupportedPDF, group_lines, is_image_only, open_pdf, read_words
from .models import Flag, IMPORTABLE, Status
from .money import grouping_is_valid

ZERO = Decimal("0")
UNIT_TOL = Decimal("0.001")
VAL_TOL = Decimal("1.00")

ISIN_RE = re.compile(r"\bIN[FE][A-Z0-9]{9}\b")
FOLIO_RE = re.compile(r"\b[A-Z0-9]{4,12}(?:/[A-Z0-9]{1,6})?\b")
FOLIO_HDR_RE = re.compile(r"folio\s*(?:no\.?|number)?\s*[:\-]\s*([A-Z0-9/]{4,20})", re.I)
DECLARED_TOTAL_RE = re.compile(
    r"(?:total\s+(?:portfolio|demat|holdings)\s+value|grand\s+total)\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.\d{2})",
    re.I,
)
AMC_TOTAL_RE = re.compile(r"amc\s+total\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.\d{2})", re.I)
NUM_TOKEN_RE = re.compile(r"^-?[\d,]+(?:\.\d{1,4})?$")

LABELED_NUMS = {
    "opening_units": re.compile(r"opening\s*(?:units|bal(?:ance)?)\s*[:\-]?\s*([\d,]+\.\d{1,4})", re.I),
    "inflows": re.compile(r"(?:inflows?|purchases?|additions?)\s*[:\-]?\s*([\d,]+\.\d{1,4})", re.I),
    "outflows": re.compile(r"(?:outflows?|redemptions?|sales?)\s*[:\-]?\s*([\d,]+\.\d{1,4})", re.I),
    "closing_units": re.compile(
        r"(?:\bclosing\s*(?:units|bal(?:ance)?)|(?<!opening\s)\b(?:units|qty))\s*[:\-]?\s*([\d,]+\.\d{1,4})", re.I
    ),
    "nav": re.compile(r"(?:nav|price)\s*(?:\([^)]*\))?\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.\d{1,4})", re.I),
    "market_value": re.compile(r"(?:market\s*value|valuation|value)\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.\d{1,2})", re.I),
}


class HoldingRow(BaseModel):
    idx: int
    page: int = 1
    amc: str = ""
    folio: str = ""
    scheme: str = ""
    isin: str = ""
    opening_units: Decimal | None = None
    inflows: Decimal = ZERO
    outflows: Decimal = ZERO
    closing_units: Decimal | None = None
    nav: Decimal | None = None
    market_value: Decimal | None = None
    bbox: tuple[float, float, float, float] | None = None
    source_text: str = ""


class HoldingsStatement(BaseModel):
    source_name: str = ""
    page_count: int = 0
    declared_portfolio_total: Decimal | None = None
    declared_amc_totals: dict[str, Decimal] = Field(default_factory=dict)
    holdings: list[HoldingRow] = Field(default_factory=list)
    flags: list[Flag] = Field(default_factory=list)
    reviewer_edits: list[str] = Field(default_factory=list)
    status: Status = Status.NEEDS_REVIEW

    @property
    def importable(self) -> bool:
        return self.status in IMPORTABLE

    def errors(self) -> list[Flag]:
        return [f for f in self.flags if f.severity == "error"]


def validate_holdings(stmt: HoldingsStatement, unit_tol: Decimal = UNIT_TOL,
                      val_tol: Decimal = VAL_TOL) -> HoldingsStatement:
    """Verify unit rollforward, NAV valuation, duplicates, and AMC/portfolio totals."""
    if stmt.status == Status.UNSUPPORTED:
        return stmt
    flags: list[Flag] = []
    if not stmt.holdings:
        flags.append(Flag(code="no_holdings", severity="error", message="No holdings rows could be extracted."))

    seen_keys: set[tuple[str, str]] = set()
    amc_sums: dict[str, Decimal] = {}
    total_val = ZERO

    for h in stmt.holdings:
        i = h.idx
        key = (h.folio.strip() or "__demat__", h.isin.strip())
        if h.isin:
            if key in seen_keys:
                flags.append(Flag(
                    code="duplicate_holding", severity="error", row_idx=i,
                    message=f"Duplicate holding entry ({h.folio or 'demat'} / {h.isin}).",
                    evidence={"folio": h.folio, "isin": h.isin},
                ))
            seen_keys.add(key)

        if h.closing_units is None or h.nav is None or h.market_value is None:
            flags.append(Flag(
                code="holding_field_missing", severity="error", row_idx=i,
                message="Missing closing units/quantity, NAV/price, or market value.",
                evidence={"source": h.source_text},
            ))
        else:
            if h.closing_units < 0 or h.nav <= 0 or h.market_value < 0:
                flags.append(Flag(
                    code="negative_holding_value", severity="error", row_idx=i,
                    message="Closing units, NAV/price, or market value has an invalid sign.",
                    evidence={"units": str(h.closing_units), "nav": str(h.nav), "value": str(h.market_value)},
                ))
            implied_val = h.closing_units * h.nav
            diff_val = abs(implied_val - h.market_value)
            if diff_val > val_tol:
                flags.append(Flag(
                    code="valuation_mismatch", severity="error", row_idx=i,
                    message=(f"Units ({h.closing_units}) x NAV/Price ({h.nav}) = {implied_val:.2f}, "
                             f"but printed market value is {h.market_value:.2f} (off by {diff_val:.2f})."),
                    evidence={"implied_value": f"{implied_val:.2f}", "printed_value": f"{h.market_value:.2f}",
                              "diff": f"{diff_val:.2f}", "source": h.source_text},
                ))

        if h.opening_units is not None and h.closing_units is not None:
            expected_units = h.opening_units + h.inflows - h.outflows
            unit_diff = abs(expected_units - h.closing_units)
            if unit_diff > unit_tol:
                flags.append(Flag(
                    code="unit_rollforward_break", severity="error", row_idx=i,
                    message=(f"Opening {h.opening_units} + inflows {h.inflows} - outflows {h.outflows} "
                             f"= {expected_units}, but closing units printed as {h.closing_units}."),
                    evidence={"expected_units": str(expected_units), "closing_units": str(h.closing_units),
                              "diff": str(unit_diff), "source": h.source_text},
                ))

        if h.market_value is not None:
            total_val += h.market_value
            if h.amc:
                amc_sums[h.amc] = amc_sums.get(h.amc, ZERO) + h.market_value

    for amc, declared in stmt.declared_amc_totals.items():
        computed = amc_sums.get(amc, ZERO)
        if abs(computed - declared) > val_tol:
            flags.append(Flag(
                code="amc_total_mismatch", severity="error",
                message=f"{amc} declared total {declared:.2f}, but scheme rows sum to {computed:.2f}.",
                evidence={"amc": amc, "declared": f"{declared:.2f}", "computed": f"{computed:.2f}"},
            ))

    if stmt.declared_portfolio_total is None:
        flags.append(Flag(
            code="unanchored_portfolio", severity="error",
            message="No declared portfolio total found to verify aggregate holdings value.",
        ))
    else:
        port_diff = abs(total_val - stmt.declared_portfolio_total)
        if port_diff > val_tol:
            flags.append(Flag(
                code="portfolio_total_mismatch", severity="error",
                message=(f"Declared portfolio total is {stmt.declared_portfolio_total:.2f}, "
                         f"but extracted holdings sum to {total_val:.2f} (off by {port_diff:.2f})."),
                evidence={"declared": f"{stmt.declared_portfolio_total:.2f}", "computed": f"{total_val:.2f}"},
            ))

    stmt.flags = flags
    if stmt.errors():
        stmt.status = Status.NEEDS_REVIEW
    elif stmt.reviewer_edits:
        stmt.status = Status.READY_REVIEWED
    else:
        stmt.status = Status.READY
    return stmt


def _parse_num_token(tok: str) -> Decimal | None:
    stripped = tok.replace("₹", "").strip()
    if not NUM_TOKEN_RE.match(stripped):
        return None
    int_part = stripped.lstrip("-").split(".")[0]
    if not grouping_is_valid(int_part):
        return None
    return Decimal(stripped.replace(",", ""))


def _merge_bbox(a: tuple[float, float, float, float] | None,
                b: tuple[float, float, float, float] | None) -> tuple[float, float, float, float] | None:
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def extract_holdings_pdf(doc: pymupdf.Document, name: str = "", validate_output: bool = False) -> HoldingsStatement:
    """Extract CAS / Demat holdings rows and section/portfolio totals from a text-layer PDF."""
    pages_words, _ = read_words(doc, drop_oversized=True)
    lines = [ln for words in pages_words for ln in group_lines(words)]

    holdings: list[HoldingRow] = []
    declared_amc: dict[str, Decimal] = {}
    declared_total: Decimal | None = None
    current_amc = ""
    current_folio = ""
    pending: HoldingRow | None = None

    def _flush_pending() -> None:
        nonlocal pending
        if pending is not None:
            holdings.append(pending)
            pending = None

    for ln in lines:
        txt = ln.text.strip()
        low = txt.lower()
        if low.startswith("amc:"):
            _flush_pending()
            current_amc = txt.split(":", 1)[1].strip()
            continue
        m_amc = AMC_TOTAL_RE.search(txt)
        if m_amc and current_amc:
            _flush_pending()
            declared_amc[current_amc] = Decimal(m_amc.group(1).replace(",", ""))
            continue
        m_tot = DECLARED_TOTAL_RE.search(txt)
        if m_tot:
            _flush_pending()
            declared_total = Decimal(m_tot.group(1).replace(",", ""))
            continue
        m_fol = FOLIO_HDR_RE.search(txt)
        if m_fol and not ISIN_RE.search(txt):
            _flush_pending()
            current_folio = m_fol.group(1).strip()
            continue

        # Multi-line CAS continuation line (labeled metrics under an ISIN header)
        if pending is not None and not ISIN_RE.search(txt):
            matched_any = False
            for field, pat in LABELED_NUMS.items():
                m = pat.search(txt)
                if m:
                    val = Decimal(m.group(1).replace(",", ""))
                    setattr(pending, field, val)
                    matched_any = True
            if matched_any:
                pending.bbox = _merge_bbox(pending.bbox, ln.bbox)
                pending.source_text += " | " + txt
                if pending.closing_units is not None and pending.nav is not None and pending.market_value is not None:
                    _flush_pending()
                continue

        m_isin = ISIN_RE.search(txt)
        if not m_isin:
            continue
        _flush_pending()

        isin = m_isin.group(0)
        toks = txt.split()
        folio = toks[0] if toks and FOLIO_RE.match(toks[0]) and toks[0] != isin else current_folio

        nums: list[Decimal] = []
        seen_isin = False
        isin_idx = -1
        for k, tok in enumerate(toks):
            if tok == isin:
                seen_isin = True
                isin_idx = k
                break
        tail_start = len(toks)
        if seen_isin:
            for k in range(len(toks) - 1, isin_idx, -1):
                num = _parse_num_token(toks[k])
                if num is None:
                    break
                nums.insert(0, num)
                tail_start = k
        op = inf = out = cu = nav = mv = None
        if len(nums) >= 6:
            op, inf, out, cu, nav, mv = nums[-6:]
        elif len(nums) >= 3:
            cu, nav, mv = nums[-3:]
            tail_start = len(toks) - 3
        scheme_parts = [t for t in toks[isin_idx + 1:tail_start]] if seen_isin else []

        row = HoldingRow(
            idx=len(holdings),
            page=ln.page,
            amc=current_amc,
            folio=folio,
            scheme=" ".join(scheme_parts).strip(),
            isin=isin,
            opening_units=op,
            inflows=inf if inf is not None else ZERO,
            outflows=out if out is not None else ZERO,
            closing_units=cu,
            nav=nav,
            market_value=mv,
            bbox=ln.bbox,
            source_text=txt,
        )
        if cu is None or nav is None or mv is None:
            pending = row
        else:
            holdings.append(row)

    _flush_pending()
    stmt = HoldingsStatement(
        source_name=name,
        page_count=len(doc),
        declared_portfolio_total=declared_total,
        declared_amc_totals=declared_amc,
        holdings=holdings,
    )
    if validate_output:
        return validate_holdings(stmt)
    return stmt


def apply_holdings_edits(stmt: HoldingsStatement, edited_rows: list[dict],
                         declared_total: Decimal | None = None) -> HoldingsStatement:
    """Re-validate reviewer-corrected holdings rows using the exact same checks."""
    out = stmt.model_copy(deep=True)
    new_rows: list[HoldingRow] = []
    for idx, r in enumerate(edited_rows):
        orig = stmt.holdings[idx] if idx < len(stmt.holdings) else None
        new_rows.append(HoldingRow(
            idx=idx,
            page=orig.page if orig else 1,
            amc=str(r.get("amc", "") or ""),
            folio=str(r.get("folio", "") or ""),
            scheme=str(r.get("scheme", "") or ""),
            isin=str(r.get("isin", "") or ""),
            opening_units=Decimal(str(r["opening_units"]).replace(",", "")) if r.get("opening_units") not in (None, "") else None,
            inflows=Decimal(str(r.get("inflows") or 0).replace(",", "")),
            outflows=Decimal(str(r.get("outflows") or 0).replace(",", "")),
            closing_units=Decimal(str(r["closing_units"]).replace(",", "")) if r.get("closing_units") not in (None, "") else None,
            nav=Decimal(str(r["nav"]).replace(",", "")) if r.get("nav") not in (None, "") else None,
            market_value=Decimal(str(r["market_value"]).replace(",", "")) if r.get("market_value") not in (None, "") else None,
            bbox=orig.bbox if orig else None,
            source_text=orig.source_text if orig else "",
        ))
    out.holdings = new_rows
    if declared_total is not None:
        out.declared_portfolio_total = declared_total
    out.reviewer_edits.append(f"reviewer edited {len(new_rows)} holding row(s)")
    return validate_holdings(out)


def holdings_to_json(stmt: HoldingsStatement) -> str:
    return json.dumps(stmt.model_dump(mode="json"), indent=2, ensure_ascii=False)


def holdings_to_csv(stmt: HoldingsStatement) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["row", "amc", "folio", "isin", "scheme", "closing_units", "nav", "market_value", "flags"])
    by_row: dict[int, list[str]] = {}
    for f in stmt.flags:
        if f.row_idx is not None:
            by_row.setdefault(f.row_idx, []).append(f.code)
    for h in stmt.holdings:
        w.writerow([
            h.idx + 1, csv_safe(h.amc), csv_safe(h.folio), h.isin, csv_safe(h.scheme),
            h.closing_units if h.closing_units is not None else "",
            h.nav if h.nav is not None else "",
            h.market_value if h.market_value is not None else "",
            ";".join(by_row.get(h.idx, [])),
        ])
    return buf.getvalue()


def process_holdings(src: bytes | str | Path, name: str = "", check: bool = True) -> HoldingsStatement:
    """Fail-safe CAS/Demat holdings PDF pipeline. Set check=False only for unchecked baseline benchmarking."""
    name = name or (Path(src).name if isinstance(src, (str, Path)) else "holdings.pdf")
    try:
        doc = open_pdf(src)
    except UnsupportedPDF as e:
        return HoldingsStatement(source_name=name, status=Status.UNSUPPORTED,
                                 flags=[Flag(code="unsupported", severity="error", message=str(e))])
    except Exception as e:
        return HoldingsStatement(source_name=name, status=Status.UNSUPPORTED,
                                 flags=[Flag(code="unsupported", severity="error",
                                             message=f"Cannot read this file ({type(e).__name__}); routed to review.")])
    pages = 0
    try:
        pages = len(doc)
        if is_image_only(doc):
            return HoldingsStatement(source_name=name, page_count=pages, status=Status.UNSUPPORTED,
                                     flags=[Flag(code="unsupported", severity="error",
                                                 message="Image-only PDF (no text layer); routed to review.")])
        st = extract_holdings_pdf(doc, name=name, validate_output=check)
        if not check:
            st.status = Status.READY
        return st
    except UnsupportedPDF as e:
        return HoldingsStatement(source_name=name, page_count=pages, status=Status.UNSUPPORTED,
                                 flags=[Flag(code="unsupported", severity="error", message=str(e))])
    except Exception as e:
        return HoldingsStatement(source_name=name, page_count=pages, status=Status.UNSUPPORTED,
                                 flags=[Flag(code="unsupported", severity="error",
                                             message=f"Could not process holdings safely ({type(e).__name__}).")])
    finally:
        doc.close()

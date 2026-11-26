"""A local-LLM statement reader (Ollama, no API key), used as a comparison arm and to test the checking layer
on a model's output. It is NOT part of the product pipeline.

Input: column-aligned page text rebuilt from the PDF text layer (so the model can see which column a number
is in). Output: constrained JSON. Descriptions are not requested (arithmetic cannot verify them and they
dominate generation time), so this arm is scored on dates, amounts, balances, opening and closing only.
"""
from __future__ import annotations

import json
import time
import urllib.request
from decimal import Decimal

from statement_guard.extract import group_lines, read_words, open_pdf
from statement_guard.models import Statement, Status, Txn
from statement_guard.money import parse_amount, parse_date

URL = "http://127.0.0.1:11434/api/chat"
_NULLABLE = {"type": ["string", "null"]}
SCHEMA = {"type": "object", "properties": {
    "opening": _NULLABLE, "closing": _NULLABLE,
    "rows": {"type": "array", "items": {"type": "object", "properties": {
        "date": {"type": "string"}, "debit": _NULLABLE, "credit": _NULLABLE, "balance": _NULLABLE},
        "required": ["date", "debit", "credit", "balance"]}}},
    "required": ["opening", "closing", "rows"]}

PROMPT = """You read one page of an Indian bank statement. The text keeps the page's column alignment.
Return JSON with:
- "opening" / "closing": the opening and closing balance if THIS page prints them, else null.
- "rows": every transaction row on this page, in order. For each: "date" exactly as printed (if the date cell is blank, repeat the previous row's date);
  "debit": money going out, or null; "credit": money coming in, or null; "balance": the running balance printed on that row, or null.
Copy numbers exactly as printed (keep commas). Decide debit or credit from the column the number sits under, or from a Dr/Cr marker.
Do not include opening, closing, total, or carried/brought forward lines as rows. Do not invent rows.

PAGE:
"""


def page_text(lines) -> str:
    out = []
    for ln in lines:
        s = ""
        for w in ln.words:
            col = int(w.x0 / 4.6)
            s += " " * max(1 if s else 0, col - len(s)) + w.text
        out.append(s.rstrip())
    return "\n".join(out)


def ask(model: str, text: str, timeout: int = 900) -> tuple[dict | None, dict]:
    body = {"model": model, "stream": False, "format": SCHEMA, "think": False,
            "options": {"temperature": 0, "seed": 7, "num_ctx": 8192, "num_predict": 3500},
            "messages": [{"role": "user", "content": PROMPT + text}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=timeout))
    meta = {"seconds": round(time.time() - t, 1), "out_tokens": r.get("eval_count"), "prompt_tokens": r.get("prompt_eval_count")}
    try:
        return json.loads(r["message"]["content"]), meta
    except (json.JSONDecodeError, KeyError):
        meta["bad_json"] = True
        return None, meta


def _money(v) -> Decimal | None:
    if v is None or str(v).strip().lower() in ("", "null", "none", "-"):
        return None
    a = parse_amount(str(v))
    if a is None:
        return None
    return -a.value if (a.negative or a.suffix == "Dr") else a.value


def to_statement(page_outputs: list[dict | None], name: str, pages: int) -> Statement:
    """Convert model output to the same Statement model the deterministic pipeline produces."""
    rows: list[Txn] = []
    opening = closing = None
    for pno, out in enumerate(page_outputs, start=1):
        if not out:
            continue
        opening = opening if opening is not None else _money(out.get("opening"))
        c = _money(out.get("closing"))
        closing = c if c is not None else closing
        for r in out.get("rows", []):
            deb, cred, bal = _money(r.get("debit")), _money(r.get("credit")), _money(r.get("balance"))
            raw = {"balance": str(r.get("balance"))} if r.get("balance") else {}
            rows.append(Txn(idx=len(rows), page=pno, date=parse_date(str(r.get("date", ""))), description="",
                            debit=abs(deb) if deb is not None else None, credit=abs(cred) if cred is not None else None,
                            balance=bal, raw=raw, source_text=json.dumps(r)))
    return Statement(source_name=name, page_count=pages, opening=opening, closing=closing, txns=rows,
                     status=Status.NEEDS_REVIEW, mode="llm")


def read_statement(pdf: bytes, model: str, name: str = "") -> tuple[Statement, list[dict]]:
    doc = open_pdf(pdf)
    words, _ = read_words(doc, drop_oversized=False)
    outputs, metas = [], []
    for page_words in words:
        out, meta = ask(model, page_text(group_lines(page_words)))
        outputs.append(out)
        metas.append({**meta, "output": out})
    return to_statement(outputs, name, len(doc)), metas

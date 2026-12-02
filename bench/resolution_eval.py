"""Compare the previous review card (commit d2a35c5) with guided resolution, on the same files.
Plan and definitions: challenge/RESOLUTION_SPEC.md.

    python -m bench.resolution_eval --set reserved    # generated in memory; run only on frozen code
    python -m bench.resolution_eval --set holdout     # informed development, so not an independent test

Simulated users act only through the cards on the review screen (never the table editor). "Bank record" is the
generator's original ledger, written before any PDF is drawn. These are scripted policies, not people.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from statement_guard.models import Statement
from statement_guard.pipeline import process
from statement_guard.resolve import (AMOUNT, BALANCE, DUPLICATE, MISSING, apply_amount, apply_balance,
                                     apply_missing_row, apply_remove, explain, read_break)
from statement_guard.review import apply_table_edits, table_rows

from .generator import LAYOUTS, Fixture, make_fixture
from .metrics import score_doc
from .run_eval import load

D = Decimal
ROOT = Path(__file__).resolve().parent.parent
RESERVED = (["clean"] * 3 + ["ocr_noise"] * 2 + ["src_missing_row"] * 3 + ["src_dup_row"] * 2 + ["src_amount_tamper"] * 3)
CARD_ORDER = ["balance_break", "date_outside_period", "date_order", "unparsed_number", "direction_unknown",
              "amount_missing", "layout_bleed"]          # same order as the app
MAX_STEPS = 12
USERS = ("hurried", "informed", "typo", "wrong_explanation")


def reserved_set() -> list[Fixture]:
    """Seeds 900000 + 100*layout_index (A=0 ... H=7) + k."""
    return [make_fixture(lay, 900000 + 100 * i + k, cat)
            for i, lay in enumerate(sorted(LAYOUTS)) for k, cat in enumerate(RESERVED)]


# ----------------------------------------------------------------------------- the bank record
def _dec(x):
    return None if x is None else D(x)


def key(t) -> tuple:
    return (t.date.isoformat() if t.date else None, t.debit, t.credit)


def rkey(r: dict) -> tuple:
    return (r["date"], _dec(r["debit"]), _dec(r["credit"]))


def correct(stmt: Statement, truth: dict) -> bool:
    rows = truth["original_rows"]
    return len(stmt.txns) == len(rows) and all(key(t) == rkey(r) for t, r in zip(stmt.txns, rows))


def side(r: dict) -> str:
    return "debit" if r["debit"] is not None else "credit"


def first_problem(stmt: Statement):
    for code in CARD_ORDER:
        hits = [f for f in stmt.errors() if f.code == code and f.row_idx is not None]
        if hits:
            return min(hits, key=lambda f: f.row_idx)
    return next((f for f in stmt.errors() if f.row_idx is not None), None)


# ----------------------------------------------------------------------------- one card interaction
def date_card(stmt, flag, truth, user):
    """Identical in both versions: type the date from the record. A user without a record does nothing."""
    rows, i = truth["original_rows"], flag.row_idx
    if user == "hurried" or i >= len(rows) or key(stmt.txns[i])[1:] != rkey(rows[i])[1:]:
        return None
    table = table_rows(stmt)
    table[i]["date"] = date.fromisoformat(rows[i]["date"])
    return apply_table_edits(stmt, table)


def previous_card(stmt, flag, truth, user):
    """d2a35c5: one button, 'set this line to the amount the balances imply'."""
    imp = flag.evidence.get("balances_imply")
    if flag.code != "balance_break" or not imp or D(imp["amount"]) == 0:
        return None
    rows, i = truth["original_rows"], flag.row_idx
    d, a = imp["direction"], D(imp["amount"])
    if user in ("informed", "typo"):          # clicks only if the suggestion matches the record
        if i >= len(rows) or (d, a) != (side(rows[i]), D(rows[i][side(rows[i])])) or key(stmt.txns[i])[0] != rows[i]["date"]:
            return None
    return apply_amount(stmt, i, d, a)


def guided_card(stmt, flag, truth, user):
    """Current: choose one of the listed explanations and type the values."""
    if user == "hurried":                     # nothing can be applied without choosing and typing
        return None
    options = {e.kind: e for e in explain(stmt, flag)}
    rows, i = truth["original_rows"], flag.row_idx
    if not options or i >= len(rows):
        return None
    t, here = stmt.txns[i], rows[i]
    missing = key(t) != rkey(here) and i + 1 < len(rows) and key(t) == rkey(rows[i + 1])
    repeated = i > 0 and key(t) == rkey(rows[i - 1]) and key(stmt.txns[i - 1]) == rkey(rows[i - 1])

    if user == "wrong_explanation" and missing and AMOUNT in options:
        e = options[AMOUNT]
        return apply_amount(stmt, i, e.direction, e.amount)
    slip = D(10) if user == "typo" else D(0)  # one digit wrong in the tens place
    if repeated and DUPLICATE in options:
        return apply_remove(stmt, i)
    if missing:
        if MISSING not in options:
            return None
        return apply_missing_row(stmt, i, date.fromisoformat(here["date"]), here["description"], side(here),
                                 D(here[side(here)]) + slip)
    if key(t) == rkey(here):                  # the transaction is right, so the printed balance must be wrong
        if BALANCE not in options or t.balance == D(here["balance"]):
            return None
        return apply_balance(stmt, i, D(here["balance"]) + slip)
    if AMOUNT in options and key(t)[0] == here["date"]:
        return apply_amount(stmt, i, side(here), D(here[side(here)]) + slip)
    return None


def anchor_step(stmt, truth, user):
    """Identical in both versions: type opening and closing balance from the record."""
    if user == "hurried" or not any(f.code == "unanchored" for f in stmt.errors()):
        return None
    op, cl = D(truth["opening"]), D(truth["closing"])
    if (stmt.opening, stmt.closing) == (op, cl):
        return None
    return apply_table_edits(stmt, table_rows(stmt), opening=op, closing=cl)


def resolve(stmt: Statement, truth: dict, card, user: str) -> tuple[Statement, int]:
    steps = 0
    while not stmt.importable and stmt.status.value != "UNSUPPORTED" and steps < MAX_STEPS:
        flag = first_problem(stmt)
        if flag is None:
            new = anchor_step(stmt, truth, user)
        elif flag.code == "balance_break" and read_break(stmt, flag):
            new = card(stmt, flag, truth, user)
        elif flag.code in ("date_outside_period", "date_order"):
            new = date_card(stmt, flag, truth, user)
        else:
            new = None
        if new is None:
            break
        stmt, steps = new, steps + 1
    return stmt, steps


def outcome(stmt: Statement, truth: dict) -> str:
    if not stmt.importable:
        return "held"
    return "ready_correct" if correct(stmt, truth) else "ready_wrong"


# ----------------------------------------------------------------------------- run
def evaluate(items: list[tuple[str, bytes, dict]]) -> dict:
    cases = []
    pipelines = {m: [] for m in ("full", "full_fixed")}
    for name, pdf, truth in items:
        for mode, scores in pipelines.items():
            sc = score_doc(truth, process(pdf, mode=mode, name=name))
            scores.append(sc)
        st = process(pdf, mode="full_fixed", name=name)
        case = {"name": name, "category": truth["category"], "layout": truth["layout"], "status_as_read": st.status.value,
                "held_as_read": not st.importable, "results": {}}
        flag = first_problem(st)
        case["balance_break"] = bool(flag and flag.code == "balance_break")   # what this change is about
        defect = truth.get("source_defect")
        if defect and flag:
            case["card_row"], case["defect_row"] = flag.row_idx, defect["row"]
            # a duplicate shows up on the copy, one row below the original
            expect = defect["row"] + 1 if defect["type"] == "duplicate_row" else defect["row"]
            case["card_on_defect_row"] = flag.row_idx == expect
        for version, card in (("previous", previous_card), ("guided", guided_card)):
            for user in USERS:
                final, steps = resolve(st, truth, card, user)
                case["results"][f"{version}/{user}"] = {"outcome": outcome(final, truth), "steps": steps}
        cases.append(case)

    held = [c for c in cases if c["status_as_read"] == "NEEDS_REVIEW"]
    broken = [c for c in held if c["balance_break"]]
    groups = {"balance_break": broken, "other_held": [c for c in held if not c["balance_break"]]}
    groups |= {f"balance_break:{cat}": [c for c in broken if c["category"] == cat]
               for cat in sorted({c["category"] for c in broken})}
    table = {k: {g: dict(Counter(c["results"][k]["outcome"] for c in cs)) for g, cs in groups.items()}
             for k in cases[0]["results"]}
    extraction = {}
    for mode, ss in pipelines.items():
        wrong = [s for s in ss if s["positive"]]
        good = [s for s in ss if not s["positive"]]
        rows = sum(s["n_truth"] for s in ss)
        extraction[mode] = {
            "docs": len(ss),
            "wrong_or_defective": len(wrong), "of_those_marked_ready": sum(s["accepted"] for s in wrong),
            "good": len(good), "of_those_held": sum(s["flagged"] for s in good),
            "fields": {f: [sum(s["fields"][f] for s in ss), rows] for f in ("date", "amount")},
        }
    located = [c for c in cases if "card_on_defect_row" in c]
    return {
        "files": len(cases), "needs_review": len(held), "held_with_balance_break": len(broken),
        "unsupported": sum(c["status_as_read"] == "UNSUPPORTED" for c in cases),
        "ready_as_read": sum(not c["held_as_read"] for c in cases),
        "ready_as_read_wrong": [c["name"] for c in cases if not c["held_as_read"]
                                and c["results"]["guided/hurried"]["outcome"] == "ready_wrong"],
        "card_on_defect_row": [sum(c["card_on_defect_row"] for c in located), len(located)],
        "outcomes": table, "extraction": extraction, "cases": cases,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["reserved", "holdout", "dev"], default="reserved")
    a = ap.parse_args()
    if a.set == "reserved":
        items = [(fx.name, fx.pdf, fx.truth) for fx in reserved_set()]
    else:
        items = [(p.stem, p.read_bytes(), truth) for p, truth in load(a.set)]
    res = {"set": a.set, **evaluate(items)}
    out = ROOT / "results" / f"resolution_{a.set}.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{a.set}: {res['files']} files, {res['needs_review']} held for review, {res['unsupported']} unsupported, "
          f"{res['ready_as_read']} ready as read ({len(res['ready_as_read_wrong'])} of them wrong)")
    print("card points at the defective row:", "{}/{}".format(*res["card_on_defect_row"]))
    for group in ("balance_break", "other_held"):
        n = res["held_with_balance_break"] if group == "balance_break" else res["needs_review"] - res["held_with_balance_break"]
        print()
        print(f"{group}: {n} held files")
        print(f"{'version / simulated user':32s} {'ready+correct':>13s} {'ready+WRONG':>12s} {'held':>6s}")
        for k, v in res["outcomes"].items():
            c = v[group]
            print(f"{k:32s} {c.get('ready_correct', 0):13d} {c.get('ready_wrong', 0):12d} {c.get('held', 0):6d}")
    for cat, c in sorted((g, v) for g, v in res["outcomes"]["previous/hurried"].items() if ":" in g):
        print(cat, {k.replace("/", " "): res["outcomes"][k][cat] for k in
                    ("previous/hurried", "previous/informed", "guided/informed", "guided/wrong_explanation")})
    print("extraction:", json.dumps(res["extraction"]))


if __name__ == "__main__":
    main()

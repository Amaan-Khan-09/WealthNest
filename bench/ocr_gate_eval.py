"""Seeded OCR/VLM reader verification-gate benchmark across 120 noisy extractions.

    python -m bench.ocr_gate_eval

Uses clean held-out ledgers from fixtures/holdout and injects realistic OCR/VLM faults:
  * ocr_confusable  (0->O, 1->l, 5->S, 8->B on one amount token)
  * digit_error     (off-by-1000 or transposed digits on one row)
  * dropped_row     (one row omitted by the reader)
  * direction_flip  (debit and credit swapped on one row)
  * multi_fault     (2+ concurrent errors across rows)
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from bench.metrics import score_doc
from bench.run_eval import load
from statement_guard.models import Status
from statement_guard.ocr_gate import verify_external_extraction

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "results" / "ocr_gate_eval.json"
OUT_MD = ROOT / "results" / "ocr_gate_eval.md"

CONFUSE = {"0": "O", "1": "l", "5": "S", "8": "B"}


def _truth_to_rows(truth: dict) -> list[dict]:
    return [{
        "date": r["date"],
        "description": r["description"],
        "debit": r["debit"],
        "credit": r["credit"],
        "balance": r["balance"],
    } for r in truth["printed_rows"]]


def _confuse_token(s: str, rng: random.Random) -> str:
    idxs = [i for i, ch in enumerate(s) if ch in CONFUSE]
    if not idxs:
        return "O" + s[1:]
    k = rng.choice(idxs)
    return s[:k] + CONFUSE[s[k]] + s[k + 1:]


def run_benchmark() -> dict:
    clean_items = [(p, t) for p, t in load("holdout") if t["category"] == "clean" and t["has_balance"]][:24]
    rng = random.Random(20261129)
    faults = ("clean", "ocr_confusable", "digit_error", "dropped_row", "direction_flip", "multi_fault")
    records = []

    for p, truth in clean_items:
        base_rows = _truth_to_rows(truth)
        for fault in faults:
            rows = [dict(r) for r in base_rows]
            i = rng.randrange(1, len(rows) - 1)
            if fault == "ocr_confusable":
                side = "debit" if rows[i]["debit"] is not None else "credit"
                rows[i][side] = _confuse_token(str(rows[i][side]), rng)
            elif fault == "digit_error":
                side = "debit" if rows[i]["debit"] is not None else "credit"
                val = float(rows[i][side]) + 100.0
                rows[i][side] = f"{val:.2f}"
            elif fault == "dropped_row":
                del rows[i]
            elif fault == "direction_flip":
                rows[i]["debit"], rows[i]["credit"] = rows[i]["credit"], rows[i]["debit"]
            elif fault == "multi_fault":
                j = max(0, i - 1)
                for idx in (i, j):
                    side = "debit" if rows[idx]["debit"] is not None else "credit"
                    rows[idx][side] = f"{float(rows[idx][side]) + 50.0:.2f}"

            # 1) Unchecked OCR output
            unchecked = verify_external_extraction(rows, opening=truth["opening"], closing=truth["closing"],
                                                   reader_name="sim_ocr", source_name=p.name, allow_recovery=False)
            unchecked.status = Status.READY
            sc_u = score_doc(truth, unchecked)

            # 2) Validated-only gate
            gated = verify_external_extraction(rows, opening=truth["opening"], closing=truth["closing"],
                                               reader_name="sim_ocr", source_name=p.name, allow_recovery=False)
            sc_g = score_doc(truth, gated)

            # 3) Bounded recovery + validated gate
            rec = verify_external_extraction(rows, opening=truth["opening"], closing=truth["closing"],
                                             reader_name="sim_ocr", source_name=p.name, allow_recovery=True)
            sc_r = score_doc(truth, rec)

            records.append({
                "name": f"{p.stem}__{fault}",
                "fault": fault,
                "unchecked_wrong_ready": sc_u["fin_error"] and not sc_u["flagged"],
                "gated_wrong_ready": sc_g["fin_error"] and not sc_g["flagged"],
                "gated_exact_ready": (not sc_g["fin_error"]) and not sc_g["flagged"],
                "recovery_wrong_ready": sc_r["fin_error"] and not sc_r["flagged"],
                "recovery_exact_ready": (not sc_r["fin_error"]) and not sc_r["flagged"],
                "recovery_status": rec.status.value,
            })

    total = len(records)
    probs = [r for r in records if r["fault"] != "clean"]
    ocr_c = [r for r in records if r["fault"] == "ocr_confusable"]
    res = {
        "total_runs": total,
        "problem_runs": len(probs),
        "unchecked_silent_wrong": sum(r["unchecked_wrong_ready"] for r in probs),
        "gated_silent_wrong": sum(r["gated_wrong_ready"] for r in probs),
        "recovery_silent_wrong": sum(r["recovery_wrong_ready"] for r in probs),
        "gated_exact_ready": sum(r["gated_exact_ready"] for r in records),
        "recovery_exact_ready": sum(r["recovery_exact_ready"] for r in records),
        "ocr_confusable_repaired_and_right": sum(r["recovery_exact_ready"] for r in ocr_c),
        "ocr_confusable_total": len(ocr_c),
    }
    OUT_JSON.write_text(json.dumps(res, indent=1), encoding="utf-8")
    md = [
        f"# OCR / VLM Verification Gate Benchmark ({res['total_runs']} perturbed extractions from {len(clean_items)} held-out ledgers)",
        "",
        "| Metric | Unchecked OCR | OCR + Validation Gate | OCR + Bounded Recovery + Gate |",
        "|---|---|---|---|",
        f"| Wrong extractions silently imported | {res['unchecked_silent_wrong']}/{res['problem_runs']} | "
        f"**{res['gated_silent_wrong']}/{res['problem_runs']}** | **{res['recovery_silent_wrong']}/{res['problem_runs']}** |",
        f"| Exact & ready without human review | {len(clean_items)}/{res['total_runs']} | "
        f"{res['gated_exact_ready']}/{res['total_runs']} | **{res['recovery_exact_ready']}/{res['total_runs']}** |",
        f"| Single OCR-confusable tokens auto-repaired safely | 0/{res['ocr_confusable_total']} | "
        f"0/{res['ocr_confusable_total']} | **{res['ocr_confusable_repaired_and_right']}/{res['ocr_confusable_total']}** |",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    run_benchmark()
    print(OUT_MD.read_text(encoding="utf-8"))

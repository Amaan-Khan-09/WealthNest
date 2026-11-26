"""Run the local-LLM comparison arm on the pre-registered held-out subset (see PROTOCOL.md). Resumable.

    python -m llm.run_llm --model qwen3:4b            # needs a local Ollama server; takes over an hour on a CPU
    python -m llm.run_llm --model qwen3:4b --score    # re-score the saved raw outputs without calling the model
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from bench.metrics import score_doc, wilson
from bench.run_eval import load
from statement_guard.models import Status
from statement_guard.pipeline import process
from statement_guard.validate import validate

from .extract_llm import PROMPT, SCHEMA, read_statement, to_statement

ROOT = Path(__file__).resolve().parent.parent
LAYOUTS = ("A", "C", "E", "F", "G", "H")
CATEGORIES = ("clean", "wide_amounts")


def subset() -> list:
    """The lowest-seed held-out fixture for every layout x category cell."""
    items = load("holdout")
    out = []
    for cat in CATEGORIES:           # all clean files first, so an interrupted run still covers every layout
        for layout in LAYOUTS:
            cell = sorted((p for p, t in items if t["layout"] == layout and t["category"] == cat),
                          key=lambda p: int(p.stem.rsplit("_", 1)[1]))
            if cell:
                out.append(cell[0])
    return out


def raw_path(model: str, name: str) -> Path:
    return ROOT / "results" / "llm_raw" / model.replace(":", "_") / f"{name}.json"


def run(model: str) -> None:
    for pdf in subset():
        out = raw_path(model, pdf.stem)
        if out.exists():
            continue
        st, metas = read_statement(pdf.read_bytes(), model, pdf.stem)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"model": model, "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(),
                                   "pages": metas}, indent=1), encoding="utf-8")
        print(pdf.stem, len(st.txns), "rows", sum(m["seconds"] for m in metas), "s", flush=True)


def score(model: str) -> dict:
    cases = []
    for pdf in subset():
        out = raw_path(model, pdf.stem)
        if not out.exists():
            continue
        truth = json.loads(pdf.with_suffix(".truth.json").read_text(encoding="utf-8"))
        saved = json.loads(out.read_text(encoding="utf-8"))
        st = to_statement([m.get("output") for m in saved["pages"]], pdf.stem, len(saved["pages"]))
        alone = st.model_copy(deep=True)
        alone.status = Status.READY
        checked = validate(st.model_copy(deep=True))
        a, c = score_doc(truth, alone), score_doc(truth, checked)
        ours = score_doc(truth, process(pdf.read_bytes(), mode="full"))
        cases.append({"name": pdf.stem, "rows": a["n_truth"], "llm_rows": a["n_extracted"], "llm_missed": a["missed"],
                      "llm_extra": a["extra"], "llm_fields": a["fields"], "llm_correct": not a["fin_error"],
                      "checked_status": c["status"], "checked_held": c["flagged"], "checked_codes": c["flag_codes"],
                      "ours_correct": not ours["fin_error"], "ours_held": ours["flagged"],
                      "llm_seconds": sum(m["seconds"] for m in saved["pages"]), "ours_ms": ours["runtime_ms"]})
    n = len(cases)
    wrong = [c for c in cases if not c["llm_correct"]]
    good = [c for c in cases if c["llm_correct"]]
    rows = sum(c["rows"] for c in cases)
    res = {"model": model, "n": n, "planned": len(subset()), "rows": rows,
           "llm_docs_correct": len(good), "llm_wrong": len(wrong),
           "llm_wrong_held_by_checks": sum(c["checked_held"] for c in wrong),
           "llm_wrong_passed_checks": [c["name"] for c in wrong if not c["checked_held"]],
           "llm_correct_held_by_checks": sum(c["checked_held"] for c in good),
           # held by a check that looks at the rows/totals, not merely because the layout prints no opening/closing
           "llm_wrong_held_by_a_number_check": sum(bool(set(c["checked_codes"]) - {"unanchored"}) for c in wrong),
           "llm_amount_rows_correct": sum(c["llm_fields"]["amount"] for c in cases),
           "llm_date_rows_correct": sum(c["llm_fields"]["date"] for c in cases),
           "llm_rows_missed": sum(c["llm_missed"] for c in cases), "llm_rows_extra": sum(c["llm_extra"] for c in cases),
           "ours_docs_correct": sum(c["ours_correct"] for c in cases), "ours_held": sum(c["ours_held"] for c in cases),
           "llm_seconds_median": sorted(c["llm_seconds"] for c in cases)[n // 2] if n else None,
           "ours_ms_median": sorted(c["ours_ms"] for c in cases)[n // 2] if n else None,
           "ci95_llm_docs_correct": wilson(len(good), n), "cases": cases}
    (ROOT / "results" / f"llm_{model.replace(':', '_')}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen3:4b")
    ap.add_argument("--score", action="store_true", help="only score saved outputs")
    a = ap.parse_args()
    if not a.score:
        run(a.model)
    r = score(a.model)
    print(json.dumps({k: v for k, v in r.items() if k != "cases"}, indent=1))


if __name__ == "__main__":
    main()

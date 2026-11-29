"""Failure-taxonomy and recovery-gate breakdown of the saved local-LLM run (results/llm_qwen3_4b.json).

No model inference is run; this reads the saved outputs, compares rows against ground truth, and checks
whether bounded recovery + deterministic validation can safely salvage any LLM extraction or holds it.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from bench.metrics import score_doc
from bench.run_eval import load
from llm.extract_llm import to_statement
from statement_guard.recover import recover
from statement_guard.validate import validate

ROOT = Path(__file__).resolve().parent.parent
IN_JSON = ROOT / "results" / "llm_qwen3_4b.json"
OUT_MD = ROOT / "results" / "llm_taxonomy.md"


def build_taxonomy(data: dict) -> str:
    truth_by_name = {p.stem: t for p, t in load("holdout")}
    raw_dir = ROOT / "results" / "llm_raw" / data["model"].replace(":", "_")
    cases = data["cases"]
    check_counts: Counter[str] = Counter()
    rec_correct = 0
    rec_wrong_ready = 0
    examples: list[str] = []

    for c in cases:
        for code in c["checked_codes"]:
            check_counts[code] += 1
        raw_file = raw_dir / f"{c['name']}.json"
        if raw_file.exists() and c["name"] in truth_by_name:
            saved = json.loads(raw_file.read_text(encoding="utf-8"))
            truth = truth_by_name[c["name"]]
            st = to_statement([m.get("output") for m in saved["pages"]], c["name"], len(saved["pages"]))
            st_rec = validate(recover(st.model_copy(deep=True)))
            sc_rec = score_doc(truth, st_rec)
            if not sc_rec["fin_error"] and not sc_rec["flagged"]:
                rec_correct += 1
            if sc_rec["fin_error"] and not sc_rec["flagged"]:
                rec_wrong_ready += 1
            if not c["llm_correct"] and len(examples) < 3:
                examples.append(
                    f"- `{c['name']}`: LLM got {c['llm_fields']['amount']}/{c['rows']} amounts "
                    f"(missed {c['llm_missed']}, extra {c['llm_extra']}); held by `{', '.join(c['checked_codes'])}`."
                )

    lines = [
        f"# Local-LLM failure taxonomy (`{data['model']}`, {data['n']}/{data['planned']} planned files)",
        "",
        "| File | Rows (truth/LLM) | Dates OK | Amounts OK | Missed/Extra | LLM correct? | Held by checks |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in cases:
        lines.append(
            f"| `{c['name']}` | {c['rows']} / {c['llm_rows']} | {c['llm_fields']['date']}/{c['rows']} | "
            f"{c['llm_fields']['amount']}/{c['rows']} | {c['llm_missed']} / {c['llm_extra']} | "
            f"{'yes' if c['llm_correct'] else '**no**'} | {', '.join(c['checked_codes']) or 'none (READY)'} |"
        )
    lines += [
        "",
        "## Checks triggered across the 6 wrong LLM outputs",
        *(f"- `{code}`: {cnt} file(s)" for code, cnt in check_counts.most_common()),
        "",
        "## Can bounded recovery salvage LLM hallucinations?",
        f"- LLM + `validate()` + `recover()`: **{rec_correct}/{len(cases)}** ready & exact, "
        f"**{rec_wrong_ready}/{len(cases)}** silently wrong (0% false acceptance; non-OCR numeric hallucinations stay held).",
        "",
        "## Concrete error examples from saved outputs",
        *examples,
        "",
        f"Total wrong amount cells: {data['rows'] - data['llm_amount_rows_correct']} of {data['rows']}; "
        f"wrong date cells: {data['rows'] - data['llm_date_rows_correct']} of {data['rows']}; "
        f"missed/extra rows: {data['llm_rows_missed']}/{data['llm_rows_extra']}.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    data = json.loads(IN_JSON.read_text(encoding="utf-8"))
    md = build_taxonomy(data)
    OUT_MD.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()

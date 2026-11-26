"""Supplemental challenge set (see SPEC.md, written before this ran). Separate from the locked benchmark.

    python -m challenge.run --label before     # writes results/challenge_<label>.json
"""
from __future__ import annotations

import argparse
import calendar
import json
import random
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pymupdf

from bench.generator import LAYOUTS, Row, build_ledger, render_pdf
from bench.metrics import wilson
from statement_guard.pipeline import process

ROOT = Path(__file__).resolve().parent.parent
LAYOUT_IDS = ("A", "B", "C")
PER_LAYOUT = 5
EXPECT = {"D1": "review", "D2": "review", "D3": "review", "D4": "review", "D5": "limit", "D6": "review",
          "S1": "review", "S2": "review", "S3": "review", "S4": "limit", "C1": "ready", "C2": "ready"}
TITLES = {
    "D1": "first row dated before the statement period", "D2": "last row dated after the statement period",
    "D3": "year typo on the first row", "D4": "row out of date order (inside period)",
    "D5": "wrong date, in order and inside period", "D6": "day/month swapped on one row",
    "S1": "two accounts' statements merged", "S2": "last page missing", "S3": "pages swapped",
    "S4": "narration altered", "C1": "unaltered statement", "C2": "unaltered, period wider than rows",
}


def _ledger(seed: int, min_rows: int = 18):
    rng = random.Random(seed)
    n = rng.randint(max(18, min_rows), 64)
    opening, rows = build_ledger(rng, n, wide=False, overdraft=False)
    return rng, opening, rows


def _copy(rows):
    return [Row(r.date, r.desc, r.ref, r.debit, r.credit, r.balance) for r in rows]


def _pdf(layout, opening, rows, seed, period, account="4321"):
    td = sum((r.debit or Decimal(0) for r in rows), Decimal(0))
    tc = sum((r.credit or Decimal(0) for r in rows), Decimal(0))
    return render_pdf(LAYOUTS[layout], opening, rows[-1].balance, rows, td, tc, "clean", seed, period=period,
                      account=account)


def make_case(case: str, layout: str, seed: int) -> bytes | None:
    """Return the PDF for one case, or None if this seed cannot express it (the caller tries the next seed)."""
    rng, opening, rows = _ledger(seed, 45 if case in ("S2", "S3") else 18)
    period = (rows[0].date, rows[-1].date)
    out = _copy(rows)
    if case == "D1":
        out[0].date = period[0] - timedelta(days=rng.randint(1, 20))
    elif case == "D2":
        out[-1].date = period[1] + timedelta(days=rng.randint(1, 20))
    elif case == "D3":
        d = out[0].date
        out[0].date = d.replace(year=d.year - 1, day=min(d.day, 28))
    elif case == "D4":
        ks = [k for k in range(2, len(out) - 1) if (out[k - 1].date - period[0]).days >= 2]
        if not ks:
            return None
        k = rng.choice(ks)
        out[k].date = out[k - 1].date - timedelta(days=rng.randint(1, (out[k - 1].date - period[0]).days))
    elif case == "D5":
        ks = [k for k in range(1, len(out) - 1) if (out[k + 1].date - out[k - 1].date).days >= 1]
        if not ks:
            return None
        k = rng.choice(ks)
        choices = [out[k - 1].date + timedelta(days=i) for i in range((out[k + 1].date - out[k - 1].date).days + 1)]
        choices = [c for c in choices if c != out[k].date]
        out[k].date = rng.choice(choices)
    elif case == "D6":
        ks = [k for k in range(len(out)) if out[k].date.day <= 12 and out[k].date.day != out[k].date.month]
        if not ks:
            return None
        k = rng.choice(ks)
        d = out[k].date
        out[k].date = d.replace(month=d.day, day=d.month)
    elif case == "S4":
        k = rng.randrange(len(out))
        out[k].desc = "UPI/DR/000000000000/SOMEONE ELSE/okpay/UPI"
    elif case == "C2":
        a, b = period
        period = (a.replace(day=1), b.replace(day=calendar.monthrange(b.year, b.month)[1]))
    pdf = _pdf(layout, opening, out, seed, period)
    if case in ("S2", "S3"):
        d = pymupdf.open(stream=pdf, filetype="pdf")
        if len(d) < 2:
            return None
        d.select(list(range(len(d) - 1)) if case == "S2" else [1, 0] + list(range(2, len(d))))
        return d.tobytes()
    if case == "S1":
        _, o2, r2 = _ledger(seed + 500000)
        other = _pdf(layout, o2, r2, seed + 500000, (r2[0].date, r2[-1].date), account="9876")
        d = pymupdf.open(stream=pdf, filetype="pdf")
        d.insert_pdf(pymupdf.open(stream=other, filetype="pdf"))
        return d.tobytes()
    return pdf


def run(modes=("baseline", "validated", "full", "full_fixed")) -> dict:
    out: dict = {"cases": {}, "rows": []}
    for ci, case in enumerate(EXPECT):
        made = []
        for li, layout in enumerate(LAYOUT_IDS):
            seed, got = 70000 + ci * 1000 + li * 100, 0
            while got < PER_LAYOUT:
                pdf = make_case(case, layout, seed)
                if pdf is not None:
                    made.append((layout, seed, pdf))
                    got += 1
                seed += 1
        res = {m: 0 for m in modes}
        for layout, seed, pdf in made:
            for m in modes:
                st = process(pdf, mode=m)
                held = st.status.value in ("NEEDS_REVIEW", "UNSUPPORTED")
                res[m] += held
                out["rows"].append({"case": case, "layout": layout, "seed": seed, "mode": m, "status": st.status.value,
                                    "held": held, "flags": sorted({f.code for f in st.errors()})})
        out["cases"][case] = {"title": TITLES[case], "expect": EXPECT[case], "n": len(made), "held": res}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    res = run()
    (ROOT / "results" / f"challenge_{a.label}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{'case':4s} {'expect':7s} {'n':>3s} " + " ".join(f"{m:>11s}" for m in res["cases"]["C1"]["held"]) + "  title")
    for k, v in res["cases"].items():
        print(f"{k:4s} {v['expect']:7s} {v['n']:3d} " + " ".join(f"{h:>11d}" for h in v["held"].values()) + f"  {v['title']}")
    for kind in ("review", "ready", "limit"):
        ks = [v for v in res["cases"].values() if v["expect"] == kind]
        n = sum(v["n"] for v in ks)
        for m in ks[0]["held"]:
            h = sum(v["held"][m] for v in ks)
            lo, hi = wilson(h, n)
            print(f"  expected-{kind:6s} held by {m:11s}: {h}/{n} [{100 * lo:.0f}-{100 * hi:.0f}%]")


if __name__ == "__main__":
    main()

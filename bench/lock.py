"""Benchmark lock: freeze fixture ground truth, PDF canonical words/coords, harness, and pipeline hashes.

    python -m bench.lock                   # (re)write bench/LOCK.json  -- do this once, BEFORE the holdout run
    python -m bench.lock --verify          # quick check: fixtures match the lock
    python -m bench.lock --strict          # full integrity check: fixtures, PDF words/coords, samples, harness
    python -m bench.lock --freeze-integrity  # record harness/PDF-word integrity block without altering locked fields

Post-lock changes are listed in LOCK.json ("post_lock_changes"). Arm 3 (`full`) runs the locked behaviour
(`fixes=False`); arm 3b (`full_fixed`) includes the post-lock fixes and is reported separately as optimistic.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

import pymupdf

from .make_fixtures import build, digest

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "bench" / "LOCK.json"
CODE_FILES = ["models.py", "money.py", "extract.py", "recover.py", "validate.py", "pipeline.py"]
HARNESS_FILES = ["generator.py", "metrics.py", "run_eval.py", "make_fixtures.py"]


def _sha256_text(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def code_hashes() -> dict[str, str]:
    return {f: _sha256_text(ROOT / "statement_guard" / f) for f in CODE_FILES}


def code_digest() -> str:
    return hashlib.sha256(json.dumps(code_hashes(), sort_keys=True).encode()).hexdigest()


def harness_hashes() -> dict[str, str]:
    return {f: _sha256_text(ROOT / "bench" / f) for f in HARNESS_FILES}


def harness_digest() -> str:
    return hashlib.sha256(json.dumps(harness_hashes(), sort_keys=True).encode()).hexdigest()


def canonical_pdf_words_digest(pdf_paths: list[Path]) -> str:
    """Deterministic digest over every PDF's page count, image count, and word boxes/text."""
    h = hashlib.sha256()
    for p in sorted(pdf_paths, key=lambda x: x.name):
        h.update(p.name.encode("utf-8"))
        doc = pymupdf.open(p)
        try:
            h.update(f":{len(doc)}:".encode("ascii"))
            for pno, page in enumerate(doc, start=1):
                imgs = len(page.get_image_info(xrefs=False))
                words = [
                    (pno, round(w[0], 2), round(w[1], 2), round(w[2], 2), round(w[3], 2), w[4])
                    for w in page.get_text("words")
                ]
                h.update(json.dumps({"p": pno, "imgs": imgs, "words": words}, separators=(",", ":")).encode("utf-8"))
        finally:
            doc.close()
    return h.hexdigest()


def samples_hashes() -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT / "fixtures" / "samples").glob("*.pdf"))}


def integrity_block() -> dict:
    dev_pdfs = sorted((ROOT / "fixtures" / "dev").glob("*.pdf"))
    holdout_pdfs = sorted((ROOT / "fixtures" / "holdout").glob("*.pdf"))
    return {
        "harness_sha256": harness_digest(),
        "harness_files": harness_hashes(),
        "samples_sha256": hashlib.sha256(json.dumps(samples_hashes(), sort_keys=True).encode()).hexdigest(),
        "dev_pdf_words_sha256": canonical_pdf_words_digest(dev_pdfs),
        "holdout_pdf_words_sha256": canonical_pdf_words_digest(holdout_pdfs),
    }


def fixture_digests() -> dict:
    out = {}
    for sp in ("dev", "holdout"):
        fx = build(sp)
        out[sp] = {"n": len(fx), "truth_sha256": digest(fx)}
    return out


def write() -> dict:
    lock = {"locked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "fixtures": fixture_digests(), "code_sha256": code_digest(), "code_files": code_hashes(),
            "integrity": integrity_block()}
    LOCK.write_text(json.dumps(lock, indent=1), encoding="utf-8")
    return lock


def verify(lock: dict | None = None, root: Path | None = None) -> dict:
    lock = lock or json.loads(LOCK.read_text(encoding="utf-8"))
    out = {
        "fixtures_match": lock["fixtures"] == fixture_digests(),
        "code_identical_to_lock": lock["code_sha256"] == code_digest(),
        "post_lock_changes": len(lock.get("post_lock_changes", [])),
        "locked_at_utc": lock["locked_at_utc"],
    }
    if "integrity" in lock:
        cur = integrity_block() if root is None else _integrity_for_root(root)
        want = lock["integrity"]
        out["harness_match"] = want.get("harness_sha256") == cur["harness_sha256"]
        out["samples_match"] = want.get("samples_sha256") == cur["samples_sha256"]
        out["dev_pdf_words_match"] = want.get("dev_pdf_words_sha256") == cur["dev_pdf_words_sha256"]
        out["holdout_pdf_words_match"] = want.get("holdout_pdf_words_sha256") == cur["holdout_pdf_words_sha256"]
        out["strict_ok"] = (
            out["fixtures_match"] and out["harness_match"] and out["samples_match"]
            and out["dev_pdf_words_match"] and out["holdout_pdf_words_match"]
        )
    return out


def _integrity_for_root(root: Path) -> dict:
    h_files = {f: _sha256_text(root / "bench" / f) for f in HARNESS_FILES}
    s_files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted((root / "fixtures" / "samples").glob("*.pdf"))}
    return {
        "harness_sha256": hashlib.sha256(json.dumps(h_files, sort_keys=True).encode()).hexdigest(),
        "harness_files": h_files,
        "samples_sha256": hashlib.sha256(json.dumps(s_files, sort_keys=True).encode()).hexdigest(),
        "dev_pdf_words_sha256": canonical_pdf_words_digest(sorted((root / "fixtures" / "dev").glob("*.pdf"))),
        "holdout_pdf_words_sha256": canonical_pdf_words_digest(sorted((root / "fixtures" / "holdout").glob("*.pdf"))),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--freeze-integrity", action="store_true")
    ap.add_argument("--force", action="store_true", help="overwrite an existing lock (invalidates the holdout)")
    a = ap.parse_args()
    if a.freeze_integrity:
        cur_lock = json.loads(LOCK.read_text(encoding="utf-8"))
        cur_lock["integrity"] = integrity_block()
        LOCK.write_text(json.dumps(cur_lock, indent=1), encoding="utf-8")
        print("integrity frozen:", {k: (v[:12] if isinstance(v, str) else len(v)) for k, v in cur_lock["integrity"].items()})
        raise SystemExit(0)
    if a.verify or a.strict:
        r = verify()
        print(r)
        ok = r.get("strict_ok", False) if a.strict else r["fixtures_match"]
        raise SystemExit(0 if ok else 1)
    if LOCK.exists() and not a.force:
        raise SystemExit("LOCK.json already exists; refusing to overwrite (use --force and say so in the results).")
    l = write()
    print("locked:", l["locked_at_utc"], "code", l["code_sha256"][:12], {k: v["n"] for k, v in l["fixtures"].items()})

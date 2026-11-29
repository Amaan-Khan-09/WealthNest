"""Tests proving strict benchmark lock verification catches fixture PDF or evaluator tampering."""
from __future__ import annotations

import shutil
from pathlib import Path

from bench.lock import verify

ROOT = Path(__file__).resolve().parent.parent


def test_strict_lock_passes_on_clean_repo():
    res = verify()
    assert res["fixtures_match"]
    assert res["strict_ok"]
    assert res["harness_match"]
    assert res["samples_match"]
    assert res["dev_pdf_words_match"]
    assert res["holdout_pdf_words_match"]


def test_strict_lock_fails_when_harness_or_pdf_is_modified(tmp_path: Path):
    # Copy bench/ and fixtures/ into temp root
    for sub in ("bench", "fixtures/dev", "fixtures/holdout", "fixtures/samples"):
        shutil.copytree(ROOT / sub, tmp_path / sub)

    assert verify(root=tmp_path)["strict_ok"]

    # 1. Tamper with scorer (metrics.py)
    m = tmp_path / "bench" / "metrics.py"
    m.write_text(m.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
    res_harness = verify(root=tmp_path)
    assert not res_harness["harness_match"]
    assert not res_harness["strict_ok"]

    # Restore metrics.py, then tamper with one sample PDF
    shutil.copy2(ROOT / "bench" / "metrics.py", m)
    s = sorted((tmp_path / "fixtures" / "samples").glob("*.pdf"))[0]
    s.write_bytes(s.read_bytes() + b"\n%tampered")
    res_sample = verify(root=tmp_path)
    assert not res_sample["samples_match"]
    assert not res_sample["strict_ok"]

    # Restore sample PDF, then delete one holdout PDF
    shutil.copy2(ROOT / "fixtures" / "samples" / s.name, s)
    h = sorted((tmp_path / "fixtures" / "holdout").glob("*.pdf"))[0]
    h.unlink()
    res_pdf = verify(root=tmp_path)
    assert not res_pdf["holdout_pdf_words_match"]
    assert not res_pdf["strict_ok"]

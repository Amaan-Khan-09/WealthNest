"""Demo samples chosen on purpose to illustrate a behaviour. They use seeds that appear in no benchmark split and
are not benchmark results.

  3  a printed statement with a salary credit missing: two different explanations make it add up
  6  a correct statement that a straightforward parser reads plausibly but wrongly

    python -m bench.make_demo_samples
"""
from __future__ import annotations

from pathlib import Path

from .generator import make_fixture

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = {"3_missing_row_caught.pdf": ("A", 120217, "src_missing_row"),
           "6_plausible_but_wrong.pdf": ("E", 12001, "clean")}


def build(name: str):
    layout, seed, category = SAMPLES[name]
    return make_fixture(layout, seed, category)


if __name__ == "__main__":
    for name in SAMPLES:
        (ROOT / "fixtures" / "samples" / name).write_bytes(build(name).pdf)
        print("wrote fixtures/samples/" + name, SAMPLES[name])

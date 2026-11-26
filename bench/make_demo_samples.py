"""Demo sample 6: a correct, unaltered statement (layout E, a seed used in no benchmark split) that a straightforward
parser reads plausibly but wrongly. Chosen on purpose to illustrate that failure; it is not a benchmark result.

    python -m bench.make_demo_samples
"""
from __future__ import annotations

from pathlib import Path

from .generator import make_fixture

ROOT = Path(__file__).resolve().parent.parent
SEED = 12001


def build() -> bytes:
    return make_fixture("E", SEED, "clean").pdf


if __name__ == "__main__":
    (ROOT / "fixtures" / "samples" / "6_plausible_but_wrong.pdf").write_bytes(build())
    print("wrote fixtures/samples/6_plausible_but_wrong.pdf (layout E, seed", SEED, ")")

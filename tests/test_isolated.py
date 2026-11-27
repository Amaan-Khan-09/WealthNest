"""The isolated worker returns the same answer as the in-process pipeline, and fails closed."""
import os
import time
from pathlib import Path

from statement_guard.isolated import process_isolated
from statement_guard.models import Status
from statement_guard.pipeline import process

SAMPLES = Path(__file__).resolve().parent.parent / "fixtures" / "samples"


def hang(data, mode, name):
    time.sleep(60)


def die(data, mode, name):
    os._exit(3)


def test_same_result_as_in_process():
    data = (SAMPLES / "3_missing_row_caught.pdf").read_bytes()
    a, b = process(data), process_isolated(data)
    assert (a.status, a.txns, a.flags) == (b.status, b.txns, b.flags)


def test_a_hanging_parser_is_stopped_and_not_ready():
    t0 = time.time()
    st = process_isolated(b"%PDF", timeout_s=3, target="tests.test_isolated:hang")
    assert st.status == Status.UNSUPPORTED and st.flags[0].code == "timeout" and time.time() - t0 < 30


def test_a_crashing_parser_is_contained():
    st = process_isolated(b"%PDF", target="tests.test_isolated:die")
    assert st.status == Status.UNSUPPORTED and st.flags[0].code == "worker_failed" and not st.importable

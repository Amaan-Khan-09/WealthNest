"""The isolated worker returns the same answer as the in-process pipeline, and fails closed."""
import os
import time
from pathlib import Path

from statement_guard.isolated import WarmWorkerPool, process_isolated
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


def test_warm_worker_pool_reuses_process_and_recovers_after_crash_or_hang():
    clean = (SAMPLES / "1_clean_statement.pdf").read_bytes()
    caught = (SAMPLES / "3_missing_row_caught.pdf").read_bytes()
    with WarmWorkerPool() as pool:
        s1 = pool.process(clean)
        s2 = pool.process(caught)
        assert (s1.status, len(s1.txns)) == (process(clean).status, len(process(clean).txns))
        assert (s2.status, len(s2.txns)) == (process(caught).status, len(process(caught).txns))

    with WarmWorkerPool(target="tests.test_isolated:die") as crash_pool:
        st_crash = crash_pool.process(b"%PDF")
        assert st_crash.status == Status.UNSUPPORTED and st_crash.flags[0].code == "worker_failed"

    with WarmWorkerPool(target="tests.test_isolated:hang") as hang_pool:
        t0 = time.time()
        st_hang = hang_pool.process(b"%PDF", timeout_s=1.5)
        assert st_hang.status == Status.UNSUPPORTED and st_hang.flags[0].code == "timeout" and time.time() - t0 < 15

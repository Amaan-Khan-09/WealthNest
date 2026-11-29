"""Speed and memory on this machine, synthetic files. Timings vary by machine; report them with the machine.

    python -m bench.load_test
"""
from __future__ import annotations

import json
import platform
import random
import statistics
import sys
import time
from decimal import Decimal
from pathlib import Path

from statement_guard.isolated import WarmWorkerPool, process_isolated
from statement_guard.pipeline import process

from .generator import LAYOUTS, build_ledger, render_pdf
from .run_eval import load

ROOT = Path(__file__).resolve().parent.parent


def peak_memory_mb() -> float | None:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "a", "b", "c", "d", "e", "f")]

        c = Counters(cb=ctypes.sizeof(Counters))
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        return c.PeakWorkingSetSize / 2**20 if k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb) else None
    import resource
    v = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return v / (2**20 if sys.platform == "darwin" else 2**10)


def pct(xs: list[float], q: float) -> float:
    return sorted(xs)[min(len(xs) - 1, int(q * len(xs)))]


def long_statement(n_rows: int) -> bytes:
    opening, rows = build_ledger(random.Random(424242), n_rows, wide=False, overdraft=False)
    d = sum((r.debit or Decimal(0) for r in rows), Decimal(0))
    c = sum((r.credit or Decimal(0) for r in rows), Decimal(0))
    return render_pdf(LAYOUTS["A"], opening, rows[-1].balance, rows, d, c, "clean", 424242)


def timed(fn, data: bytes):
    t0 = time.perf_counter()
    st = fn(data)
    return (time.perf_counter() - t0) * 1000, st


def main() -> None:
    files = [p.read_bytes() for split in ("dev", "holdout") for p, _ in load(split)]
    process(files[0])                                                     # warm-up
    t0 = time.perf_counter()
    ms = [timed(process, f)[0] for f in files * 3]
    wall = time.perf_counter() - t0
    iso = [timed(process_isolated, f)[0] for f in files[:20]]
    with WarmWorkerPool() as pool:
        pool.process(files[0])                                            # warm worker
        warm_iso = [timed(pool.process, f)[0] for f in files[:20]]
    big_ms, big = timed(process, long_statement(1200))
    res = {
        "machine": f"{platform.system()} {platform.release()}, {platform.processor() or platform.machine()}, Python {platform.python_version()}",
        "in_process": {"runs": len(ms), "files_per_second_one_core": round(len(ms) / wall, 1),
                       "ms_median": round(statistics.median(ms), 1), "ms_p95": round(pct(ms, 0.95), 1), "ms_max": round(max(ms), 1)},
        "isolated_new_process_per_file": {"runs": len(iso), "ms_median": round(statistics.median(iso)), "ms_max": round(max(iso))},
        "isolated_warm_worker_pool": {"runs": len(warm_iso), "ms_median": round(statistics.median(warm_iso), 1),
                                      "ms_max": round(max(warm_iso), 1)},
        "long_statement": {"rows": len(big.txns), "pages": big.page_count, "status": big.status.value, "ms": round(big_ms)},
        "peak_memory_mb_parent_process": round(peak_memory_mb() or 0),
    }
    (ROOT / "results" / "load_test.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

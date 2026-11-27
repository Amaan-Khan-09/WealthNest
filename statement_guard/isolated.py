"""Parse an untrusted PDF in a separate process with a hard time limit.

A hang, crash or memory blow-up in the PDF library then costs one worker, not the service, and the file comes back
UNSUPPORTED (never ready). The worker is a fresh interpreter (it never re-runs the caller's program), reads the PDF
from stdin and writes the result to stdout. The memory cap uses `resource` and therefore applies on Linux only;
Windows and macOS get the time limit and crash isolation. This is process isolation, not a security sandbox: the
worker keeps the caller's file-system and network rights.
"""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

from .models import Flag, Statement, Status

TIMEOUT_S = 20.0
MEMORY_MB = 1024
PIPELINE = "statement_guard.pipeline:process"
ROOT = Path(__file__).resolve().parent.parent


def _refused(code: str, message: str, mode: str) -> Statement:
    return Statement(mode=mode, status=Status.UNSUPPORTED, flags=[Flag(code=code, severity="error", message=message)])


def process_isolated(data: bytes, mode: str = "full_fixed", name: str = "", timeout_s: float = TIMEOUT_S,
                     memory_mb: int = MEMORY_MB, target: str = PIPELINE) -> Statement:
    """`target` ("module:function") exists so tests can substitute a worker that hangs or dies. Never pass user input."""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH")]))}
    try:
        done = subprocess.run([sys.executable, "-m", "statement_guard.isolated", target, mode, str(memory_mb), name],
                              input=data, capture_output=True, timeout=timeout_s, env=env)
    except subprocess.TimeoutExpired:                     # run() kills the worker before raising
        return _refused("timeout", f"reading the file took longer than {timeout_s:g} s", mode)
    if done.returncode == 0:
        try:
            return Statement.model_validate_json(done.stdout)
        except ValueError:
            pass
    return _refused("worker_failed", "the file could not be read (the parser process stopped)", mode)


def _worker(target: str, mode: str, memory_mb: str, name: str) -> None:
    result = os.fdopen(os.dup(1), "wb")                   # keep stdout for the result only:
    os.dup2(2, 1)                                         # library warnings go to stderr
    if sys.platform.startswith("linux"):
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (int(memory_mb) * 1024 * 1024,) * 2)
    module, function = target.split(":")
    run = getattr(importlib.import_module(module), function)
    stmt = run(sys.stdin.buffer.read(), mode=mode, name=name)
    result.write(stmt.model_dump_json().encode("utf-8"))
    result.close()


if __name__ == "__main__":
    _worker(*sys.argv[1:5])

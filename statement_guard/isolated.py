"""Parse untrusted PDFs in an isolated worker process with hard per-file timeouts.

Two modes share the same worker target protocol:
  * ``process_isolated``: cold-spawns a fresh interpreter per PDF (about 1.5 s startup cost on Windows).
  * ``WarmWorkerPool``: keeps a persistent worker subprocess alive across requests, cutting per-PDF
    isolation overhead to tens of milliseconds while still containing hangs (watchdog kill + respawn)
    and native/library crashes (respawn + UNSUPPORTED fail-safe).

The memory cap uses `resource` on Linux; Windows and macOS get process crash containment and hard timeouts.
This is process isolation, not an OS sandbox: the worker retains the caller's filesystem/network rights.
"""
from __future__ import annotations

import base64
import importlib
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

from .models import Flag, Statement, Status

TIMEOUT_S = 20.0
MEMORY_MB = 1024
PIPELINE = "statement_guard.pipeline:process"
ROOT = Path(__file__).resolve().parent.parent


def _refused(code: str, message: str, mode: str) -> Statement:
    return Statement(mode=mode, status=Status.UNSUPPORTED, flags=[Flag(code=code, severity="error", message=message)])


def _worker_env() -> dict[str, str]:
    return {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH")]))}


def process_isolated(data: bytes, mode: str = "full_fixed", name: str = "", timeout_s: float = TIMEOUT_S,
                     memory_mb: int = MEMORY_MB, target: str = PIPELINE) -> Statement:
    """One-shot fresh-process parse. Safe and self-contained; spawns a new interpreter per call."""
    try:
        done = subprocess.run([sys.executable, "-m", "statement_guard.isolated", target, mode, str(memory_mb), name],
                              input=data, capture_output=True, timeout=timeout_s, env=_worker_env())
    except subprocess.TimeoutExpired:                     # run() kills the worker before raising
        return _refused("timeout", f"reading the file took longer than {timeout_s:g} s", mode)
    if done.returncode == 0:
        try:
            return Statement.model_validate_json(done.stdout)
        except ValueError:
            pass
    return _refused("worker_failed", "the file could not be read (the parser process stopped)", mode)


class WarmWorkerPool:
    """Persistent isolated subprocess worker with per-request timeout and automatic crash/hang respawn."""

    def __init__(self, target: str = PIPELINE, memory_mb: int = MEMORY_MB) -> None:
        self.target = target
        self.memory_mb = memory_mb
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._lines: queue.Queue[bytes | None] = queue.Queue()
        self._reader: threading.Thread | None = None

    def _spawn(self) -> None:
        self.close()
        self._lines = queue.Queue()
        proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "statement_guard.isolated", "--server", self.target, str(self.memory_mb)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=_worker_env(),
        )
        assert proc.stdout is not None
        self._proc = proc

        def _pump() -> None:
            try:
                for raw in proc.stdout:
                    self._lines.put(raw)
            finally:
                self._lines.put(None)

        self._reader = threading.Thread(target=_pump, daemon=True)
        self._reader.start()

    def process(self, data: bytes, mode: str = "full_fixed", name: str = "", timeout_s: float = TIMEOUT_S) -> Statement:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                self._spawn()
            assert self._proc is not None and self._proc.stdin is not None
            req = json.dumps({
                "b64": base64.b64encode(data).decode("ascii"),
                "mode": mode,
                "name": name,
            }).encode("utf-8") + b"\n"
            try:
                self._proc.stdin.write(req)
                self._proc.stdin.flush()
            except OSError:
                self.close()
                return _refused("worker_failed", "the file could not be read (the parser process stopped)", mode)

            try:
                line = self._lines.get(timeout=timeout_s)
            except queue.Empty:
                self.close()  # kill hung worker so the next file gets a clean process
                return _refused("timeout", f"reading the file took longer than {timeout_s:g} s", mode)

            if line is None:
                self.close()
                return _refused("worker_failed", "the file could not be read (the parser process stopped)", mode)
            try:
                return Statement.model_validate_json(line)
            except ValueError:
                self.close()
                return _refused("worker_failed", "the file could not be read (invalid worker response)", mode)

    def close(self) -> None:
        proc, self._proc = self._proc, None
        if proc is not None:
            try:
                if proc.stdin:
                    proc.stdin.close()
            except OSError:
                pass
            if proc.poll() is None:
                proc.kill()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass

    def __enter__(self) -> WarmWorkerPool:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def _apply_mem_limit(memory_mb: str) -> None:
    if sys.platform.startswith("linux"):
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (int(memory_mb) * 1024 * 1024,) * 2)


def _load_target(target: str):
    module, function = target.split(":")
    return getattr(importlib.import_module(module), function)


def _worker(target: str, mode: str, memory_mb: str, name: str) -> None:
    result = os.fdopen(os.dup(1), "wb")                   # keep stdout for the result only:
    os.dup2(2, 1)                                         # library warnings go to stderr
    _apply_mem_limit(memory_mb)
    run = _load_target(target)
    stmt = run(sys.stdin.buffer.read(), mode=mode, name=name)
    result.write(stmt.model_dump_json().encode("utf-8"))
    result.close()


def _server(target: str, memory_mb: str) -> None:
    result = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    _apply_mem_limit(memory_mb)
    run = _load_target(target)
    for raw in sys.stdin.buffer:
        if not raw.strip():
            continue
        req = json.loads(raw)
        data = base64.b64decode(req["b64"])
        stmt = run(data, mode=req.get("mode", "full_fixed"), name=req.get("name", ""))
        result.write(stmt.model_dump_json().encode("utf-8") + b"\n")
        result.flush()
    result.close()


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--server":
        _server(sys.argv[2], sys.argv[3])
    else:
        _worker(*sys.argv[1:5])

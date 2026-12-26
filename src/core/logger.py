"""Crash-safe logging + faulthandler + live UI log streaming."""

from __future__ import annotations

import datetime
import faulthandler
import threading
import traceback
from typing import Callable

from src.core.paths import logs_dir, startup_temp_log_path

_lock = threading.Lock()
_listeners: list[Callable[[str], None]] = []
_fault_fp = None


def init_crash_safety() -> None:
    global _fault_fp
    try:
        log_file = startup_temp_log_path()
        _fault_fp = open(log_file, "a", encoding="utf-8")
        _fault_fp.write(f"\n=== Startup {datetime.datetime.now().isoformat(timespec='seconds')} ===\n")
        _fault_fp.flush()
        faulthandler.enable(file=_fault_fp, all_threads=True)
    except Exception:
        pass


def add_listener(callback: Callable[[str], None]) -> None:
    with _lock:
        if callback not in _listeners:
            _listeners.append(callback)


def remove_listener(callback: Callable[[str], None]) -> None:
    with _lock:
        if callback in _listeners:
            _listeners.remove(callback)


def log(message: str, level: str = "INFO") -> None:
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{stamp}] [{level}] {message}"
    with _lock:
        try:
            with open(startup_temp_log_path(), "a", encoding="utf-8") as fp:
                fp.write(line + "\n")
        except Exception:
            pass
        try:
            session_log = logs_dir() / "session.log"
            with open(session_log, "a", encoding="utf-8") as fp:
                fp.write(line + "\n")
        except Exception:
            pass
        listeners = list(_listeners)

    for cb in listeners:
        try:
            cb(line)
        except Exception:
            pass


def log_exception(context: str, exc: BaseException) -> str:
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    log(f"{context}: {exc}\n{tb}", level="ERROR")
    return tb

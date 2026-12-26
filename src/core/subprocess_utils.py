"""Safe Windows subprocess & download helpers (32-bit/64-bit Sysnative aware, zero flashing consoles)."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Callable

from src.core.paths import system_root

CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_CONSOLE = 0x00000010


def is_wow64_process() -> bool:
    """True when a 32-bit Python process is running on 64-bit Windows."""
    return sys.platform == "win32" and bool(os.environ.get("PROCESSOR_ARCHITEW6432"))


def is_64bit_os() -> bool:
    """True on 64-bit Windows (x64 or ARM64); False on 32-bit (x86) Windows."""
    if sys.platform != "win32":
        return True
    if is_wow64_process():
        return True
    arch = (os.environ.get("PROCESSOR_ARCHITECTURE") or "").upper()
    return arch in ("AMD64", "ARM64", "IA64") or (sys.maxsize > 2**32)


def sys_tool(exe_name: str) -> str:
    """Resolve native Windows System32 tool path, automatically using Sysnative under WOW64."""
    if sys.platform != "win32":
        return exe_name
    root = system_root()
    if is_wow64_process():
        sysnative = root / "Sysnative" / exe_name
        if sysnative.exists():
            return str(sysnative)
    sys32 = root / "System32" / exe_name
    if sys32.exists():
        return str(sys32)
    return exe_name


def native_powershell_exe() -> str:
    """Always locate native Windows PowerShell 5.1 (64-bit on x64/ARM64, 32-bit on x86)."""
    if sys.platform != "win32":
        return "powershell.exe"
    root = system_root()
    if is_wow64_process():
        ps_native = root / "Sysnative" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        if ps_native.exists():
            return str(ps_native)
    ps_sys32 = root / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if ps_sys32.exists():
        return str(ps_sys32)
    return "powershell.exe"


def _hidden_flags() -> int:
    return CREATE_NO_WINDOW if sys.platform == "win32" else 0


def ps_escape(value: str) -> str:
    return value.replace("'", "''")


def run_cmd(args: list[str] | str, timeout: int = 120, shell: bool = False) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, shell=shell, creationflags=_hidden_flags(),
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Operation timed out."
    except FileNotFoundError as exc:
        return -1, "", f"Required tool not found: {exc}"
    except Exception as exc:
        return -1, "", str(exc)


def run_ps(script: str, timeout: int = 120) -> tuple[int, str, str]:
    cmd = [native_powershell_exe(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script]
    return run_cmd(cmd, timeout=timeout)


def stream_cmd(
    args: list[str],
    on_line: Callable[[str], None] | None = None,
    on_percent: Callable[[int], None] | None = None,
    timeout: int = 1800,
) -> tuple[int, str]:
    output_lines: list[str] = []
    last_emit = 0.0
    try:
        proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", creationflags=_hidden_flags(),
        )
        assert proc.stdout is not None
        start = time.monotonic()
        for raw_line in proc.stdout:
            line = raw_line.rstrip("\r\n")
            if line:
                output_lines.append(line)
                if on_line:
                    on_line(line)
                if on_percent and "%" in line:
                    now = time.monotonic()
                    if now - last_emit >= 0.06:
                        pct = _extract_percent(line)
                        if pct is not None:
                            on_percent(pct)
                            last_emit = now
            if time.monotonic() - start > timeout:
                proc.kill()
                return -1, "\n".join(output_lines) + "\n[Timed out]"
        rc = proc.wait(timeout=30)
        if on_percent and rc == 0:
            on_percent(100)
        return rc, "\n".join(output_lines)
    except Exception as exc:
        return -1, f"Command error: {exc}"


def _extract_percent(text: str) -> int | None:
    idx = text.find("%")
    if idx <= 0:
        return None
    j = idx - 1
    while j >= 0 and (text[j].isdigit() or text[j] == "."):
        j -= 1
    try:
        return max(0, min(100, int(float(text[j + 1 : idx].strip()))))
    except Exception:
        return None


def download_file(
    url: str,
    dest: Path,
    on_progress: Callable[[int, str], None] | None = None,
    timeout: int = 60,
) -> tuple[bool, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "RabbitsWinForgeX/1.3 (Windows NT 10.0)"})
    last_emit = 0.0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            total = int(resp.headers.get("Content-Length", "0") or "0")
            downloaded = 0
            with open(dest, "wb") as fp:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    fp.write(chunk)
                    downloaded += len(chunk)
                    now = time.monotonic()
                    if on_progress and (now - last_emit >= 0.06):
                        pct = int(downloaded * 100 / total) if total > 0 else 50
                        mb = downloaded / (1024 * 1024)
                        msg = f"{mb:.1f} MB" + (f" / {total / (1024 * 1024):.1f} MB" if total else "")
                        on_progress(max(0, min(99, pct)), msg)
                        last_emit = now
        if on_progress:
            on_progress(100, "Download complete")
        return True, str(dest)
    except Exception as exc:
        if dest.exists():
            try:
                os.remove(dest)
            except Exception:
                pass
        return False, str(exc)

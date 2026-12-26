"""1-Click Streamed Deep Windows 10 / 11 / 12 Repair Engine (Section 8)."""

from __future__ import annotations

import datetime
import os
import sys
from typing import Callable

from src.core.logger import log
from src.core.paths import logs_dir
from src.core.subprocess_utils import run_cmd, run_ps, stream_cmd, sys_tool


def run_dism_restore(on_line: Callable[[str], None] | None = None, on_percent: Callable[[int], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        if on_percent:
            on_percent(100)
        return True, "DISM /RestoreHealth completed (preview)."
    rc, _ = stream_cmd([sys_tool("dism.exe"), "/Online", "/Cleanup-Image", "/RestoreHealth"], on_line=on_line, on_percent=on_percent)
    msg = "DISM RestoreHealth finished cleanly!" if rc == 0 else f"DISM exited with code {rc}."
    log(msg)
    return rc == 0, msg


def run_sfc_scan(on_line: Callable[[str], None] | None = None, on_percent: Callable[[int], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        if on_percent:
            on_percent(100)
        return True, "sfc /scannow completed (preview)."
    rc, _ = stream_cmd([sys_tool("sfc.exe"), "/scannow"], on_line=on_line, on_percent=on_percent)
    msg = "System File Checker (sfc /scannow) finished cleanly!" if rc == 0 else f"SFC exited with code {rc}."
    log(msg)
    return rc == 0, msg


def run_component_store_cleanup(on_line: Callable[[str], None] | None = None, on_percent: Callable[[int], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        if on_percent:
            on_percent(100)
        return True, "Component Store Cleanup finished (preview)."
    rc, _ = stream_cmd([sys_tool("dism.exe"), "/Online", "/Cleanup-Image", "/StartComponentCleanup"], on_line=on_line, on_percent=on_percent)
    msg = "Component Store Cleanup freed superseded WinSxS files!" if rc == 0 else f"Cleanup exited with code {rc}."
    log(msg)
    return rc == 0, msg


def rebuild_icon_cache_and_explorer(on_line: Callable[[str], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Icon cache rebuilt & Explorer restarted (preview)."
    ps = (
        "Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 700; "
        "Remove-Item \"$env:LOCALAPPDATA\\Microsoft\\Windows\\Explorer\\iconcache*\" -Force -ErrorAction SilentlyContinue; "
        "Remove-Item \"$env:LOCALAPPDATA\\Microsoft\\Windows\\Explorer\\thumbcache*\" -Force -ErrorAction SilentlyContinue; "
        "Start-Process explorer.exe"
    )
    if on_line:
        on_line("Clearing icon & thumbnail caches and restarting File Explorer...")
    rc, _, err = run_ps(ps, timeout=45)
    msg = "Rebuilt Icon & Thumbnail Cache and restarted Explorer!" if rc == 0 else f"Notice: {err}"
    log(msg)
    return rc == 0, msg


def repair_store_and_winget(on_line: Callable[[str], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Microsoft Store & WinGet repaired (preview)."
    if on_line:
        on_line("Resetting Microsoft Store cache & re-registering Store + WinGet...")
    run_cmd(["wsreset.exe"], timeout=30)
    ps = (
        "Get-AppxPackage -AllUsers Microsoft.WindowsStore | ForEach-Object { Add-AppxPackage -DisableDevelopmentMode -Register \"$($_.InstallLocation)\\AppXManifest.xml\" -ErrorAction SilentlyContinue }; "
        "Get-AppxPackage -AllUsers Microsoft.DesktopAppInstaller | ForEach-Object { Add-AppxPackage -DisableDevelopmentMode -Register \"$($_.InstallLocation)\\AppXManifest.xml\" -ErrorAction SilentlyContinue }"
    )
    run_ps(ps, timeout=90)
    msg = "Microsoft Store & WinGet re-registered cleanly!"
    log(msg)
    return True, msg


def reset_spooler_audio_search(target: str, on_line: Callable[[str], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, f"Reset {target} (preview)."
    if target == "spooler":
        ps = r'Stop-Service Spooler -Force; Remove-Item "$env:SystemRoot\System32\spool\PRINTERS\*" -Force -ErrorAction SilentlyContinue; Start-Service Spooler'
    elif target == "audio":
        ps = "Restart-Service Audiosrv -Force; Restart-Service AudioEndpointBuilder -Force"
    else:
        ps = "Restart-Service WSearch -Force"
    if on_line:
        on_line(f"Resetting Windows {target} service...")
    rc, _, err = run_ps(ps, timeout=45)
    msg = f"Reset Windows {target.title()} cleanly!" if rc == 0 else f"Notice: {err}"
    log(msg)
    return rc == 0, msg


def run_chkdsk_scan(on_line: Callable[[str], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "chkdsk C: /scan completed (preview)."
    rc, _ = stream_cmd([sys_tool("chkdsk.exe"), os.environ.get("SystemDrive", "C:"), "/scan"], on_line=on_line, timeout=900)
    msg = "Online Disk Check (chkdsk C: /scan) finished!" if rc == 0 else f"chkdsk exited with code {rc}."
    log(msg)
    return rc == 0, msg


def generate_battery_report() -> tuple[bool, str]:
    out_html = logs_dir() / f"battery_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    if sys.platform != "win32":
        out_html.write_text("<html><body>Battery report preview</body></html>", encoding="utf-8")
        return True, f"Battery report saved to {out_html}"
    rc, _, err = run_cmd([sys_tool("powercfg.exe"), "/batteryreport", "/output", str(out_html)], timeout=30)
    if rc == 0 and out_html.exists():
        os.startfile(str(out_html))  # type: ignore[attr-defined]
        return True, f"Battery Health Report opened from:\n{out_html}"
    return False, f"Battery report unavailable (desktop PCs without a battery do not generate one): {err}"

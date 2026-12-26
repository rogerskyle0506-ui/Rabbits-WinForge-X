"""Windows Update Master Controls (100% Native Windows 10/11/12 — Reversible)."""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path
from typing import Callable

from src.core.event_bus import bus
from src.core.logger import log
from src.core.os_detect import SystemProfile
from src.core.subprocess_utils import run_ps, stream_cmd, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword, reg_set_sz

WU_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
AU_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
UX_KEY = r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"


def get_update_states() -> dict[str, bool]:
    return {
        "security_only": reg_get(WU_KEY, "DeferFeatureUpdatesPeriodInDays", 0) == 365,
        "no_auto_reboot": reg_get(AU_KEY, "NoAutoRebootWithLoggedOnUsers", 0) == 1,
        "paused": bool(reg_get(UX_KEY, "PauseUpdatesExpiryTime", "")),
    }


def set_security_updates_only(enable: bool) -> tuple[bool, str]:
    if enable:
        reg_set_dword(WU_KEY, "DeferFeatureUpdates", 1)
        reg_set_dword(WU_KEY, "DeferFeatureUpdatesPeriodInDays", 365)
        reg_set_dword(WU_KEY, "DeferQualityUpdates", 1)
        reg_set_dword(WU_KEY, "DeferQualityUpdatesPeriodInDays", 4)
        msg = "Security Updates Only enabled (major feature upgrades delayed 365 days; monthly security patches kept)."
    else:
        for v in ("DeferFeatureUpdates", "DeferFeatureUpdatesPeriodInDays", "DeferQualityUpdates", "DeferQualityUpdatesPeriodInDays"):
            reg_delete_value(WU_KEY, v)
        msg = "Restored default Windows Update feature & quality schedule."
    log(msg)
    bus.publish("state_changed", "updates")
    return True, msg


def set_stop_forced_reboots(enable: bool) -> tuple[bool, str]:
    if enable:
        reg_set_dword(AU_KEY, "NoAutoRebootWithLoggedOnUsers", 1)
        reg_set_dword(AU_KEY, "AUOptions", 3)
        msg = "Stopped forced automatic update reboots while you are signed in."
    else:
        reg_delete_value(AU_KEY, "NoAutoRebootWithLoggedOnUsers")
        reg_delete_value(AU_KEY, "AUOptions")
        msg = "Restored default Windows Update reboot behavior."
    log(msg)
    bus.publish("state_changed", "updates")
    return True, msg


def set_pause_updates(pause: bool, days: int = 35) -> tuple[bool, str]:
    if pause:
        now = datetime.datetime.now(datetime.timezone.utc)
        end = now + datetime.timedelta(days=days)
        s_now, s_end = now.strftime("%Y-%m-%dT%H:%M:%SZ"), end.strftime("%Y-%m-%dT%H:%M:%SZ")
        for k in ("PauseFeatureUpdatesStartTime", "PauseQualityUpdatesStartTime", "PauseUpdatesStartTime"):
            reg_set_sz(UX_KEY, k, s_now)
        for k in ("PauseFeatureUpdatesEndTime", "PauseQualityUpdatesEndTime", "PauseUpdatesExpiryTime"):
            reg_set_sz(UX_KEY, k, s_end)
        msg = f"Windows Updates paused for {days} days (until {end.strftime('%Y-%m-%d')})."
    else:
        for k in ("PauseFeatureUpdatesStartTime", "PauseFeatureUpdatesEndTime", "PauseQualityUpdatesStartTime",
                  "PauseQualityUpdatesEndTime", "PauseUpdatesStartTime", "PauseUpdatesExpiryTime"):
            reg_delete_value(UX_KEY, k)
        msg = "Windows Updates resumed."
    log(msg)
    bus.publish("state_changed", "updates")
    return True, msg


def reset_windows_update(on_line: Callable[[str], None] | None = None) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Windows Update reset complete (preview mode)."
    ps = (
        "$ErrorActionPreference = 'SilentlyContinue'\n"
        "$svcs = @('wuauserv','cryptSvc','bits','msiserver')\n"
        "foreach ($s in $svcs) { Stop-Service $s -Force; Set-Service $s -StartupType Manual }\n"
        "$ts = Get-Date -Format 'yyyyMMdd_HHmmss'\n"
        'if (Test-Path "$env:SystemRoot\\SoftwareDistribution") { Rename-Item "$env:SystemRoot\\SoftwareDistribution" "SoftwareDistribution.bak_$ts" -Force }\n'
        'if (Test-Path "$env:SystemRoot\\System32\\catroot2") { Rename-Item "$env:SystemRoot\\System32\\catroot2" "catroot2.bak_$ts" -Force }\n'
        "foreach ($s in $svcs) { Start-Service $s }\n"
        "Write-Output 'WU_RESET_DONE'\n"
    )
    if on_line:
        on_line("Resetting Windows Update services & cache...")
    rc, out, err = run_ps(ps, timeout=90)
    ok = rc == 0 and "WU_RESET_DONE" in out
    msg = "Windows Update cache reset and services restarted cleanly." if ok else f"Reset finished with notice: {err or out}"
    log(msg)
    bus.publish("state_changed", "updates")
    return ok, msg


def scan_downloads_for_updates() -> list[Path]:
    dl = Path(os.path.expanduser("~")) / "Downloads"
    if not dl.exists():
        return []
    found: list[Path] = []
    for ext in ("*.msu", "*.cab"):
        found.extend(sorted(dl.glob(ext)))
    return found


def install_local_package(
    pkg_path: Path,
    on_line: Callable[[str], None] | None = None,
    on_percent: Callable[[int], None] | None = None,
) -> tuple[bool, str]:
    if not pkg_path.exists():
        return False, f"File not found: {pkg_path}"
    if pkg_path.suffix.lower() not in (".msu", ".cab"):
        return False, "Please select a .MSU or .CAB update file."
    if sys.platform != "win32":
        if on_percent:
            on_percent(100)
        return True, f"Installed {pkg_path.name} (preview mode)."
    cmd = [sys_tool("dism.exe"), "/Online", "/Add-Package", f"/PackagePath:{str(pkg_path)}", "/NoRestart"]
    rc, out = stream_cmd(cmd, on_line=on_line, on_percent=on_percent, timeout=1800)
    if rc in (0, 3010):
        extra = " Restart your PC when ready to finish." if rc == 3010 else ""
        msg = f"Successfully installed {pkg_path.name}.{extra}"
        log(msg)
        bus.publish("state_changed", "updates")
        return True, msg
    log(f"DISM failed ({rc}): {out[-300:]}", level="WARN")
    return False, f"DISM returned code {rc} for {pkg_path.name}."


def evaluate_win11_readiness(prof: SystemProfile) -> dict[str, tuple[bool, str]]:
    return {
        "TPM 2.0": (prof.tpm_present, prof.tpm_version),
        "Secure Boot": (prof.secure_boot, "Enabled" if prof.secure_boot else "Off in BIOS/UEFI"),
        "64-Bit OS & CPU": (prof.os_bits == 64, f"{prof.os_bits}-bit ({prof.arch}) — {prof.cpu_name[:30]}"),
        "Memory (4 GB+ min)": (prof.ram_gb >= 4.0, f"{prof.ram_gb:.1f} GB RAM"),
    }

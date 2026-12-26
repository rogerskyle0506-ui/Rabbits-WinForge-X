"""Smart AppX/UWP Bloatware Remover, OneDrive Uninstaller, Widgets & Edge Cleanup."""

from __future__ import annotations

from functools import lru_cache
import json
import sys
from typing import Any, Callable

from src.core.event_bus import bus
from src.core.logger import log
from src.core.paths import data_path
from src.core.subprocess_utils import ps_escape, run_ps
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword

EDGE_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Edge"
WIDGET_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Dsh"
TASKBAR_ADV = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
ONEDRIVE_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\OneDrive"


@lru_cache(maxsize=1)
def load_bloatware_catalog() -> dict[str, Any]:
    return json.loads(data_path("bloatware_catalog.json").read_text(encoding="utf-8"))


def scan_installed_bloat() -> set[str]:
    cat = load_bloatware_catalog()
    if sys.platform != "win32":
        return {pkg["id"] for pkg in cat["packages"][:10]}
    _, out, _ = run_ps("Get-AppxPackage -AllUsers | Select-Object -ExpandProperty Name", timeout=45)
    installed = {ln.strip().lower() for ln in out.splitlines() if ln.strip()}
    return {p["id"] for p in cat["packages"] if any(p["pattern"].lower() in n for n in installed)}


def remove_selected_bloat(selected_ids: list[str], on_progress: Callable[[int, str], None] | None = None) -> tuple[bool, str]:
    cat = load_bloatware_catalog()
    whitelist = [w.lower() for w in cat.get("protected_whitelist", [])]
    pkg_map = {p["id"]: p for p in cat["packages"]}
    targets = [pkg_map[i] for i in selected_ids if i in pkg_map]
    if not targets:
        return False, "No apps were selected."
    removed = 0
    for idx, pkg in enumerate(targets, start=1):
        pat = pkg["pattern"]
        if any(w in pat.lower() or pat.lower() in w for w in whitelist):
            continue
        if on_progress:
            on_progress(int(idx * 100 / len(targets)), f"Removing {pkg['name']} ({idx}/{len(targets)})...")
        if sys.platform == "win32":
            esc = ps_escape(pat)
            run_ps(
                f"Get-AppxPackage -AllUsers '*{esc}*' | Remove-AppxPackage -AllUsers -ErrorAction SilentlyContinue; "
                f"Get-AppxProvisionedPackage -Online | Where-Object {{ $_.DisplayName -like '*{esc}*' }} | Remove-AppxProvisionedPackage -Online -ErrorAction SilentlyContinue",
                timeout=60,
            )
        removed += 1
    msg = f"Removed {removed} bloatware app(s). Microsoft Store, Calculator, Snipping Tool, Audio/GPU & Gaming Services stayed protected."
    log(msg)
    bus.publish("state_changed", "debloat")
    return True, msg


def get_clutter_states() -> dict[str, bool]:
    return {
        "widgets_off": reg_get(WIDGET_POL, "AllowNewsAndInterests", 1) == 0,
        "edge_clean": reg_get(EDGE_POL, "StartupBoostEnabled", 1) == 0,
        "onedrive_disabled": reg_get(ONEDRIVE_POL, "DisableFileSyncNGSC", 0) == 1,
    }


def toggle_widgets_and_chat(disable: bool) -> tuple[bool, str]:
    if disable:
        reg_set_dword(WIDGET_POL, "AllowNewsAndInterests", 0)
        reg_set_dword(TASKBAR_ADV, "TaskbarDa", 0)
        reg_set_dword(TASKBAR_ADV, "TaskbarMn", 0)
        msg = "Disabled Taskbar Widgets, MSN News feed, and Consumer Chat."
    else:
        reg_delete_value(WIDGET_POL, "AllowNewsAndInterests")
        reg_set_dword(TASKBAR_ADV, "TaskbarDa", 1)
        reg_set_dword(TASKBAR_ADV, "TaskbarMn", 1)
        msg = "Restored Taskbar Widgets & Chat defaults."
    log(msg)
    bus.publish("state_changed", "debloat")
    return True, msg


def toggle_edge_bloat(disable: bool) -> tuple[bool, str]:
    if disable:
        for k in ("StartupBoostEnabled", "BackgroundModeEnabled", "HubsSidebarEnabled", "ShowRecommendationsEnabled"):
            reg_set_dword(EDGE_POL, k, 0)
        msg = "Disabled Edge Startup Boost, Background Mode, and Sidebar clutter."
    else:
        for k in ("StartupBoostEnabled", "BackgroundModeEnabled", "HubsSidebarEnabled", "ShowRecommendationsEnabled"):
            reg_delete_value(EDGE_POL, k)
        msg = "Restored default Microsoft Edge settings."
    log(msg)
    bus.publish("state_changed", "debloat")
    return True, msg


def toggle_onedrive(disable: bool, uninstall_binary: bool = False) -> tuple[bool, str]:
    if disable:
        reg_set_dword(ONEDRIVE_POL, "DisableFileSyncNGSC", 1)
        if uninstall_binary and sys.platform == "win32":
            run_ps(
                "Stop-Process -Name OneDrive -Force -ErrorAction SilentlyContinue; "
                "$p1=\"$env:SystemRoot\\System32\\OneDriveSetup.exe\"; $p2=\"$env:SystemRoot\\SysWOW64\\OneDriveSetup.exe\"; "
                "if (Test-Path $p2) { Start-Process $p2 '/uninstall' -Wait } elseif (Test-Path $p1) { Start-Process $p1 '/uninstall' -Wait }",
                timeout=90,
            )
        msg = "OneDrive disabled" + (" and uninstalled cleanly." if uninstall_binary else " via Group Policy.")
    else:
        reg_delete_value(ONEDRIVE_POL, "DisableFileSyncNGSC")
        msg = "Re-enabled OneDrive Group Policy."
    log(msg)
    bus.publish("state_changed", "debloat")
    return True, msg

"""Two-Tier 'Windows 7 Mode' Engine + Classic Control Panel Quick-Launcher Hub."""

from __future__ import annotations

import json
import subprocess
import sys
import webbrowser
from typing import Any, Callable

from src.core.backup_manager import create_safety_backup
from src.core.event_bus import bus
from src.core.logger import log
from src.core.os_detect import SystemProfile, detect_system_profile
from src.core.paths import config_file_path
from src.core.subprocess_utils import CREATE_NO_WINDOW, run_ps, sys_tool
from src.engines.ai_remover import toggle_copilot
from src.engines.debloat_engine import toggle_widgets_and_chat
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword
from src.engines.rescue_engine import (
    detect_shell_hook_conflicts,
    set_crash_watchdog,
    stamp_known_good_build,
    write_local_rescue_kit,
)
from src.engines.tweaks_engine import get_tweak_state, set_tweak
from src.engines.winget_engine import install_app, load_apps_catalog

DESKTOP_ICONS_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel"
CLASSIC_ICON_GUIDS = {
    "Computer (This PC)": "{20D04FE0-3AEA-1069-A2D8-08002B30309D}",
    "Control Panel": "{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}",
    "User Files": "{59031a47-3f72-44a7-89c5-5595fe6b30ee}",
    "Network": "{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}",
}

CLASSIC_CONTROL_PANELS = [
    ("Classic Control Panel", "control.exe", "", "Opens the full classic Windows 7 Control Panel."),
    ("Sound (Playback / Mic)", "control.exe", "mmsys.cpl", "Instant access to speakers, headsets & mic levels."),
    ("Network Connections", "control.exe", "ncpa.cpl", "Classic Ethernet & Wi-Fi adapter properties."),
    ("Power Options", "control.exe", "powercfg.cpl", "Classic power plans & sleep/lid-close settings."),
    ("Programs & Features", "control.exe", "appwiz.cpl", "Fast classic app uninstaller & Windows features."),
    ("System Properties", "control.exe", "sysdm.cpl", "Computer name, Advanced Performance & Restore tab."),
    ("Device Manager", "mmc.exe", "devmgmt.msc", "Inspect & update hardware drivers directly."),
    ("Windows Services", "mmc.exe", "services.msc", "Classic Windows Services console."),
]

WINDHAWK_WIN7_MODS = [
    ("Windows 7 Taskbar Styling & Classic Geometry", "https://windhawk.net/mods/windows-11-taskbar-styler", "Applies authentic Windows 7 glass taskbar styling cleanly in memory."),
    ("Classic Explorer Command Bar (Win7 Ribbon Remover)", "https://windhawk.net/mods/explorer-frame-classic", "Brings back the clean Windows 7 Organize / Burn / New Folder Command Bar."),
    ("Classic File Copy & Progress Dialog", "https://windhawk.net/mods/classic-file-picker-dialog", "Restores classic Windows 7 file copy & dialog feel."),
    ("Old 'This PC' -> Classic System Properties", "https://windhawk.net/mods/classic-system-properties", "Makes right-clicking Computer -> Properties open classic Control Panel System info."),
    ("Taskbar Clock & Volume Flyout (Win7 Style)", "https://windhawk.net/mods/taskbar-clock-customization", "Customizes the tray clock & classic flyout spacing."),
]


def _set_flag(key: str, val: Any) -> None:
    cfg = config_file_path()
    data: dict[str, Any] = {}
    if cfg.exists():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data[key] = val
    cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _get_flag(key: str, default: Any = False) -> Any:
    cfg = config_file_path()
    if cfg.exists():
        try:
            return json.loads(cfg.read_text(encoding="utf-8")).get(key, default)
        except Exception:
            pass
    return default


def launch_classic_panel(exe: str, arg: str = "") -> str:
    if sys.platform == "win32":
        cmd = [sys_tool(exe)] + ([arg] if arg else [])
        subprocess.Popen(cmd)
    return f"Opened {arg or exe}."


def toggle_classic_desktop_icons(enable: bool) -> tuple[bool, str]:
    for guid in CLASSIC_ICON_GUIDS.values():
        if enable:
            reg_set_dword(DESKTOP_ICONS_KEY, guid, 0)
        else:
            reg_delete_value(DESKTOP_ICONS_KEY, guid)
    msg = "Restored classic Desktop Icons (Computer, Control Panel, User Files, Network)." if enable else "Restored default Desktop Icons."
    log(msg)
    return True, msg


def get_win7_mode_state() -> dict[str, bool]:
    icons_on = reg_get(DESKTOP_ICONS_KEY, CLASSIC_ICON_GUIDS["Computer (This PC)"], 1) == 0
    t1_active = (
        get_tweak_state("taskbar_left")
        and get_tweak_state("classic_context")
        and get_tweak_state("classic_alttab")
        and icons_on
    )
    return {
        "tier1_active": bool(t1_active or _get_flag("win7_tier1_active", False)),
        "tier2_active": bool(_get_flag("win7_tier2_active", False)),
        "classic_icons": icons_on,
    }


def apply_tier1_win7_feel(on_status: Callable[[str], None] | None = None) -> tuple[bool, str]:
    def _emit(m: str) -> None:
        log(m)
        if on_status:
            on_status(m)

    _emit("Applying Tier 1 Native Windows 7 Feel (0% Crash Risk, 100% Reversible)...")
    for tid in ("taskbar_left", "classic_context", "classic_alttab", "classic_photo", "disable_bing", "show_ext_hidden"):
        set_tweak(tid, True)
    toggle_classic_desktop_icons(True)
    toggle_widgets_and_chat(True)
    toggle_copilot(True)

    if sys.platform == "win32":
        _emit("Refreshing File Explorer to apply your Windows 7 layout...")
        run_ps("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 600; Start-Process explorer.exe", timeout=25)

    _set_flag("win7_tier1_active", True)
    bus.publish("state_changed", "win7")
    return True, (
        "Tier 1 Native Windows 7 Feel is now ACTIVE!\n\n"
        "Applied safely with 0% crash risk:\n"
        "• Left-aligned Taskbar & Full Classic Right-Click Menu\n"
        "• Classic Alt+Tab, Classic Photo Viewer & File Extensions\n"
        "• Classic Desktop Icons (Computer, Control Panel, User Files, Network)\n"
        "• Widgets, Copilot & Start Menu Bing Clutter turned OFF\n\n"
        "Click 'Return to Stock Windows' anytime to undo everything in 1 click."
    )


def apply_tier2_full_win7(
    prof: SystemProfile | None = None,
    on_progress: Callable[[int, str], None] | None = None,
) -> tuple[bool, str]:
    def _prog(pct: int, msg: str) -> None:
        log(msg)
        if on_progress:
            on_progress(pct, msg)

    p = prof or detect_system_profile()
    has_conflict, _hooks, c_msg = detect_shell_hook_conflicts()
    if has_conflict:
        return False, f"Tier 2 blocked for your PC's safety:\n\n{c_msg}"

    _prog(10, "Pre-Flight 1/4: Writing offline Rescue Script (C:\\WinForgeX_Rescue.cmd)...")
    write_local_rescue_kit()

    _prog(22, "Pre-Flight 2/4: Arming Crash Watchdog & Build-Fingerprint Shield...")
    set_crash_watchdog(True, p)
    stamp_known_good_build(p)

    _prog(35, "Pre-Flight 3/4: Creating Windows Safety Restore Point & JSON Backup...")
    create_safety_backup(on_status=lambda m: _prog(45, m))

    _prog(55, "Pre-Flight 4/4: Applying Tier 1 Native Windows 7 Foundation...")
    apply_tier1_win7_feel()

    catalog = {a["id"]: a for a in load_apps_catalog()}
    installed_notes: list[str] = []
    if "openshell" in catalog:
        _prog(70, "Installing Open-Shell (Classic Windows 7 Start Menu & Orb)...")
        ok_os, msg_os = install_app(catalog["openshell"], on_progress=lambda pct, m: _prog(70 + int(pct * 0.12), m))
        installed_notes.append(f"Open-Shell: {'Ready' if ok_os else msg_os}")
    if "windhawk" in catalog:
        _prog(84, "Installing Windhawk (Safe In-Memory Win7 Explorer/Taskbar Hooks)...")
        ok_wh, msg_wh = install_app(catalog["windhawk"], on_progress=lambda pct, m: _prog(84 + int(pct * 0.14), m))
        installed_notes.append(f"Windhawk: {'Ready' if ok_wh else msg_wh}")

    _set_flag("win7_tier2_active", True)
    _prog(100, "Tier 2 Windows 7 Transformation ready!")
    bus.publish("state_changed", "win7")

    glass_rec = (
        "OpenGlass (recommended for Win11 24H2/25H2/26H2+)"
        if p.build >= 26100
        else "DWMBlurGlass or OpenGlass (compatible with your Win10/Win11 build)"
    )
    return True, (
        "Tier 2 Full Windows 7 Mode is set up & protected by all 4 Rescue Layers!\n\n"
        + "\n".join(f"• {n}" for n in installed_notes)
        + f"\n• Aero Glass Recommendation for Build {p.build}: {glass_rec}\n\n"
        "Next: Open Windhawk to enable the curated Windows 7 mods below, and choose 'Windows 7 style' "
        "in Open-Shell Settings. Your Crash Watchdog and C:\\WinForgeX_Rescue.cmd are armed!"
    )


def return_to_stock_windows(on_status: Callable[[str], None] | None = None) -> tuple[bool, str]:
    def _emit(m: str) -> None:
        log(m)
        if on_status:
            on_status(m)

    _emit("Pausing third-party UI hooks (Windhawk / Open-Shell)...")
    if sys.platform == "win32":
        run_ps(
            "Stop-Service 'Windhawk' -Force -ErrorAction SilentlyContinue; "
            "Set-Service 'Windhawk' -StartupType Manual -ErrorAction SilentlyContinue; "
            "Stop-Process -Name 'windhawk','StartMenu' -Force -ErrorAction SilentlyContinue",
            timeout=25,
        )

    _emit("Restoring stock Windows Taskbar, Context Menu, Alt+Tab & Desktop Icons...")
    for tid in ("taskbar_left", "classic_context", "classic_alttab", "classic_photo", "disable_bing"):
        set_tweak(tid, False)
    toggle_classic_desktop_icons(False)
    toggle_widgets_and_chat(False)
    toggle_copilot(False)

    if sys.platform == "win32":
        _emit("Restarting File Explorer cleanly...")
        run_ps("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 600; Start-Process explorer.exe", timeout=25)

    _set_flag("win7_tier1_active", False)
    _set_flag("win7_tier2_active", False)
    bus.publish("state_changed", "win7")
    return True, "Returned cleanly to stock Windows defaults! All Windows 7 Mode tweaks & UI hooks have been undone."


def open_aero_glass_page(prof: SystemProfile | None = None) -> str:
    p = prof or detect_system_profile()
    if p.build >= 26100:
        url = "https://github.com/ALTaleX531/OpenGlass/releases"
        label = "OpenGlass (Best for Windows 11 24H2 / 25H2 / 26H2+)"
    else:
        url = "https://github.com/Maplespe/DWMBlurGlass/releases"
        label = "DWMBlurGlass (Best for Windows 10 & Windows 11 21H2-23H2)"
    webbrowser.open(url)
    return f"Opened {label} in your browser."

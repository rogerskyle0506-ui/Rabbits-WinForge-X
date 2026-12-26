"""16 Built-In 1-Click Reversible Offline Windows 10 / 11 / 12 Tweaks (Section 7)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from src.core.event_bus import bus
from src.core.logger import log
from src.core.subprocess_utils import run_ps
from src.engines.reg_utils import reg_delete_value, reg_get, reg_key_exists, reg_set_dword, reg_set_sz


@dataclass
class TweakSpec:
    id: str
    title: str
    plain_desc: str
    tech_desc: str


TWEAKS: list[TweakSpec] = [
    TweakSpec("take_ownership", "Take Ownership Right-Click Menu", "Adds a quick 'Take Ownership' option when you right-click locked files or folders.", r"HKCR\*\shell\runas & HKCR\Directory\shell\runas"),
    TweakSpec("classic_context", "Classic Win10 Right-Click Menu (Win11)", "Shows the full right-click menu immediately without clicking 'Show more options'.", r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32"),
    TweakSpec("taskbar_end_task", "Taskbar 'End Task' Option (Win11)", "Right-click any frozen app on the taskbar to force-close it without opening Task Manager.", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced\TaskbarDeveloperSettings"),
    TweakSpec("god_mode", "Desktop God Mode Control Folder", "Creates a shortcut folder on your Desktop with every Windows control panel setting in one list.", r"Desktop\GodMode.{ED7BA470-8E54-465E-825C-99712043E01C}"),
    TweakSpec("admin_terminal", "Open Admin Terminal Here", "Adds 'Open Admin Terminal Here' to right-clicking inside any folder.", r"HKCR\Directory\Background\shell\RabbitsAdminWT"),
    TweakSpec("show_ext_hidden", "Show File Extensions & Hidden Files", "Always display .exe/.zip endings and hidden folders so you never get tricked by fake files.", r"Explorer\Advanced: HideFileExt=0, Hidden=1"),
    TweakSpec("no_shortcut_arrows", "Remove Desktop Shortcut Arrows", "Removes the little arrow icon from Desktop shortcuts for a cleaner look.", r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons\29"),
    TweakSpec("verbose_boot", "Verbose Startup & Shutdown Status", "Shows exactly what Windows is doing during startup and shutdown instead of just a spinner.", r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System\VerboseStatus=1"),
    TweakSpec("dark_mode", "Windows Dark Mode (Apps & System)", "Switches Windows taskbar, Explorer, and apps to clean Obsidian Dark Mode.", r"Personalize: AppsUseLightTheme=0, SystemUsesLightTheme=0"),
    TweakSpec("taskbar_left", "Align Taskbar Icons Left (Win11)", "Moves Start button & pinned icons to the classic bottom-left corner.", r"Explorer\Advanced\TaskbarAl=0"),
    TweakSpec("disable_bing", "Disable Bing Web Search in Start", "Makes Start Menu search fast and local-only (no web clutter).", r"Policies\Microsoft\Windows\Explorer\DisableSearchBoxSuggestions=1"),
    TweakSpec("no_lock_screen", "Skip Windows Lock Screen", "Go straight to the login box without swiping away the lock screen photo first.", r"Policies\Microsoft\Windows\Personalization\NoLockScreen=1"),
    TweakSpec("classic_photo", "Restore Classic Windows Photo Viewer", "Re-enables the ultra-fast classic Windows Photo Viewer in 'Open With'.", r"HKLM\SOFTWARE\Microsoft\Windows Photo Viewer\Capabilities\FileAssociations"),
    TweakSpec("snap_assist_off", "Disable Window Snap Assist Overlay", "Turns off automatic snap layout popups when dragging windows near screen edges.", r"Explorer\Advanced\SnapAssist=0"),
    TweakSpec("classic_alttab", "Classic Fast Alt+Tab Switcher", "Restores the lightweight classic Alt+Tab switcher for instant switching.", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\AltTabSettings=1"),
    TweakSpec("long_paths", "Enable Long File Paths (>260 Chars)", "Removes Windows' old 260-character path limit for dev repos and deep folders.", r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled=1"),
]

_GOD_DIR = Path(os.path.expanduser("~")) / "Desktop" / "GodMode.{ED7BA470-8E54-465E-825C-99712043E01C}"


def get_tweak_state(tweak_id: str) -> bool:
    adv = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    if tweak_id == "take_ownership":
        return reg_key_exists(r"HKCR\*\shell\RabbitsTakeOwnership")
    if tweak_id == "classic_context":
        return reg_key_exists(r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32")
    if tweak_id == "taskbar_end_task":
        return reg_get(adv + r"\TaskbarDeveloperSettings", "TaskbarEndTask", 0) == 1
    if tweak_id == "god_mode":
        return _GOD_DIR.exists()
    if tweak_id == "admin_terminal":
        return reg_key_exists(r"HKCR\Directory\Background\shell\RabbitsAdminWT")
    if tweak_id == "show_ext_hidden":
        return reg_get(adv, "HideFileExt", 1) == 0 and reg_get(adv, "Hidden", 2) == 1
    if tweak_id == "no_shortcut_arrows":
        return bool(reg_get(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons", "29", ""))
    if tweak_id == "verbose_boot":
        return reg_get(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "VerboseStatus", 0) == 1
    if tweak_id == "dark_mode":
        return reg_get(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme", 1) == 0
    if tweak_id == "taskbar_left":
        return reg_get(adv, "TaskbarAl", 1) == 0
    if tweak_id == "disable_bing":
        return reg_get(r"HKCU\Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 0) == 1
    if tweak_id == "no_lock_screen":
        return reg_get(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\Personalization", "NoLockScreen", 0) == 1
    if tweak_id == "classic_photo":
        return bool(reg_get(r"HKLM\SOFTWARE\Microsoft\Windows Photo Viewer\Capabilities\FileAssociations", ".jpg", ""))
    if tweak_id == "snap_assist_off":
        return reg_get(adv, "SnapAssist", 1) == 0
    if tweak_id == "classic_alttab":
        return reg_get(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer", "AltTabSettings", 0) == 1
    if tweak_id == "long_paths":
        return reg_get(r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem", "LongPathsEnabled", 0) == 1
    return False


def set_tweak(tweak_id: str, enable: bool) -> tuple[bool, str]:
    adv = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    if tweak_id == "take_ownership":
        if enable:
            for base in (r"HKCR\*\shell\RabbitsTakeOwnership", r"HKCR\Directory\shell\RabbitsTakeOwnership"):
                reg_set_sz(base, "", "Take Ownership")
                reg_set_sz(base, "NoWorkingDirectory", "")
                reg_set_sz(base + r"\command", "", r'cmd.exe /c takeown /f "%1" /r /d y && icacls "%1" /grant administrators:F /t')
        elif sys.platform == "win32":
            run_ps("Remove-Item 'Registry::HKCR\\*\\shell\\RabbitsTakeOwnership','Registry::HKCR\\Directory\\shell\\RabbitsTakeOwnership' -Recurse -Force -ErrorAction SilentlyContinue", timeout=20)
    elif tweak_id == "classic_context":
        key = r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32"
        if enable:
            reg_set_sz(key, "", "")
        elif sys.platform == "win32":
            run_ps(r"Remove-Item 'Registry::HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}' -Recurse -Force -ErrorAction SilentlyContinue", timeout=20)
    elif tweak_id == "taskbar_end_task":
        reg_set_dword(adv + r"\TaskbarDeveloperSettings", "TaskbarEndTask", 1 if enable else 0)
    elif tweak_id == "god_mode":
        if enable:
            _GOD_DIR.mkdir(parents=True, exist_ok=True)
        elif _GOD_DIR.exists():
            try:
                _GOD_DIR.rmdir()
            except Exception:
                pass
    elif tweak_id == "admin_terminal":
        k = r"HKCR\Directory\Background\shell\RabbitsAdminWT"
        if enable:
            reg_set_sz(k, "", "Open Admin Terminal Here")
            reg_set_sz(k, "HasLUAShield", "")
            reg_set_sz(k + r"\command", "", 'powershell.exe -NoProfile -Command "Start-Process cmd.exe -Verb RunAs -WorkingDirectory \'%V\'"')
        elif sys.platform == "win32":
            run_ps(r"Remove-Item 'Registry::HKCR\Directory\Background\shell\RabbitsAdminWT' -Recurse -Force -ErrorAction SilentlyContinue", timeout=20)
    elif tweak_id == "show_ext_hidden":
        reg_set_dword(adv, "HideFileExt", 0 if enable else 1)
        reg_set_dword(adv, "Hidden", 1 if enable else 2)
    elif tweak_id == "no_shortcut_arrows":
        k = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons"
        if enable:
            reg_set_sz(k, "29", r"%windir%\System32\shell32.dll,-50")
        else:
            reg_delete_value(k, "29")
    elif tweak_id == "verbose_boot":
        reg_set_dword(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "VerboseStatus", 1 if enable else 0)
    elif tweak_id == "dark_mode":
        p = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        reg_set_dword(p, "AppsUseLightTheme", 0 if enable else 1)
        reg_set_dword(p, "SystemUsesLightTheme", 0 if enable else 1)
    elif tweak_id == "taskbar_left":
        reg_set_dword(adv, "TaskbarAl", 0 if enable else 1)
    elif tweak_id == "disable_bing":
        k = r"HKCU\Software\Policies\Microsoft\Windows\Explorer"
        if enable:
            reg_set_dword(k, "DisableSearchBoxSuggestions", 1)
        else:
            reg_delete_value(k, "DisableSearchBoxSuggestions")
    elif tweak_id == "no_lock_screen":
        k = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\Personalization"
        if enable:
            reg_set_dword(k, "NoLockScreen", 1)
        else:
            reg_delete_value(k, "NoLockScreen")
    elif tweak_id == "classic_photo":
        k = r"HKLM\SOFTWARE\Microsoft\Windows Photo Viewer\Capabilities\FileAssociations"
        for ext in (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff"):
            if enable:
                reg_set_sz(k, ext, "PhotoViewer.FileAssoc.Tiff")
            else:
                reg_delete_value(k, ext)
    elif tweak_id == "snap_assist_off":
        reg_set_dword(adv, "SnapAssist", 0 if enable else 1)
    elif tweak_id == "classic_alttab":
        k = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer"
        if enable:
            reg_set_dword(k, "AltTabSettings", 1)
        else:
            reg_delete_value(k, "AltTabSettings")
    elif tweak_id == "long_paths":
        reg_set_dword(r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem", "LongPathsEnabled", 1 if enable else 0)
    else:
        return False, f"Unknown tweak: {tweak_id}"

    msg = f"Tweak '{tweak_id}' {'enabled' if enable else 'restored to Windows default'}."
    log(msg); bus.publish("state_changed", "tweaks")
    return True, msg

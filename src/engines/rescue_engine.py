"""4-Layer 'Zero-Brick' Emergency Recovery Engine for Rabbit's WinForge X (Obsidian Edition).

Layer 1: Live Crash Watchdog & Build-Fingerprint Shield + Shell Hook Conflict Detector.
Layer 2: Built-In Windows Startup Menu Safe Boot Entry (bcdedit) + WinRE (reagentc) Health Check.
Layer 3: Self-Contained Offline USB & WinRE Rescue Kit (WinForgeX-Rescue.cmd + RESCUE_INSTRUCTIONS.txt)
         that mounts offline registry hives from WinRE / USB Command Prompt and restores stock Windows.
Layer 4: Forced Pre-Flight Safety Backup Gate before Tier 2 visual transformations.
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from src.core.event_bus import bus
from src.core.logger import log
from src.core.os_detect import SystemProfile, detect_system_profile
from src.core.paths import backups_dir, config_file_path, data_path, system_drive, user_work_dir
from src.core.subprocess_utils import ps_escape, run_cmd, run_ps, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_sz

WATCHDOG_RUN_NAME = "RabbitsWinForgeX_Watchdog"
HKCU_RUN_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"


def _read_settings() -> dict[str, Any]:
    cfg = config_file_path()
    if cfg.exists():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _write_settings(data: dict[str, Any]) -> None:
    config_file_path().write_text(json.dumps(data, indent=2), encoding="utf-8")


def watchdog_script_path() -> Path:
    d = user_work_dir() / "Rescue"
    d.mkdir(parents=True, exist_ok=True)
    return d / "WinForgeX_Watchdog.ps1"


def local_rescue_script_path() -> Path:
    return Path(system_drive() + "\\") / "WinForgeX_Rescue.cmd"


def generate_watchdog_script() -> str:
    """Lightweight login Crash Watchdog & Patch-Tuesday Build-Fingerprint Shield."""
    cfg_path = str(config_file_path())
    return (
        "# Rabbit's WinForge X — Live Explorer Crash Watchdog & Build-Fingerprint Shield\n"
        "$ErrorActionPreference = 'SilentlyContinue'\n"
        f"$cfgPath = '{ps_escape(cfg_path)}'\n"
        "$cv = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'\n"
        "$currentBuild = \"$($cv.CurrentBuildNumber).$($cv.UBR)\"\n"
        "$cfg = @{}\n"
        "if (Test-Path $cfgPath) { try { $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json } catch {} }\n"
        "$lastGood = if ($cfg.last_known_good_build) { [string]$cfg.last_known_good_build } else { '' }\n"
        "\n"
        "function Invoke-EmergencyPauseHooks($reason) {\n"
        "    Stop-Service 'Windhawk' -Force -ErrorAction SilentlyContinue\n"
        "    Set-Service 'Windhawk' -StartupType Manual -ErrorAction SilentlyContinue\n"
        "    Stop-Process -Name 'windhawk' -Force -ErrorAction SilentlyContinue\n"
        "    Stop-Process -Name 'StartMenu' -Force -ErrorAction SilentlyContinue\n"
        "    Remove-Item 'HKCU:\\Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}' -Recurse -Force -ErrorAction SilentlyContinue\n"
        "    Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon' -Name 'Shell' -Value 'explorer.exe' -Force -ErrorAction SilentlyContinue\n"
        "    if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }\n"
        "    Add-Type -AssemblyName PresentationFramework\n"
        "    [System.Windows.MessageBox]::Show(\n"
        "        \"Rabbit's WinForge X Safety Guard stepped in:`n`n$reason`n`nAll third-party desktop hooks were safely paused so your Windows desktop stays working. Open Rabbit's WinForge X whenever you are ready to re-enable them.\",\n"
        "        \"Rabbit's WinForge X — Automatic Crash Protection\",\n"
        "        'OK', 'Warning'\n"
        "    ) | Out-Null\n"
        "}\n"
        "\n"
        "if ($lastGood -and ($lastGood -ne $currentBuild) -and ($cfg.win7_tier2_active -eq $true)) {\n"
        "    Invoke-EmergencyPauseHooks \"Windows Update changed your system build ($lastGood -> $currentBuild). Visual hooks were paused automatically so Patch Tuesday cannot break your desktop.\"\n"
        "    exit 0\n"
        "}\n"
        "\n"
        "$crashes = 0\n"
        "$lastPid = $null\n"
        "for ($i = 0; $i -lt 15; $i++) {\n"
        "    $exp = Get-Process explorer -ErrorAction SilentlyContinue | Select-Object -First 1\n"
        "    if (-not $exp) {\n"
        "        $crashes++\n"
        "    } elseif ($lastPid -and ($exp.Id -ne $lastPid)) {\n"
        "        $crashes++\n"
        "    }\n"
        "    if ($exp) { $lastPid = $exp.Id }\n"
        "    if ($crashes -ge 2) {\n"
        "        Invoke-EmergencyPauseHooks \"Windows Explorer crashed twice within 30 seconds of signing in.\"\n"
        "        exit 0\n"
        "    }\n"
        "    Start-Sleep -Seconds 2\n"
        "}\n"
    )


def stamp_known_good_build(prof: SystemProfile | None = None) -> str:
    p = prof or detect_system_profile()
    fp = f"{p.build}.{p.ubr}"
    data = _read_settings()
    data["last_known_good_build"] = fp
    data["build_stamped_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    _write_settings(data)
    log(f"Stamped known-good Build-Fingerprint: {fp}")
    return fp


def is_watchdog_armed() -> bool:
    val = str(reg_get(HKCU_RUN_KEY, WATCHDOG_RUN_NAME, "") or "")
    return bool(val) and watchdog_script_path().exists()


def set_crash_watchdog(enable: bool, prof: SystemProfile | None = None) -> tuple[bool, str]:
    wp = watchdog_script_path()
    if enable:
        wp.write_text(generate_watchdog_script(), encoding="utf-8")
        fp = stamp_known_good_build(prof)
        cmd = f'powershell.exe -WindowStyle Hidden -NoProfile -ExecutionPolicy Bypass -File "{str(wp)}"'
        reg_set_sz(HKCU_RUN_KEY, WATCHDOG_RUN_NAME, cmd)
        msg = f"Crash Watchdog & Build-Fingerprint Shield ARMED (Known-Good Build: {fp})."
    else:
        reg_delete_value(HKCU_RUN_KEY, WATCHDOG_RUN_NAME)
        msg = "Crash Watchdog removed from login startup."
    log(msg)
    bus.publish("state_changed", "rescue")
    return True, msg


def detect_shell_hook_conflicts() -> tuple[bool, list[str], str]:
    found: list[str] = []
    if sys.platform != "win32":
        return False, [], "No conflicting taskbar hook engines detected."

    pf = Path(os.environ.get("ProgramW6432") or os.environ.get("ProgramFiles") or r"C:\Program Files")
    if (pf / "ExplorerPatcher").exists() or (Path(os.environ.get("SystemRoot", r"C:\Windows")) / "dxgi.dll").exists():
        found.append("ExplorerPatcher")
    if (pf / "Windhawk").exists() or (Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Windhawk").exists():
        found.append("Windhawk")
    if (pf / "Open-Shell").exists():
        found.append("Open-Shell")
    if (pf / "StartAllBack").exists():
        found.append("StartAllBack")

    has_conflict = "ExplorerPatcher" in found and ("Windhawk" in found or "StartAllBack" in found)
    if has_conflict:
        msg = (
            f"CONFLICT DETECTED: {' + '.join(found)} are both installed! "
            "Never run ExplorerPatcher taskbar hooks alongside Windhawk/StartAllBack — uninstall one to prevent desktop crashes."
        )
    elif found:
        msg = f"Safe setup detected ({', '.join(found)}). Zero hook conflicts."
    else:
        msg = "Clean stock Windows shell detected. Zero hook conflicts."
    return has_conflict, found, msg


def check_winre_status() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Windows Recovery Environment (WinRE): Enabled (Preview)"
    rc, out, err = run_cmd([sys_tool("reagentc.exe"), "/info"], timeout=25)
    txt = out or err
    enabled = "enabled" in txt.lower()
    summary = "WinRE Recovery Environment: ENABLED & Ready" if enabled else "WinRE appears DISABLED — click 'Enable WinRE' or create a Rescue USB!"
    return enabled, f"{summary}\n{txt[:360]}"


def enable_winre() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "WinRE enabled (preview)."
    rc, out, err = run_cmd([sys_tool("reagentc.exe"), "/enable"], timeout=30)
    return (rc == 0), (out or err or "WinRE command completed.")


def has_boot_menu_rescue_entry() -> bool:
    return bool(_read_settings().get("bcd_rescue_guid"))


def add_boot_menu_rescue_entry() -> tuple[bool, str]:
    if sys.platform != "win32":
        data = _read_settings()
        data["bcd_rescue_guid"] = "{preview-guid}"
        _write_settings(data)
        return True, "Added 'Rabbit's WinForge X - Safe Boot Recovery' to Boot Menu (preview)."

    existing = _read_settings().get("bcd_rescue_guid")
    if existing:
        return True, f"Safe Boot Recovery entry is already in your Windows Boot Menu ({existing})."

    bcd = sys_tool("bcdedit.exe")
    rc, out, err = run_cmd([bcd, "/copy", "{current}", "/d", "Rabbit's WinForge X - Safe Boot Recovery"], timeout=30)
    if rc != 0:
        return False, f"Could not add Boot Menu entry: {err or out}"

    start, end = out.find("{"), out.find("}")
    guid = out[start : end + 1] if (start != -1 and end > start) else ""
    if not guid:
        return False, f"Copied boot entry, but could not parse GUID:\n{out}"

    run_cmd([bcd, "/set", guid, "safeboot", "minimal"], timeout=20)
    run_cmd([bcd, "/timeout", "6"], timeout=20)

    data = _read_settings()
    data["bcd_rescue_guid"] = guid
    _write_settings(data)
    msg = (
        f"Added 'Rabbit's WinForge X - Safe Boot Recovery' ({guid}) to your Windows Startup Menu!\n"
        "You now get a 6-second menu at boot to jump straight into Safe Mode even without a USB stick."
    )
    log(msg)
    bus.publish("state_changed", "rescue")
    return True, msg


def remove_boot_menu_rescue_entry() -> tuple[bool, str]:
    data = _read_settings()
    guid = str(data.get("bcd_rescue_guid") or "")
    if not guid:
        return True, "No WinForge X Boot Menu entry was registered."
    if sys.platform == "win32" and guid != "{preview-guid}":
        run_cmd([sys_tool("bcdedit.exe"), "/delete", guid], timeout=25)
    data.pop("bcd_rescue_guid", None)
    _write_settings(data)
    msg = f"Removed WinForge X Safe Boot entry ({guid}) from the Windows Startup Menu."
    log(msg)
    bus.publish("state_changed", "rescue")
    return True, msg


def generate_offline_rescue_cmd() -> str:
    src = data_path("WinForgeX-Rescue.cmd")
    if src.exists():
        return src.read_text(encoding="utf-8")
    return "@echo off\necho Rescue template missing.\npause\n"


def generate_rescue_instructions_txt() -> str:
    return (
        "RABBIT'S WINFORGE X (OBSIDIAN EDITION) — EMERGENCY USB & WINRE RESCUE GUIDE\n"
        "===========================================================================\n\n"
        "IF YOUR PC EVER FAILS TO REACH THE WINDOWS DESKTOP (BLACK SCREEN / LOOP):\n\n"
        "OPTION 1 — BUILT-IN WINDOWS RECOVERY (NO USB NEEDED):\n"
        "1. Turn your PC on. If Windows fails to start twice (or hold Shift while clicking\n"
        "   Restart), Windows opens the blue 'Choose an option' screen.\n"
        "2. Click: Troubleshoot -> Advanced options -> Command Prompt.\n"
        "3. Type:\n"
        "      C:\\WinForgeX_Rescue.cmd\n"
        "   and press Enter! (If C: is not your Windows drive in WinRE, try D:\\WinForgeX_Rescue.cmd.)\n"
        "4. Follow the prompt, then type: wpeutil reboot\n\n"
        "OPTION 2 — USING THIS EMERGENCY RESCUE USB STICK:\n"
        "1. Plug this USB stick into the PC and open Command Prompt inside Windows Recovery\n"
        "   (Troubleshoot -> Advanced options -> Command Prompt) OR boot from any Windows\n"
        "   10/11 Install USB and press Shift + F10 to open Command Prompt.\n"
        "2. Find this USB drive letter (usually D:, E:, or F:) by typing:\n"
        "      dir E:\\WinForgeX-Rescue.cmd\n"
        "3. Run it by typing:\n"
        "      E:\\WinForgeX-Rescue.cmd\n"
        "4. It automatically finds your Windows drive, loads the offline registry, pauses\n"
        "   all third-party UI hooks/services, restores your original hosts file, and\n"
        "   brings your desktop back WITHOUT deleting any personal files!\n\n"
        "OPTION 3 — SYSTEM RESTORE POINT:\n"
        "Inside Troubleshoot -> Advanced options -> System Restore, choose\n"
        "'Rabbits WinForge X Safety Backup' to roll back cleanly.\n"
    )


def write_local_rescue_kit() -> tuple[bool, Path]:
    content = generate_offline_rescue_cmd()
    instr = generate_rescue_instructions_txt()

    dl_rescue = user_work_dir() / "Rescue"
    dl_rescue.mkdir(parents=True, exist_ok=True)
    dl_cmd = dl_rescue / "WinForgeX-Rescue.cmd"
    dl_cmd.write_text(content, encoding="utf-8")
    (dl_rescue / "RESCUE_INSTRUCTIONS.txt").write_text(instr, encoding="utf-8")

    if sys.platform == "win32":
        try:
            root_cmd = local_rescue_script_path()
            root_cmd.write_text(content, encoding="utf-8")
            log(f"Wrote offline rescue kit -> {root_cmd}")
            return True, root_cmd
        except Exception as exc:
            log(f"Could not write root rescue script ({exc}); saved to {dl_cmd}", level="WARN")
    return True, dl_cmd


def list_removable_usb_drives() -> list[tuple[str, str]]:
    if sys.platform != "win32":
        return [("E:\\", "E:\\ (Demo USB Stick — 16 GB Free)")]
    ps = (
        "Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=2' | ForEach-Object { "
        "$gb = [math]::Round($_.FreeSpace / 1GB, 1); "
        "\"$($_.DeviceID)\\|$($_.DeviceID)\\ ($($_.VolumeName) - $gb GB free)\" }"
    )
    rc, out, _ = run_ps(ps, timeout=15)
    drives: list[tuple[str, str]] = []
    if rc == 0 and out:
        for line in out.splitlines():
            if "|" in line:
                root, desc = line.split("|", 1)
                drives.append((root.strip(), desc.strip()))
    return drives


def create_emergency_rescue_usb(usb_root: Path) -> tuple[bool, str]:
    if not usb_root.exists():
        return False, f"Selected drive/folder not found: {usb_root}"
    try:
        (usb_root / "WinForgeX-Rescue.cmd").write_text(generate_offline_rescue_cmd(), encoding="utf-8")
        (usb_root / "RESCUE_INSTRUCTIONS.txt").write_text(generate_rescue_instructions_txt(), encoding="utf-8")
        usb_bak = usb_root / "WinForgeX_Backups"
        usb_bak.mkdir(parents=True, exist_ok=True)
        copied = 0
        for f in backups_dir().glob("*"):
            if f.is_file() and f.stat().st_size < 10 * 1024 * 1024:
                shutil.copy2(f, usb_bak / f.name)
                copied += 1
        write_local_rescue_kit()
        msg = (
            f"Emergency Rescue USB created cleanly on: {usb_root}\n\n"
            f"Files written:\n"
            f"• {usb_root / 'WinForgeX-Rescue.cmd'} (Offline WinRE & Safe Mode Rescue Tool)\n"
            f"• {usb_root / 'RESCUE_INSTRUCTIONS.txt'} (Step-by-step plain-English guide)\n"
            f"• {copied} backup file(s) copied into WinForgeX_Backups\\"
        )
        log(f"Created Emergency Rescue USB at {usb_root}")
        bus.publish("state_changed", "rescue")
        return True, msg
    except Exception as exc:
        return False, f"Could not write Rescue USB: {exc}"


def get_rescue_readiness() -> dict[str, Any]:
    has_conflict, tools, conflict_msg = detect_shell_hook_conflicts()
    cfg = _read_settings()
    local_ok = local_rescue_script_path().exists() or (user_work_dir() / "Rescue" / "WinForgeX-Rescue.cmd").exists()
    return {
        "watchdog_armed": is_watchdog_armed(),
        "boot_menu_added": has_boot_menu_rescue_entry(),
        "local_rescue_ready": local_ok,
        "known_good_build": str(cfg.get("last_known_good_build") or "Not Stamped Yet"),
        "has_conflict": has_conflict,
        "installed_hooks": tools,
        "conflict_msg": conflict_msg,
    }

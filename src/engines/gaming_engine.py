"""Gaming Command Center Engine — FPS Switches, Shader Cleaner, DirectStorage/ReBAR & Launcher Repairs."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from src.core.event_bus import bus
from src.core.logger import log
from src.core.subprocess_utils import run_ps, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword, reg_set_sz

GAME_BAR = r"HKCU\Software\Microsoft\GameBar"
GAME_DVR = r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR"
GAME_CFG = r"HKCU\System\GameConfigStore"
GFX_DRV = r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
DIRECTX_USR = r"HKCU\Software\Microsoft\DirectX\UserGpuPreferences"
DWM_KEY = r"HKLM\SOFTWARE\Microsoft\Windows\Dwm"
HVCI_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity"
MOUSE_KEY = r"HKCU\Control Panel\Mouse"


def get_gaming_states() -> dict[str, bool]:
    return {
        "game_mode": reg_get(GAME_BAR, "AutoGameModeEnabled", 1) == 1,
        "hags": reg_get(GFX_DRV, "HwSchMode", 1) == 2,
        "windowed_opt": "SwapEffectUpgradeEnable=1" in str(reg_get(DIRECTX_USR, "DirectXUserGlobalSettings", "")),
        "mpo_disabled": reg_get(DWM_KEY, "OverlayTestMode", 0) == 5,
        "vbs_off": reg_get(HVCI_KEY, "Enabled", 1) == 0,
        "gamebar_off": reg_get(GAME_DVR, "AppCaptureEnabled", 1) == 0,
        "mouse_accel_off": str(reg_get(MOUSE_KEY, "MouseSpeed", "1")) == "0",
    }


def toggle_game_mode(enable: bool) -> tuple[bool, str]:
    reg_set_dword(GAME_BAR, "AutoGameModeEnabled", 1 if enable else 0)
    reg_set_dword(GAME_BAR, "AllowAutoGameMode", 1 if enable else 0)
    msg = f"Windows Game Mode turned {'ON' if enable else 'OFF'}."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_hags(enable: bool) -> tuple[bool, str]:
    reg_set_dword(GFX_DRV, "HwSchMode", 2 if enable else 1)
    msg = f"Hardware-Accelerated GPU Scheduling (HAGS) set to {'ON' if enable else 'OFF'} (restart PC to apply)."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_windowed_optimizations(enable: bool) -> tuple[bool, str]:
    cur = str(reg_get(DIRECTX_USR, "DirectXUserGlobalSettings", ""))
    parts = [p for p in cur.split(";") if p and not p.startswith("SwapEffectUpgradeEnable=")]
    parts.append(f"SwapEffectUpgradeEnable={1 if enable else 0}")
    reg_set_sz(DIRECTX_USR, "DirectXUserGlobalSettings", ";".join(parts) + ";")
    msg = f"Windowed Game Optimizations turned {'ON' if enable else 'OFF'}."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_disable_mpo(disable_mpo: bool) -> tuple[bool, str]:
    if disable_mpo:
        reg_set_dword(DWM_KEY, "OverlayTestMode", 5)
        msg = "Disabled MPO (Multi-Plane Overlay = 5) to fix GPU flicker & alt-tab stutter (restart PC)."
    else:
        reg_delete_value(DWM_KEY, "OverlayTestMode")
        msg = "Restored default Windows MPO behavior."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_vbs_gaming_boost(disable_vbs: bool) -> tuple[bool, str]:
    if disable_vbs:
        reg_set_dword(HVCI_KEY, "Enabled", 0)
        msg = "Turned OFF Memory Integrity (VBS/HVCI) for max gaming FPS (restart PC). Note: slightly lowers kernel isolation."
    else:
        reg_set_dword(HVCI_KEY, "Enabled", 1)
        msg = "Turned ON Memory Integrity (VBS/HVCI) for stronger Windows security (restart PC)."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_gamebar_dvr(disable: bool) -> tuple[bool, str]:
    if disable:
        reg_set_dword(GAME_DVR, "AppCaptureEnabled", 0)
        reg_set_dword(GAME_CFG, "GameDVR_Enabled", 0)
        reg_set_dword(GAME_BAR, "UseNexusForGameBarEnabled", 0)
        msg = "Disabled Game Bar & background DVR recording capture."
    else:
        reg_set_dword(GAME_DVR, "AppCaptureEnabled", 1)
        reg_set_dword(GAME_CFG, "GameDVR_Enabled", 1)
        reg_set_dword(GAME_BAR, "UseNexusForGameBarEnabled", 1)
        msg = "Re-enabled Game Bar & DVR capture."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def toggle_mouse_acceleration(disable_accel: bool) -> tuple[bool, str]:
    if disable_accel:
        reg_set_sz(MOUSE_KEY, "MouseSpeed", "0")
        reg_set_sz(MOUSE_KEY, "MouseThreshold1", "0")
        reg_set_sz(MOUSE_KEY, "MouseThreshold2", "0")
        msg = "Disabled Mouse Acceleration (raw 1:1 aim). Sign out or restart to apply everywhere."
    else:
        reg_set_sz(MOUSE_KEY, "MouseSpeed", "1")
        reg_set_sz(MOUSE_KEY, "MouseThreshold1", "6")
        reg_set_sz(MOUSE_KEY, "MouseThreshold2", "10")
        msg = "Restored default Windows Pointer Precision."
    log(msg); bus.publish("state_changed", "gaming")
    return True, msg


def clean_shader_caches() -> tuple[bool, str]:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        local / "D3DSCache",
        local / "NVIDIA" / "DXCache",
        local / "NVIDIA" / "GLCache",
        local / "AMD" / "DxCache",
        local / "AMD" / "GLCache",
        local / "Intel" / "ShaderCache",
    ]
    deleted_files = 0
    for folder in candidates:
        if folder.exists():
            for item in folder.rglob("*"):
                if item.is_file():
                    try:
                        item.unlink()
                        deleted_files += 1
                    except Exception:
                        pass
    msg = f"Cleaned {deleted_files} cached GPU & DirectX shader files."
    log(msg)
    return True, msg


def check_directstorage_and_rebar() -> str:
    if sys.platform != "win32":
        return "DirectStorage: Supported (NVMe + Win11)\nResizable BAR: Check in GPU Control Panel / BIOS"
    ps = (
        "$nvme = Get-PhysicalDisk | Where-Object { $_.BusType -eq 'NVMe' } | Select-Object -ExpandProperty FriendlyName\n"
        "$gpu = (Get-CimInstance Win32_VideoController | Select-Object -First 1).Name\n"
        "$rebar = (Get-PnpDeviceProperty -InstanceId (Get-PnpDevice -Class Display | Select-Object -First 1).InstanceId -ErrorAction SilentlyContinue | Measure-Object).Count\n"
        "\"GPU: $gpu`nNVMe Drives (DirectStorage Ready): $(if ($nvme) { $nvme -join ', ' } else { 'No NVMe detected' })`nResizable BAR Tip: Confirm 'Above 4G Decoding' + 'Re-Size BAR' are Enabled in BIOS & GPU Control Panel.\"\n"
    )
    _, out, err = run_ps(ps, timeout=25)
    return out or err or "Could not query hardware."


def repair_xbox_and_gaming_services() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Xbox & Gaming Services repair simulated (preview)."
    ps = (
        "Get-AppxPackage *gamingservices* -AllUsers | Remove-AppxPackage -AllUsers -ErrorAction SilentlyContinue; "
        "foreach ($s in @('XblAuthManager','XblGameSave','XboxGipSvc','XboxNetApiSvc')) { Set-Service $s -StartupType Manual -ErrorAction SilentlyContinue; Start-Service $s -ErrorAction SilentlyContinue }; "
        "Start-Process 'ms-windows-store://pdp/?productid=9MWPM2CQNLHN'"
    )
    run_ps(ps, timeout=60)
    msg = "Reset Xbox services & opened Microsoft Store to reinstall fresh Gaming Services."
    log(msg)
    return True, msg


def clear_steam_cache() -> tuple[bool, str]:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    target = local / "Steam" / "htmlcache"
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
        return True, "Cleared Steam browser & store web cache cleanly."
    return True, "Steam htmlcache folder was already clean."


def clear_epic_webcache() -> tuple[bool, str]:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    saved = local / "EpicGamesLauncher" / "Saved"
    cleared = 0
    if saved.exists():
        for p in saved.glob("webcache*"):
            shutil.rmtree(p, ignore_errors=True)
            cleared += 1
    return True, f"Cleared {cleared} Epic Games Launcher webcache folder(s)."


def open_controller_panel() -> str:
    if sys.platform == "win32":
        subprocess.Popen([sys_tool("control.exe"), "joy.cpl"])
    return "Opened Windows Game Controller Calibration (joy.cpl)."

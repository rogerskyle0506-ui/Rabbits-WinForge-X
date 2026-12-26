"""Extreme Speed, Latency, Startup Manager, Safe Services & Network Engine (Section 4)."""

from __future__ import annotations

import json
import sys

from src.core.event_bus import bus
from src.core.logger import log
from src.core.subprocess_utils import ps_escape, run_cmd, run_ps, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword

DO_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization"
BG_APPS = r"HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
VISUAL_FX = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
MM_PROF = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
POWER_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\Power"

SAFE_SERVICES = [
    ("SysMain", "SysMain (Superfetch)", "Preloads apps into RAM — safe to disable on fast SSDs if disk spikes occur."),
    ("DiagTrack", "Connected User Experiences & Telemetry", "Sends Windows usage telemetry back to Microsoft."),
    ("WSearch", "Windows Search Indexing", "Indexes files in the background (disable only if you use Everything Search)."),
    ("Fax", "Windows Fax Service", "Legacy dial-up fax service unused on modern PCs."),
    ("RetailDemo", "Retail Demo Service", "Store display kiosk mode unused on home PCs."),
    ("MapsBroker", "Downloaded Maps Manager", "Background offline maps updater."),
]


def get_performance_states() -> dict[str, bool]:
    return {
        "hibernation_off": reg_get(POWER_KEY, "HibernateEnabled", 1) == 0,
        "delivery_opt_off": reg_get(DO_POL, "DODownloadMode", 1) == 0,
        "bg_apps_off": reg_get(BG_APPS, "GlobalUserDisabled", 0) == 1,
        "visual_perf": reg_get(VISUAL_FX, "VisualFXSetting", 0) == 2,
        "net_throttle_off": reg_get(MM_PROF, "NetworkThrottlingIndex", 10) == 0xFFFFFFFF,
    }


def set_ultimate_power_plan(enable: bool) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Power plan updated (preview mode)."
    if enable:
        run_cmd([sys_tool("powercfg.exe"), "-duplicatescheme", "e9a42b02-d5df-448d-aa00-03f14749eb61"], timeout=20)
        rc, out, _ = run_cmd([sys_tool("powercfg.exe"), "/list"], timeout=20)
        guid = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
        for line in out.splitlines():
            if "ultimate performance" in line.lower():
                parts = line.split()
                for p in parts:
                    if len(p) == 36 and p.count("-") == 4:
                        guid = p
                        break
        run_cmd([sys_tool("powercfg.exe"), "/setactive", guid], timeout=20)
        # Unpark CPU cores (set min parked cores to 100%)
        run_cmd([sys_tool("powercfg.exe"), "-setacvalueindex", "scheme_current", "sub_processor", "CPMINCORES", "100"], timeout=20)
        run_cmd([sys_tool("powercfg.exe"), "/setactive", "scheme_current"], timeout=20)
        msg = "Activated Ultimate Performance Power Plan & unparked CPU cores."
    else:
        run_cmd([sys_tool("powercfg.exe"), "/setactive", "381b4222-f694-41f0-9685-ff5bb260df2e"], timeout=20)
        msg = "Restored Balanced Power Plan."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def set_hibernation(disable: bool) -> tuple[bool, str]:
    if sys.platform == "win32":
        run_cmd([sys_tool("powercfg.exe"), "-h", "off" if disable else "on"], timeout=20)
    msg = "Disabled Hibernation (freed several GB on C: drive)." if disable else "Re-enabled Windows Hibernation."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def toggle_ntfs_last_access(disable_updates: bool) -> tuple[bool, str]:
    if sys.platform == "win32":
        run_cmd([sys_tool("fsutil.exe"), "behavior", "set", "disablelastaccess", "1" if disable_updates else "0"], timeout=20)
    msg = "Turned off NTFS Last-Access timestamp writes (reduces SSD wear)." if disable_updates else "Restored default NTFS Last-Access tracking."
    log(msg)
    return True, msg


def run_ssd_trim() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "SSD TRIM completed (preview mode)."
    rc, out, err = run_ps("Optimize-Volume -DriveLetter ($env:SystemDrive.TrimEnd(':')) -ReTrim -Verbose", timeout=120)
    msg = "SSD TRIM completed cleanly on C: drive." if rc == 0 else f"TRIM returned notice: {err or out}"
    log(msg)
    return rc == 0, msg


def toggle_delivery_optimization(disable: bool) -> tuple[bool, str]:
    if disable:
        reg_set_dword(DO_POL, "DODownloadMode", 0)
        msg = "Disabled Windows Update P2P bandwidth sharing (Delivery Optimization)."
    else:
        reg_delete_value(DO_POL, "DODownloadMode")
        msg = "Restored default Delivery Optimization."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def toggle_background_apps(disable: bool) -> tuple[bool, str]:
    if disable:
        reg_set_dword(BG_APPS, "GlobalUserDisabled", 1)
        msg = "Turned off unneeded UWP Background Apps."
    else:
        reg_set_dword(BG_APPS, "GlobalUserDisabled", 0)
        msg = "Re-enabled UWP Background Apps."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def toggle_visual_effects_speed(speed_mode: bool) -> tuple[bool, str]:
    if speed_mode:
        reg_set_dword(VISUAL_FX, "VisualFXSetting", 2)
        msg = "Set Visual Effects to Best Performance (snappier windows & menus)."
    else:
        reg_set_dword(VISUAL_FX, "VisualFXSetting", 0)
        msg = "Restored Windows default Visual Effects."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def apply_preset(preset: str) -> tuple[bool, str]:
    if preset == "safe":
        toggle_delivery_optimization(True)
        toggle_background_apps(True)
        toggle_ntfs_last_access(True)
        return True, "Applied Safe Speed Preset (P2P off, background apps trimmed, SSD writes reduced)."
    if preset == "extreme":
        set_ultimate_power_plan(True)
        set_hibernation(True)
        toggle_delivery_optimization(True)
        toggle_background_apps(True)
        toggle_ntfs_last_access(True)
        toggle_visual_effects_speed(True)
        toggle_network_throttling(True)
        return True, "Applied Extreme Gaming Desktop Preset!"
    if preset == "laptop":
        set_ultimate_power_plan(False)
        toggle_delivery_optimization(True)
        toggle_background_apps(True)
        toggle_ntfs_last_access(True)
        return True, "Applied Laptop Battery-Safe Preset (Balanced power kept, background bloat trimmed)."
    if preset == "restore":
        set_ultimate_power_plan(False)
        set_hibernation(False)
        toggle_delivery_optimization(False)
        toggle_background_apps(False)
        toggle_ntfs_last_access(False)
        toggle_visual_effects_speed(False)
        toggle_network_throttling(False)
        return True, "Restored all Performance tweaks back to Windows defaults."
    return False, f"Unknown preset: {preset}"


def list_startup_apps() -> list[dict[str, str]]:
    if sys.platform != "win32":
        return [{"scope": "HKCU", "name": "DemoApp", "command": r"C:\Program Files\Demo\demo.exe"}]
    ps = (
        "$items = @()\n"
        "foreach ($pair in @(@('HKCU','HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run'), @('HKLM','HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run'))) {\n"
        "    if (Test-Path $pair[1]) {\n"
        "        $p = Get-ItemProperty $pair[1] -ErrorAction SilentlyContinue\n"
        "        foreach ($prop in $p.PSObject.Properties) {\n"
        "            if ($prop.Name -notlike 'PS*') { $items += [PSCustomObject]@{ scope=$pair[0]; name=$prop.Name; command=[string]$prop.Value } }\n"
        "        }\n"
        "    }\n"
        "}\n"
        "$items | ConvertTo-Json -Compress\n"
    )
    rc, out, _ = run_ps(ps, timeout=25)
    if rc == 0 and out:
        try:
            parsed = json.loads(out)
            return parsed if isinstance(parsed, list) else [parsed]
        except Exception:
            pass
    return []


def remove_startup_app(scope: str, name: str) -> tuple[bool, str]:
    path = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run" if scope == "HKCU" else r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
    ok = reg_delete_value(path, name)
    msg = f"Removed '{name}' from Windows startup ({scope})." if ok else f"Could not remove '{name}'."
    log(msg)
    return ok, msg


def set_service_state(service_name: str, disable: bool) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, f"Service {service_name} updated (preview)."
    esc = ps_escape(service_name)
    if disable:
        ps = f"Stop-Service '{esc}' -Force -ErrorAction SilentlyContinue; Set-Service '{esc}' -StartupType Disabled"
    else:
        ps = f"Set-Service '{esc}' -StartupType Manual; Start-Service '{esc}' -ErrorAction SilentlyContinue"
    rc, _, err = run_ps(ps, timeout=30)
    msg = f"Service '{service_name}' {'disabled' if disable else 'restored to Manual'}." if rc == 0 else f"Service notice: {err}"
    log(msg)
    return rc == 0, msg


def set_dns_provider(provider: str) -> tuple[bool, str]:
    """Switch active network adapters to Cloudflare, Quad9, AdGuard DNS, or DHCP Reset."""
    dns_map = {
        "cloudflare": ("1.1.1.1", "1.0.0.1"),
        "quad9": ("9.9.9.9", "149.112.112.112"),
        "adguard": ("94.140.14.14", "94.140.15.15"),
    }
    if sys.platform != "win32":
        return True, f"DNS set to {provider} (preview)."
    if provider == "dhcp":
        ps = "Get-NetAdapter | Where-Object { $_.Status -eq 'Up' } | ForEach-Object { Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ResetServerAddresses }; ipconfig /flushdns"
        rc, _, err = run_ps(ps, timeout=30)
        msg = "DNS reset to automatic (DHCP) and cache flushed." if rc == 0 else f"DNS notice: {err}"
    elif provider in dns_map:
        p1, p2 = dns_map[provider]
        ps = (
            f"$servers = @('{p1}','{p2}'); "
            "Get-NetAdapter | Where-Object { $_.Status -eq 'Up' } | ForEach-Object { "
            "Set-DnsClientServerAddress -InterfaceIndex $_.ifIndex -ServerAddresses $servers }; "
            "ipconfig /flushdns"
        )
        rc, _, err = run_ps(ps, timeout=30)
        msg = f"Switched active DNS to {provider.title()} ({p1} / {p2})." if rc == 0 else f"DNS notice: {err}"
    else:
        return False, "Unknown DNS provider."
    log(msg)
    return rc == 0, msg


def toggle_network_throttling(disable: bool) -> tuple[bool, str]:
    if disable:
        reg_set_dword(MM_PROF, "NetworkThrottlingIndex", 0xFFFFFFFF)
        reg_set_dword(MM_PROF, "SystemResponsiveness", 10)
        msg = "Disabled Windows Network Throttling Index for lower gaming/streaming latency."
    else:
        reg_set_dword(MM_PROF, "NetworkThrottlingIndex", 10)
        reg_set_dword(MM_PROF, "SystemResponsiveness", 20)
        msg = "Restored default Windows Network Throttling Index."
    log(msg)
    bus.publish("state_changed", "performance")
    return True, msg


def toggle_tcp_nagle(low_latency: bool) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "TCP/Nagle gaming tweak updated (preview)."
    val = "1" if low_latency else "0"
    ps = (
        "$base = 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces'\n"
        "Get-ChildItem $base | ForEach-Object {\n"
        f"    Set-ItemProperty -Path $_.PSPath -Name 'TcpAckFrequency' -Type DWord -Value {val} -ErrorAction SilentlyContinue\n"
        f"    Set-ItemProperty -Path $_.PSPath -Name 'TCPNoDelay' -Type DWord -Value {val} -ErrorAction SilentlyContinue\n"
        "}\n"
    )
    run_ps(ps, timeout=30)
    msg = "Enabled TCP/Nagle Low-Latency Gaming mode (TcpAckFrequency & TCPNoDelay)." if low_latency else "Restored default TCP/Nagle packet batching."
    log(msg)
    return True, msg


def reset_network_stack() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Network stack reset (preview)."
    for cmd in (["ipconfig", "/flushdns"], ["netsh", "winsock", "reset"], ["netsh", "int", "ip", "reset"]):
        run_cmd(cmd, timeout=30)
    msg = "Full Network Stack Reset complete (DNS flushed, Winsock & TCP/IP reset). Restart PC for full effect."
    log(msg)
    return True, msg

"""Accurate Windows 10, Windows 11 (24H2/25H2/26H1/26H2+), and future Windows 12 detection."""

from __future__ import annotations

import ctypes
import json
import platform
import sys
from dataclasses import dataclass, field

from src.core.subprocess_utils import run_ps


@dataclass
class SystemProfile:
    os_family: str = "Windows"
    display_version: str = "Unknown"
    edition: str = "Unknown"
    build: int = 0
    ubr: int = 0
    arch: str = "x64"
    is_admin: bool = False
    is_laptop: bool = False
    battery_percent: int | None = None
    tpm_present: bool = False
    tpm_version: str = "Unknown"
    secure_boot: bool = False
    bitlocker_status: str = "Unknown"
    cpu_name: str = "Unknown"
    ram_gb: float = 0.0
    notes: list[str] = field(default_factory=list)

    @property
    def summary_line(self) -> str:
        form = "Laptop" if self.is_laptop else "Desktop"
        return f"{self.os_family} {self.display_version} ({self.edition}) | Build {self.build}.{self.ubr} | {form}"


def is_user_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
    except Exception:
        return False


def classify_windows_family(product_name: str, build: int) -> str:
    pname = (product_name or "").lower()
    if "windows 12" in pname or build >= 28000:
        return "Windows 12"
    if build >= 22000 or "windows 11" in pname:
        return "Windows 11"
    if build >= 10240 or "windows 10" in pname:
        return "Windows 10"
    return product_name or "Windows"


def infer_display_version(build: int, reg_display: str) -> str:
    if reg_display:
        return reg_display
    if build >= 28000:
        return "Next-Gen"
    if build >= 26300:
        return "26H2+"
    if build >= 26200:
        return "25H2"
    if build >= 26100:
        return "24H2"
    if build >= 22631:
        return "23H2"
    if build >= 22621:
        return "22H2"
    if build >= 19045:
        return "22H2"
    return f"Build {build}"


def detect_system_profile() -> SystemProfile:
    prof = SystemProfile(arch=platform.machine() or "x64", is_admin=is_user_admin())
    if sys.platform != "win32":
        prof.os_family = "Windows 11"
        prof.display_version = "25H2"
        prof.edition = "Pro (Preview Mode)"
        prof.build = 26200
        prof.ram_gb = 16.0
        prof.tpm_present = True
        prof.tpm_version = "2.0 Ready"
        prof.secure_boot = True
        return prof

    ps_script = (
        "$ErrorActionPreference = 'SilentlyContinue'\n"
        "$cv = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'\n"
        "$cs = Get-CimInstance Win32_ComputerSystem\n"
        "$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name\n"
        "$bat = Get-CimInstance Win32_Battery | Select-Object -First 1\n"
        "$tpm = Get-Tpm\n"
        "$sb = $false\n"
        "try { $sb = Confirm-SecureBootUEFI } catch { $sb = $false }\n"
        "$bl = 'Off / Unavailable'\n"
        "try {\n"
        "    $vol = Get-BitLockerVolume -MountPoint 'C:'\n"
        "    if ($vol) { $bl = \"$($vol.ProtectionStatus) ($($vol.VolumeStatus))\" }\n"
        "} catch {}\n"
        "$obj = [PSCustomObject]@{\n"
        "    ProductName = $cv.ProductName\n"
        "    DisplayVersion = $cv.DisplayVersion\n"
        "    EditionID = $cv.EditionID\n"
        "    Build = [int]$cv.CurrentBuildNumber\n"
        "    UBR = [int]$cv.UBR\n"
        "    IsLaptop = ($null -ne $bat)\n"
        "    BatteryPct = if ($bat) { [int]$bat.EstimatedChargeRemaining } else { $null }\n"
        "    TpmPresent = [bool]$tpm.TpmPresent\n"
        "    TpmReady = [bool]$tpm.TpmReady\n"
        "    SecureBoot = [bool]$sb\n"
        "    BitLocker = $bl\n"
        "    CpuName = $cpu\n"
        "    RamGB = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)\n"
        "}\n"
        "$obj | ConvertTo-Json -Compress\n"
    )
    rc, out, _ = run_ps(ps_script, timeout=25)
    if rc == 0 and out:
        try:
            data = json.loads(out)
            prof.build = int(data.get("Build") or 0)
            prof.ubr = int(data.get("UBR") or 0)
            prof.os_family = classify_windows_family(str(data.get("ProductName") or ""), prof.build)
            prof.display_version = infer_display_version(prof.build, str(data.get("DisplayVersion") or ""))
            prof.edition = str(data.get("EditionID") or "Unknown")
            prof.is_laptop = bool(data.get("IsLaptop"))
            prof.battery_percent = data.get("BatteryPct")
            prof.tpm_present = bool(data.get("TpmPresent"))
            prof.tpm_version = "2.0 Ready" if data.get("TpmReady") else ("Present" if prof.tpm_present else "Not Detected")
            prof.secure_boot = bool(data.get("SecureBoot"))
            prof.bitlocker_status = str(data.get("BitLocker") or "Unknown")
            prof.cpu_name = str(data.get("CpuName") or "Unknown").strip()
            prof.ram_gb = float(data.get("RamGB") or 0.0)
        except Exception:
            pass
    return prof

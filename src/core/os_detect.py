"""Universal Windows 10 (1507-22H2 / LTSC / 32-bit & 64-bit), Windows 11 (21H2-26H2+ / ARM64 / LTSC) & Windows 12 Detection."""

from __future__ import annotations

import ctypes
import json
import os
import platform
import sys
from dataclasses import dataclass, field

from src.core.subprocess_utils import is_64bit_os, run_ps

BUILD_VERSION_MAP: dict[int, str] = {
    10240: "1507 (RTM / LTSB 2015)",
    10586: "1511 (November Update)",
    14393: "1607 (Anniversary / LTSB 2016)",
    15063: "1703 (Creators Update)",
    16299: "1709 (Fall Creators)",
    17134: "1803 (April 2018 Update)",
    17763: "1809 (LTSC 2019)",
    18362: "1903 (May 2019 Update)",
    18363: "1909 (Nov 2019 Update)",
    19041: "2004 (May 2020 Update)",
    19042: "20H2",
    19043: "21H1",
    19044: "21H2 (LTSC 2021)",
    19045: "22H2",
    22000: "21H2",
    22621: "22H2",
    22631: "23H2",
    26100: "24H2 (LTSC 2024)",
    26200: "25H2",
    26300: "26H2",
}


@dataclass
class SystemProfile:
    os_family: str = "Windows"
    display_version: str = "Unknown"
    edition: str = "Unknown"
    build: int = 0
    ubr: int = 0
    arch: str = "x64"
    os_bits: int = 64
    is_ltsc: bool = False
    is_s_mode: bool = False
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
        bits = f"{self.os_bits}-bit"
        extra = " [S Mode]" if self.is_s_mode else (" [LTSC]" if self.is_ltsc else "")
        return f"{self.os_family} {self.display_version} ({self.edition}{extra}) | {bits} ({self.arch}) | Build {self.build}.{self.ubr} | {form}"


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


def infer_display_version(build: int, reg_display: str = "", reg_release_id: str = "") -> str:
    if reg_display:
        return reg_display
    if build in BUILD_VERSION_MAP:
        return BUILD_VERSION_MAP[build]
    if reg_release_id:
        return reg_release_id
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
    if build >= 22000:
        return "21H2"
    if build >= 19045:
        return "22H2"
    return f"Build {build}" if build else "Unknown"


def detect_true_arch() -> tuple[str, int]:
    """Detect real OS architecture (x86 32-bit, x64 64-bit, or ARM64 64-bit) even from a 32-bit process."""
    if sys.platform != "win32":
        return "x64", 64
    raw = (os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE") or platform.machine() or "").upper()
    if "ARM64" in raw:
        return "ARM64", 64
    if "64" in raw or is_64bit_os():
        return "x64", 64
    return "x86", 32


def detect_system_profile_fast() -> SystemProfile:
    """Ultra-fast (<2ms) pure-Python/Registry OS profile so the UI launches INSTANTLY with zero startup freeze!"""
    arch, bits = detect_true_arch()
    prof = SystemProfile(arch=arch, os_bits=bits, is_admin=is_user_admin())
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

    try:
        import winreg

        flag = getattr(winreg, "KEY_WOW64_64KEY", 0) if is_64bit_os() else 0
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
            0,
            winreg.KEY_READ | flag,
        ) as k:
            def _q(name: str, default: str = "") -> str:
                try:
                    v, _ = winreg.QueryValueEx(k, name)
                    return str(v)
                except OSError:
                    return default

            pname = _q("ProductName", "Windows")
            disp = _q("DisplayVersion", "")
            rel = _q("ReleaseId", "")
            prof.edition = _q("EditionID", "Unknown")
            try:
                prof.build = int(_q("CurrentBuildNumber", "0") or "0")
            except ValueError:
                prof.build = 0
            try:
                prof.ubr = int(_q("UBR", "0") or "0")
            except ValueError:
                prof.ubr = 0
            prof.os_family = classify_windows_family(pname, prof.build)
            prof.display_version = infer_display_version(prof.build, disp, rel)
            prof.is_ltsc = ("ltsc" in prof.edition.lower()) or ("ltsb" in prof.edition.lower()) or ("ltsc" in pname.lower())
    except Exception:
        pass

    # Instant RAM check via ctypes GlobalMemoryStatusEx (0ms, no PowerShell!)
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):  # type: ignore[attr-defined]
            prof.ram_gb = round(st.ullTotalPhys / (1024.0 ** 3), 1)
    except Exception:
        pass
    return prof


def detect_system_profile() -> SystemProfile:
    arch, bits = detect_true_arch()
    prof = SystemProfile(arch=arch, os_bits=bits, is_admin=is_user_admin())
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

    # Every sub-check individually wrapped in try/catch for full Win10 1507/1607 Home/32-bit/Legacy BIOS safety
    ps_script = (
        "$ErrorActionPreference = 'SilentlyContinue'\n"
        "$cv = Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion'\n"
        "$os = $null; try { $os = Get-CimInstance Win32_OperatingSystem } catch { try { $os = Get-WmiObject Win32_OperatingSystem } catch {} }\n"
        "$cs = $null; try { $cs = Get-CimInstance Win32_ComputerSystem } catch { try { $cs = Get-WmiObject Win32_ComputerSystem } catch {} }\n"
        "$cpu = ''; try { $cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name } catch { try { $cpu = (Get-WmiObject Win32_Processor | Select-Object -First 1).Name } catch {} }\n"
        "$bat = $null; try { $bat = Get-CimInstance Win32_Battery | Select-Object -First 1 } catch {}\n"
        "$tpmP = $false; $tpmR = $false\n"
        "try { $t = Get-Tpm; if ($t) { $tpmP = [bool]$t.TpmPresent; $tpmR = [bool]$t.TpmReady } } catch {}\n"
        "$sb = $false; try { $sb = Confirm-SecureBootUEFI } catch { $sb = $false }\n"
        "$bl = 'Off / Unavailable'\n"
        "try { $vol = Get-BitLockerVolume -MountPoint ($env:SystemDrive); if ($vol) { $bl = \"$($vol.ProtectionStatus) ($($vol.VolumeStatus))\" } } catch {}\n"
        "$sMode = $false\n"
        "try { $ci = Get-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\CI\\Policy'; if ($ci.SkuPolicyRequired -eq 1) { $sMode = $true } } catch {}\n"
        "$obj = [PSCustomObject]@{\n"
        "    ProductName = [string]$cv.ProductName\n"
        "    DisplayVersion = [string]$cv.DisplayVersion\n"
        "    ReleaseId = [string]$cv.ReleaseId\n"
        "    EditionID = [string]$cv.EditionID\n"
        "    Build = [int]$cv.CurrentBuildNumber\n"
        "    UBR = [int]$cv.UBR\n"
        "    OSArch = [string]$os.OSArchitecture\n"
        "    IsLaptop = ($null -ne $bat)\n"
        "    BatteryPct = if ($bat) { [int]$bat.EstimatedChargeRemaining } else { $null }\n"
        "    TpmPresent = $tpmP\n"
        "    TpmReady = $tpmR\n"
        "    SecureBoot = [bool]$sb\n"
        "    BitLocker = $bl\n"
        "    SMode = $sMode\n"
        "    CpuName = [string]$cpu\n"
        "    RamGB = if ($cs) { [math]::Round($cs.TotalPhysicalMemory / 1GB, 1) } else { 0 }\n"
        "}\n"
        "$obj | ConvertTo-Json -Compress\n"
    )
    rc, out, _ = run_ps(ps_script, timeout=30)
    if rc == 0 and out:
        try:
            data = json.loads(out)
            prof.build = int(data.get("Build") or 0)
            prof.ubr = int(data.get("UBR") or 0)
            pname = str(data.get("ProductName") or "")
            prof.os_family = classify_windows_family(pname, prof.build)
            prof.display_version = infer_display_version(
                prof.build,
                str(data.get("DisplayVersion") or ""),
                str(data.get("ReleaseId") or ""),
            )
            prof.edition = str(data.get("EditionID") or "Unknown")
            prof.is_ltsc = ("ltsc" in prof.edition.lower()) or ("ltsb" in prof.edition.lower()) or ("ltsc" in pname.lower()) or ("ltsb" in pname.lower())
            prof.is_s_mode = bool(data.get("SMode"))
            os_arch = str(data.get("OSArch") or "").lower()
            if "32" in os_arch:
                prof.os_bits = 32
                prof.arch = "x86"
            elif "arm" in os_arch:
                prof.os_bits = 64
                prof.arch = "ARM64"
            elif "64" in os_arch:
                prof.os_bits = 64
                if prof.arch == "x86":
                    prof.arch = "x64"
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

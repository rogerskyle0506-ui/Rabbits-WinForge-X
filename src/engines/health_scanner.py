"""Universal 20-Point Deep Health Scanner (Win10 1507-22H2 32/64-bit, Win11 21H2-26H2+/ARM64, Win12)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass

from src.core.os_detect import SystemProfile, detect_system_profile
from src.core.subprocess_utils import run_ps


@dataclass
class HealthItem:
    index: int
    name: str
    status: str  # OK, WARN, ISSUE, INFO
    plain_detail: str
    tech_detail: str


def run_20_point_scan(profile: SystemProfile | None = None) -> tuple[SystemProfile, list[HealthItem]]:
    prof = profile or detect_system_profile()
    items: list[HealthItem] = []

    if sys.platform != "win32":
        demo = [
            (1, "Windows Version & Edition", "OK", f"{prof.os_family} {prof.display_version} ({prof.edition}, {prof.os_bits}-bit)", f"Build {prof.build}.{prof.ubr} ({prof.arch})"),
            (2, "OS Lifecycle / ESU / LTSC", "OK", "Modern supported Windows channel", "Servicing active"),
            (3, "Windows Update Service", "OK", "Running and ready for security patches", "Service: wuauserv"),
            (4, "Component Store & System Files", "OK", "No pending corruption flags", "CBS / WinSxS healthy"),
            (5, "WinGet Package Manager", "OK", "Available for 1-click app installs", "winget.exe detected"),
            (6, "Visual C++ 2015-2022+ (x64)", "OK", "Installed", "VC++ v14 x64"),
            (7, "Visual C++ 2015-2022+ (x86)", "OK", "Installed", "VC++ v14 x86"),
            (8, ".NET Framework 4.8", "OK", "Present and healthy", "Release >= 528040"),
            (9, ".NET 8 / 9 Desktop Runtime", "INFO", "Optional modern runtime", "Microsoft.WindowsDesktop.App"),
            (10, "DirectX 12 & Legacy Runtime", "OK", "DirectX 12 ready", "d3d12.dll + d3dx9_43.dll"),
            (11, "Microsoft WebView2 Evergreen", "OK", "Installed", "EdgeWebView2 Runtime"),
            (12, "Graphics Card & Driver", "OK", "GPU driver detected", "Win32_VideoController"),
            (13, "TPM 2.0 Security Chip", "OK", prof.tpm_version, f"TpmPresent={prof.tpm_present}"),
            (14, "UEFI Secure Boot", "OK", "Enabled", f"SecureBoot={prof.secure_boot}"),
            (15, "BitLocker Drive Encryption", "INFO", prof.bitlocker_status, "System Drive"),
            (16, "Windows Defender Protection", "OK", "Real-Time & PUA shields checked", "Get-MpComputerStatus"),
            (17, "SSD TRIM & System Drive Space", "OK", "Healthy free space & TRIM active", "DisableDeleteNotify=0"),
            (18, "Startup App Bloat Count", "OK", "Low startup count", "HKCU/HKLM Run"),
            (19, "Telemetry & Windows AI", "INFO", "Standard Windows defaults", "AllowTelemetry / Copilot / Recall"),
            (20, "Pending System Reboot", "OK", "No reboot waiting", "RebootPending=False"),
        ]
        return prof, [HealthItem(*r) for r in demo]

    ps = (
        "$ErrorActionPreference = 'SilentlyContinue'\n"
        "$sysDrive = $env:SystemDrive\n"
        "$sysRoot = $env:SystemRoot\n"
        "$wu = Get-Service wuauserv\n"
        "$winget = (Get-Command winget.exe -ErrorAction SilentlyContinue).Source\n"
        "$vc64 = Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\VisualStudio\\14.0\\VC\\Runtimes\\x64'\n"
        "$vc86 = (Test-Path 'HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\VisualStudio\\14.0\\VC\\Runtimes\\x86') -or (Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\VisualStudio\\14.0\\VC\\Runtimes\\x86')\n"
        "$ndp = (Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\NET Framework Setup\\NDP\\v4\\Full').Release\n"
        "$dn8 = (Test-Path \"$env:ProgramFiles\\dotnet\\shared\\Microsoft.WindowsDesktop.App\\8.*\") -or (Test-Path \"$env:ProgramFiles\\dotnet\\shared\\Microsoft.WindowsDesktop.App\\9.*\")\n"
        "$dx12 = Test-Path \"$sysRoot\\System32\\d3d12.dll\"\n"
        "$dx9 = (Test-Path \"$sysRoot\\System32\\d3dx9_43.dll\") -or (Test-Path \"$sysRoot\\SysWOW64\\d3dx9_43.dll\")\n"
        "$wv2 = (Test-Path 'HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients\\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}') -or (Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\EdgeUpdate\\Clients\\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}') -or (Test-Path 'HKCU:\\Software\\Microsoft\\EdgeUpdate\\Clients\\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}')\n"
        "$gpu = $null; try { $gpu = Get-CimInstance Win32_VideoController | Select-Object -First 1 } catch {}\n"
        "$defRt = $false; try { $mp = Get-MpComputerStatus; if ($mp) { $defRt = [bool]$mp.RealTimeProtectionEnabled } } catch {}\n"
        "$defPua = 0; try { $mpPref = Get-MpPreference; if ($mpPref) { $defPua = [int]$mpPref.PUAProtection } } catch {}\n"
        "$disk = $null; try { $disk = Get-CimInstance Win32_LogicalDisk -Filter \"DeviceID='$sysDrive'\" } catch {}\n"
        "$trim = ''; try { $trim = (fsutil behavior query DisableDeleteNotify) -join ' ' } catch {}\n"
        "$run1 = @(); try { $run1 = (Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run').PSObject.Properties | Where-Object { $_.Name -notlike 'PS*' } } catch {}\n"
        "$run2 = @(); try { $run2 = (Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run').PSObject.Properties | Where-Object { $_.Name -notlike 'PS*' } } catch {}\n"
        "$tel = (Get-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection').AllowTelemetry\n"
        "$cop = (Get-ItemProperty 'HKCU:\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot').TurnOffWindowsCopilot\n"
        "$reboot = (Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing\\RebootPending') -or (Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Auto Update\\RebootRequired')\n"
        "$cbsCorrupt = Test-Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing\\PackageDetect'\n"
        "$esu = $null; try { $esu = (Get-CimInstance SoftwareLicensingProduct | Where-Object { $_.Name -like '*ESU*' -and $_.LicenseStatus -eq 1 } | Select-Object -First 1).Name } catch {}\n"
        "[PSCustomObject]@{\n"
        "    WuStatus = [string]$wu.Status; WuStart = [string]$wu.StartType; WinGet = [bool]$winget;\n"
        "    Vc64 = [bool]$vc64; Vc86 = [bool]$vc86; Net48 = [int]$ndp; DotNetModern = [bool]$dn8;\n"
        "    Dx12 = [bool]$dx12; Dx9 = [bool]$dx9; WebView2 = [bool]$wv2;\n"
        "    GpuName = [string]$gpu.Name; GpuVer = [string]$gpu.DriverVersion;\n"
        "    DefRt = $defRt; DefPua = $defPua;\n"
        "    FreeGB = if ($disk) { [math]::Round($disk.FreeSpace / 1GB, 1) } else { 0 };\n"
        "    TotalGB = if ($disk) { [math]::Round($disk.Size / 1GB, 1) } else { 0 };\n"
        "    TrimRaw = $trim; StartupCount = ([array]$run1).Count + ([array]$run2).Count;\n"
        "    Telemetry = $tel; CopilotBlocked = ($cop -eq 1); PendingReboot = [bool]$reboot;\n"
        "    CbsOk = (-not $cbsCorrupt); EsuActive = [bool]$esu\n"
        "} | ConvertTo-Json -Compress\n"
    )
    rc, out, _ = run_ps(ps, timeout=45)
    d = json.loads(out) if (rc == 0 and out) else {}

    items.append(HealthItem(1, "Windows Version & Edition", "OK", f"{prof.os_family} {prof.display_version} ({prof.edition}, {prof.os_bits}-bit {prof.arch})", f"Build {prof.build}.{prof.ubr} | RAM {prof.ram_gb} GB | LTSC={prof.is_ltsc}"))
    if prof.os_family == "Windows 10":
        esu = bool(d.get("EsuActive"))
        if prof.is_ltsc:
            items.append(HealthItem(2, "Windows 10 LTSC Channel", "OK", f"Long-Term Servicing ({prof.display_version}) detected", f"LTSC={prof.is_ltsc}, Build={prof.build}"))
        elif prof.build < 19045:
            items.append(HealthItem(2, "Windows 10 Update Stage", "WARN", f"Older Win10 build ({prof.display_version}) — consider updating to 22H2 + ESU", f"Build={prof.build} (<19045)"))
        else:
            items.append(HealthItem(2, "Windows 10 ESU & Lifecycle", "OK" if esu else "WARN", "ESU active" if esu else "Win10 standard support ended — consider ESU, 0patch, or Win11", f"ESU={esu}"))
    else:
        items.append(HealthItem(2, "Windows Servicing Channel", "OK", f"Modern {prof.os_family} {prof.display_version} channel active", f"Build {prof.build}"))
    wu_ok = str(d.get("WuStart") or "").lower() != "disabled"
    items.append(HealthItem(3, "Windows Update Service", "OK" if wu_ok else "ISSUE", "Ready for security updates" if wu_ok else "Windows Update is disabled", f"wuauserv={d.get('WuStatus')}/{d.get('WuStart')}"))
    items.append(HealthItem(4, "Component Store & System Files", "OK" if d.get("CbsOk", True) else "WARN", "No immediate corruption flags — use Section 8 for DISM/SFC", f"CbsOk={d.get('CbsOk', True)}"))
    if d.get("WinGet"):
        items.append(HealthItem(5, "WinGet Package Manager", "OK", "Ready for 1-click installs", "winget.exe present"))
    else:
        note = "Older Win10 / LTSC build without WinGet — direct download fallback works automatically!" if (prof.build < 18362 or prof.is_ltsc) else "Missing — repair in Section 8 (direct downloads still work)"
        items.append(HealthItem(5, "WinGet Package Manager", "INFO" if (prof.build < 18362 or prof.is_ltsc) else "WARN", note, "winget.exe=False (Direct fallback active)"))
    if prof.os_bits == 32:
        items.append(HealthItem(6, "Visual C++ 2015-2022+ (x64)", "INFO", "Not needed on 32-bit Windows", "32-bit OS uses x86 runtime"))
    else:
        items.append(HealthItem(6, "Visual C++ 2015-2022+ (x64)", "OK" if d.get("Vc64") else "WARN", "Installed" if d.get("Vc64") else "Missing — install in Section 5", f"VC64={d.get('Vc64')}"))
    items.append(HealthItem(7, "Visual C++ 2015-2022+ (x86)", "OK" if d.get("Vc86") else "WARN", "Installed" if d.get("Vc86") else "Missing — needed by 32-bit apps & games", f"VC86={d.get('Vc86')}"))
    net48 = int(d.get("Net48") or 0) >= 528040
    items.append(HealthItem(8, ".NET Framework 4.8", "OK" if net48 else "WARN", "Up to date" if net48 else "Older .NET Framework (common on older Win10 builds)", f"Release={d.get('Net48')}"))
    items.append(HealthItem(9, ".NET 8 / 9 Desktop Runtime", "OK" if d.get("DotNetModern") else "INFO", "Installed" if d.get("DotNetModern") else "Not installed (optional)", f"DotNet8+={d.get('DotNetModern')}"))
    dx_ok = bool(d.get("Dx12")) and bool(d.get("Dx9"))
    items.append(HealthItem(10, "DirectX 12 & Legacy Runtime", "OK" if dx_ok else "WARN", "DirectX 12 + Legacy ready" if dx_ok else "DX12 OK; install legacy June 2010 in Section 5", f"DX12={d.get('Dx12')} DX9={d.get('Dx9')}"))
    items.append(HealthItem(11, "Microsoft WebView2 Evergreen", "OK" if d.get("WebView2") else "WARN", "Installed" if d.get("WebView2") else "Missing", f"WebView2={d.get('WebView2')}"))
    gpu = str(d.get("GpuName") or "Unknown GPU")
    items.append(HealthItem(12, "Graphics Card & Driver", "ISSUE" if "basic display" in gpu.lower() else "OK", gpu, f"Driver={d.get('GpuVer')}"))
    items.append(HealthItem(13, "TPM 2.0 Security Chip", "OK" if prof.tpm_present else "WARN", prof.tpm_version, f"TpmPresent={prof.tpm_present}"))
    items.append(HealthItem(14, "UEFI Secure Boot", "OK" if prof.secure_boot else "WARN", "Enabled" if prof.secure_boot else "Disabled or Legacy BIOS", f"SecureBoot={prof.secure_boot}"))
    items.append(HealthItem(15, "BitLocker Drive Encryption", "INFO", prof.bitlocker_status, "Export recovery key in Section 6 if enabled"))
    def_ok = bool(d.get("DefRt")) and int(d.get("DefPua") or 0) == 1
    items.append(HealthItem(16, "Windows Defender Protection", "OK" if def_ok else "WARN", "Real-Time + PUA active" if def_ok else "Check Defender / Enable PUA Shield in Section 6", f"RT={d.get('DefRt')} PUA={d.get('DefPua')}"))
    free_gb, tot_gb = float(d.get("FreeGB") or 0), float(d.get("TotalGB") or 0)
    trim_on = "= 0" in str(d.get("TrimRaw") or "") or "=0" in str(d.get("TrimRaw") or "")
    items.append(HealthItem(17, "SSD TRIM & System Drive Space", "OK" if (free_gb >= 25 and trim_on) else "WARN", f"{free_gb:.1f} GB free / {tot_gb:.0f} GB | TRIM {'ON' if trim_on else 'Check'}", str(d.get("TrimRaw") or "")[:80]))
    sc = int(d.get("StartupCount") or 0)
    items.append(HealthItem(18, "Startup App Bloat Count", "OK" if sc <= 8 else "WARN", f"{sc} startup programs", f"HKCU+HKLM Run={sc}"))
    tel_ok = d.get("Telemetry") == 0 and bool(d.get("CopilotBlocked"))
    items.append(HealthItem(19, "Telemetry & Windows AI", "OK" if tel_ok else "INFO", "Locked down" if tel_ok else "Standard defaults — customize in Sections 3 & 6", f"AllowTelemetry={d.get('Telemetry')} CopilotBlocked={d.get('CopilotBlocked')}"))
    pend = bool(d.get("PendingReboot"))
    items.append(HealthItem(20, "Pending System Reboot", "WARN" if pend else "OK", "Restart waiting to finish updates" if pend else "No reboot pending", f"RebootPending={pend}"))
    return prof, items

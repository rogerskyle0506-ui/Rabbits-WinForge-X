"""Privacy Lockdown, Defender Hardening, BitLocker Key Export & Hosts Blocker (Section 6)."""

from __future__ import annotations

import datetime
import shutil
import sys
from pathlib import Path

from src.core.event_bus import bus
from src.core.logger import log
from src.core.paths import backups_dir, system_drive, system_root
from src.core.subprocess_utils import download_file, run_cmd, run_ps, sys_tool
from src.engines.reg_utils import reg_delete_value, reg_get, reg_set_dword

DATA_COL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection"
AD_ID = r"HKCU\Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo"
PRIVACY_CU = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Privacy"
ACTIVITY_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\System"
CDM_CU = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
SEARCH_POL = r"HKCU\Software\Policies\Microsoft\Windows\Explorer"
LOC_POL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\LocationAndSensors"
UAC_KEY = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
AUTORUN_POL = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Explorer"
HOSTS_PATH = system_root() / "System32" / "drivers" / "etc" / "hosts"
HOSTS_MARKER = "# === RABBITS WINFORGE X HOSTS BLOCKER ==="


def get_privacy_security_states() -> dict[str, bool]:
    hosts_active = False
    if HOSTS_PATH.exists():
        try:
            with open(HOSTS_PATH, "r", encoding="utf-8", errors="ignore") as fp:
                hosts_active = HOSTS_MARKER in fp.read(256)
        except Exception:
            pass
    return {
        "telemetry_off": reg_get(DATA_COL, "AllowTelemetry", 1) == 0,
        "ads_off": reg_get(AD_ID, "Enabled", 1) == 0,
        "activity_off": reg_get(ACTIVITY_POL, "EnableActivityFeed", 1) == 0,
        "bing_off": reg_get(SEARCH_POL, "DisableSearchBoxSuggestions", 0) == 1,
        "location_off": reg_get(LOC_POL, "DisableLocation", 0) == 1,
        "uac_secure": reg_get(UAC_KEY, "PromptOnSecureDesktop", 1) == 1 and reg_get(UAC_KEY, "ConsentPromptBehaviorAdmin", 5) in (2, 5),
        "autorun_off": reg_get(AUTORUN_POL, "NoDriveTypeAutoRun", 0) == 255,
        "hosts_blocker": hosts_active,
    }


def toggle_telemetry(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(DATA_COL, "AllowTelemetry", 0)
        reg_set_dword(DATA_COL, "DoNotShowFeedbackNotifications", 1)
        if sys.platform == "win32":
            run_ps("Stop-Service DiagTrack -Force -ErrorAction SilentlyContinue; Set-Service DiagTrack -StartupType Disabled -ErrorAction SilentlyContinue", timeout=25)
        msg = "Locked down Windows Telemetry (AllowTelemetry=0, DiagTrack disabled, Feedback silenced)."
    else:
        reg_delete_value(DATA_COL, "AllowTelemetry")
        reg_delete_value(DATA_COL, "DoNotShowFeedbackNotifications")
        if sys.platform == "win32":
            run_ps("Set-Service DiagTrack -StartupType Automatic -ErrorAction SilentlyContinue", timeout=20)
        msg = "Restored default Windows Telemetry settings."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def toggle_ads_and_suggestions(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(AD_ID, "Enabled", 0)
        reg_set_dword(PRIVACY_CU, "TailoredExperiencesWithDiagnosticDataEnabled", 0)
        for k in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled",
                  "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled",
                  "RotatingLockScreenOverlayEnabled", "SystemPaneSuggestionsEnabled", "SoftLandingEnabled"):
            reg_set_dword(CDM_CU, k, 0)
        msg = "Disabled Advertising ID, Tailored Experiences, Start/Lock Screen/Settings ads."
    else:
        reg_set_dword(AD_ID, "Enabled", 1)
        reg_set_dword(PRIVACY_CU, "TailoredExperiencesWithDiagnosticDataEnabled", 1)
        for k in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled",
                  "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled",
                  "RotatingLockScreenOverlayEnabled", "SystemPaneSuggestionsEnabled", "SoftLandingEnabled"):
            reg_set_dword(CDM_CU, k, 1)
        msg = "Restored default Windows tips & advertising settings."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def toggle_activity_and_ceip(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(ACTIVITY_POL, "EnableActivityFeed", 0)
        reg_set_dword(ACTIVITY_POL, "PublishUserActivities", 0)
        reg_set_dword(ACTIVITY_POL, "UploadUserActivities", 0)
        reg_set_dword(r"HKLM\SOFTWARE\Policies\Microsoft\SQMClient\Windows", "CEIPEnable", 0)
        msg = "Disabled Activity History tracking & Customer Experience Improvement Program (CEIP)."
    else:
        for k in ("EnableActivityFeed", "PublishUserActivities", "UploadUserActivities"):
            reg_delete_value(ACTIVITY_POL, k)
        reg_delete_value(r"HKLM\SOFTWARE\Policies\Microsoft\SQMClient\Windows", "CEIPEnable")
        msg = "Restored default Activity History & CEIP settings."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def toggle_bing_start_search(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(SEARCH_POL, "DisableSearchBoxSuggestions", 1)
        msg = "Disabled Bing Web Search results inside the Start Menu."
    else:
        reg_delete_value(SEARCH_POL, "DisableSearchBoxSuggestions")
        msg = "Restored Bing Web Search inside Start Menu."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def toggle_location_tracking(block: bool) -> tuple[bool, str]:
    if block:
        reg_set_dword(LOC_POL, "DisableLocation", 1)
        msg = "Disabled Windows Location Tracking policy."
    else:
        reg_delete_value(LOC_POL, "DisableLocation")
        msg = "Restored default Location Tracking policy."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def harden_defender(enable: bool) -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Defender hardening simulated (preview)."
    if enable:
        ps = (
            "Set-MpPreference -PUAProtection Enabled -EnableNetworkProtection Enabled -MAPSReporting Advanced -SubmitSamplesConsent SendSafeSamples -ErrorAction SilentlyContinue; "
            "$asr = @('BE9BA2D9-53EA-4CDC-84E5-9B1EEEE46550','D4F940AB-401B-4EFC-AADC-AD5F3C50688A','3B576869-A4EC-4529-8536-B80A7769E899'); "
            "foreach ($id in $asr) { Add-MpPreference -AttackSurfaceReductionRules_Ids $id -AttackSurfaceReductionRules_Actions Enabled -ErrorAction SilentlyContinue }"
        )
        run_ps(ps, timeout=45)
        msg = "Enabled Defender PUA Blocker, Network Protection & Safe ASR Rules."
    else:
        run_ps("Set-MpPreference -PUAProtection Disabled -EnableNetworkProtection Disabled -ErrorAction SilentlyContinue", timeout=30)
        msg = "Restored Defender PUA & Network Protection back to defaults."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def harden_legacy_protocols(enable: bool) -> tuple[bool, str]:
    if enable:
        reg_set_dword(AUTORUN_POL, "NoDriveTypeAutoRun", 255)
        reg_set_dword(UAC_KEY, "PromptOnSecureDesktop", 1)
        if sys.platform == "win32":
            run_ps(
                "Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -NoRestart -ErrorAction SilentlyContinue; "
                "Stop-Service RemoteRegistry -Force -ErrorAction SilentlyContinue; Set-Service RemoteRegistry -StartupType Disabled -ErrorAction SilentlyContinue",
                timeout=60,
            )
        msg = "Hardened PC: SMBv1 off, Remote Registry disabled, AutoRun blocked, UAC Secure Desktop ON."
    else:
        reg_delete_value(AUTORUN_POL, "NoDriveTypeAutoRun")
        msg = "Restored AutoRun policy default."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def export_bitlocker_recovery_key() -> tuple[bool, str]:
    out_file = backups_dir() / f"BitLocker_Recovery_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    if sys.platform != "win32":
        out_file.write_text("BitLocker preview export.\n", encoding="utf-8")
        return True, f"Saved to {out_file}"
    rc, out, err = run_cmd([sys_tool("manage-bde.exe"), "-protectors", "-get", system_drive()], timeout=30)
    out_file.write_text(out or err or "No BitLocker protectors found on C:.", encoding="utf-8")
    log(f"BitLocker info exported -> {out_file}")
    return rc == 0, f"BitLocker status & recovery key info saved to:\n{out_file}"


def apply_hosts_blocker(source: str = "stevenblack") -> tuple[bool, str]:
    urls = {
        "stevenblack": "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts",
        "hagezi": "https://cdn.jsdelivr.net/gh/hagezi/dns-blocklists@latest/hosts/pro.txt",
    }
    url = urls.get(source, urls["stevenblack"])
    tmp_dl = backups_dir() / f"hosts_{source}.txt"
    ok, info = download_file(url, tmp_dl, timeout=60)
    if not ok:
        return False, f"Could not download blocklist: {info}"
    if sys.platform != "win32":
        return True, f"Downloaded {source} hosts list (preview)."
    backup = backups_dir() / "hosts.original.bak"
    if HOSTS_PATH.exists() and not backup.exists():
        shutil.copy2(HOSTS_PATH, backup)
    content = tmp_dl.read_text(encoding="utf-8", errors="ignore")
    HOSTS_PATH.write_text(f"{HOSTS_MARKER} ({source})\n{content}\n", encoding="utf-8")
    run_cmd(["ipconfig", "/flushdns"], timeout=20)
    msg = f"System-wide Hosts Blocker ({source.title()}) activated! Original hosts backed up to {backup}."
    log(msg); bus.publish("state_changed", "security")
    return True, msg


def restore_hosts_file() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Restored hosts file (preview)."
    backup = backups_dir() / "hosts.original.bak"
    if backup.exists():
        shutil.copy2(backup, HOSTS_PATH)
    else:
        HOSTS_PATH.write_text("# Default Windows hosts file\n127.0.0.1 localhost\n", encoding="utf-8")
    run_cmd(["ipconfig", "/flushdns"], timeout=20)
    msg = "Restored original Windows hosts file and flushed DNS."
    log(msg); bus.publish("state_changed", "security")
    return True, msg

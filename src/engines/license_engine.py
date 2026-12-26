"""Live Windows License Inspector, UEFI OEM Key Reader, and Official Key Controls."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass

from src.core.event_bus import bus
from src.core.logger import log
from src.core.subprocess_utils import CREATE_NO_WINDOW, run_cmd, run_ps, sys_tool

KEY_REGEX = re.compile(r"^[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}$")


@dataclass
class LicenseReport:
    edition: str = "Unknown"
    channel: str = "Unknown"
    partial_key: str = "None"
    status_plain: str = "Unknown"
    expiration_plain: str = "Unknown"
    raw_dli: str = ""
    raw_dlv: str = ""
    raw_xpr: str = ""


def _slmgr(flag: str) -> str:
    if sys.platform != "win32":
        return f"Preview slmgr {flag}"
    slmgr_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "slmgr.vbs")
    _, out, err = run_cmd([sys_tool("cscript.exe"), "//nologo", slmgr_path, flag], timeout=35)
    return out or err


def inspect_license() -> LicenseReport:
    rep = LicenseReport()
    if sys.platform != "win32":
        rep.edition, rep.channel, rep.partial_key = "Windows 11 Pro", "RETAIL", "XXXXX"
        rep.status_plain, rep.expiration_plain = "Activated (Licensed)", "The machine is permanently activated."
        return rep

    dli, xpr, dlv = _slmgr("/dli"), _slmgr("/xpr"), _slmgr("/dlv")
    rep.raw_dli, rep.raw_xpr, rep.raw_dlv = dli, xpr, dlv
    for line in dli.splitlines():
        low = line.lower()
        if low.startswith("name:"):
            rep.edition = line.split(":", 1)[1].strip()
        elif low.startswith("description:"):
            desc = line.split(":", 1)[1].strip()
            for ch in ("OEM_DM", "OEM_COA", "RETAIL", "VOLUME_KMS", "VOLUME_MAK", "OEM"):
                if ch in desc.upper():
                    rep.channel = ch
                    break
            else:
                rep.channel = desc[:48]
        elif "partial product key:" in low:
            rep.partial_key = line.split(":", 1)[1].strip()
        elif low.startswith("license status:"):
            raw_st = line.split(":", 1)[1].strip()
            rep.status_plain = "Activated (Licensed)" if "licensed" in raw_st.lower() else raw_st
    xpr_lines = [ln.strip() for ln in xpr.splitlines() if ln.strip()]
    if xpr_lines:
        rep.expiration_plain = xpr_lines[-1]
    return rep


def read_uefi_oem_key() -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "No motherboard key detected in preview mode."
    rc, out, _ = run_ps("(Get-CimInstance -ClassName SoftwareLicensingService).OA3xOriginalProductKey", timeout=20)
    if rc == 0 and out.strip():
        return True, out.strip()
    return False, "No factory OEM key is embedded in this motherboard's UEFI firmware."


def apply_product_key(raw_key: str) -> tuple[bool, str]:
    key = raw_key.strip().upper()
    if not KEY_REGEX.match(key):
        return False, "Enter a valid 25-character key like XXXXX-XXXXX-XXXXX-XXXXX-XXXXX."
    if sys.platform != "win32":
        return True, f"Key ending in {key[-5:]} validated (preview mode)."
    slmgr_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "slmgr.vbs")
    rc1, out1, err1 = run_cmd([sys_tool("cscript.exe"), "//nologo", slmgr_path, "/ipk", key], timeout=45)
    if rc1 != 0:
        rc_cpk, _, _ = run_cmd(["changepk.exe", "/ProductKey", key], timeout=45)
        if rc_cpk == 0:
            bus.publish("state_changed", "license")
            return True, "Product key sent to Windows Edition Upgrade (changepk.exe)."
        return False, f"Could not install key: {err1 or out1}"
    rc2, out2, err2 = run_cmd([sys_tool("cscript.exe"), "//nologo", slmgr_path, "/ato"], timeout=45)
    log(f"Applied key ending {key[-5:]} (ipk={rc1}, ato={rc2})")
    bus.publish("state_changed", "license")
    return True, (f"Product key installed and activated!\n{out2}" if rc2 == 0 else f"Key installed; activation returned:\n{out2 or err2}")


def uninstall_retail_key() -> tuple[bool, str]:
    if sys.platform != "win32":
        return True, "Retail key uninstalled (preview mode)."
    slmgr_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "slmgr.vbs")
    rc1, out1, err1 = run_cmd([sys_tool("cscript.exe"), "//nologo", slmgr_path, "/upk"], timeout=45)
    _, out2, err2 = run_cmd([sys_tool("cscript.exe"), "//nologo", slmgr_path, "/cpky"], timeout=45)
    bus.publish("state_changed", "license")
    return (rc1 == 0), (f"{out1}\n{out2}".strip() or err1 or err2 or "Done.")


def open_activation_settings() -> str:
    if sys.platform == "win32":
        try:
            os.startfile("ms-settings:activation")  # type: ignore[attr-defined]
        except Exception:
            subprocess.Popen([sys_tool("cmd.exe"), "/c", "start", "", "ms-settings:activation"], creationflags=CREATE_NO_WINDOW)
    return "Opened Windows Activation Settings."


def open_phone_activation() -> str:
    if sys.platform == "win32":
        subprocess.Popen([sys_tool("slui.exe"), "4"])
    return "Launched Windows Phone Activation (slui 4). Note: Windows hides slui 4 if already digitally activated."

"""Windows 11 Administrator Protection Real-User SID & Profile Resolver.

On Windows 11 26H2+ with Administrator Protection enabled, elevated apps run under
a hidden profile-separated shadow admin account instead of the signed-in user.
This module resolves the REAL interactive desktop user's SID and profile folder
so tweaks written to HKCU and files saved to Downloads always reach the real user!
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

if sys.platform == "win32":
    import winreg
else:
    winreg = None  # type: ignore[assignment]


@dataclass(frozen=True)
class ActiveUserContext:
    username: str
    sid: str | None
    profile_dir: Path
    is_shadow_admin: bool


def _current_process_sid() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        advapi32 = ctypes.windll.advapi32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        TOKEN_QUERY = 0x0008
        TokenUser = 1

        token = wintypes.HANDLE()
        if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(token)):
            return None
        try:
            needed = wintypes.DWORD(0)
            advapi32.GetTokenInformation(token, TokenUser, None, 0, ctypes.byref(needed))
            if needed.value == 0:
                return None
            buf = ctypes.create_string_buffer(needed.value)
            if not advapi32.GetTokenInformation(token, TokenUser, buf, needed.value, ctypes.byref(needed)):
                return None
            sid_ptr = ctypes.c_void_p.from_buffer(buf)
            sid_str = wintypes.LPWSTR()
            if advapi32.ConvertSidToStringSidW(sid_ptr, ctypes.byref(sid_str)):
                val = sid_str.value
                kernel32.LocalFree(sid_str)
                return val
        finally:
            kernel32.CloseHandle(token)
    except Exception:
        return None
    return None


def _profile_dir_for_sid(sid: str) -> Path | None:
    if winreg is None or not sid:
        return None
    try:
        flag = getattr(winreg, "KEY_WOW64_64KEY", 0)
        key_path = rf"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\{sid}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ | flag) as k:
            raw, _ = winreg.QueryValueEx(k, "ProfileImagePath")
            expanded = os.path.expandvars(str(raw))
            p = Path(expanded)
            if p.exists():
                return p
    except OSError:
        pass
    return None


def _find_interactive_console_sid() -> tuple[str | None, str]:
    """Find the real signed-in interactive user's SID from loaded HKU hives."""
    if sys.platform != "win32" or winreg is None:
        return None, os.environ.get("USERNAME", "User")
    try:
        candidates: list[tuple[str, Path]] = []
        i = 0
        while True:
            try:
                sub = winreg.EnumKey(winreg.HKEY_USERS, i)
                i += 1
            except OSError:
                break
            if sub.startswith("S-1-5-21-") and not sub.endswith("_Classes"):
                pdir = _profile_dir_for_sid(sub)
                if pdir is not None and pdir.name.lower() not in ("default", "public", "defaultuser0"):
                    candidates.append((sub, pdir))
        if len(candidates) == 1:
            return candidates[0][0], candidates[0][1].name
        proc_sid = _current_process_sid()
        non_shadow = [
            (s, p) for s, p in candidates
            if not p.name.lower().startswith("admin_") and not p.name.lower().startswith("wdag")
        ]
        if non_shadow:
            for s, p in non_shadow:
                if s != proc_sid and (p / "Downloads").exists():
                    return s, p.name
            return non_shadow[0][0], non_shadow[0][1].name
    except Exception:
        pass
    return _current_process_sid(), os.environ.get("USERNAME", "User")


@lru_cache(maxsize=1)
def get_active_user_context() -> ActiveUserContext:
    default_home = Path(os.path.expanduser("~"))
    default_user = os.environ.get("USERNAME", default_home.name)
    if sys.platform != "win32":
        return ActiveUserContext(username=default_user, sid=None, profile_dir=default_home, is_shadow_admin=False)

    proc_sid = _current_process_sid()
    real_sid, real_name = _find_interactive_console_sid()
    is_shadow = bool(proc_sid and real_sid and proc_sid != real_sid)
    if is_shadow and real_sid:
        real_dir = _profile_dir_for_sid(real_sid) or default_home
        return ActiveUserContext(username=real_name, sid=real_sid, profile_dir=real_dir, is_shadow_admin=True)
    return ActiveUserContext(username=default_user, sid=proc_sid, profile_dir=default_home, is_shadow_admin=False)

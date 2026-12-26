"""Universal 32-bit & 64-bit Windows Registry helpers (prevents WOW6432Node bugs on 64-bit Windows)."""

from __future__ import annotations

import sys
from typing import Any

from src.core.subprocess_utils import is_64bit_os

if sys.platform == "win32":
    import winreg
else:
    winreg = None  # type: ignore[assignment]

ROOT_MAP = {
    "HKLM": "HKEY_LOCAL_MACHINE",
    "HKCU": "HKEY_CURRENT_USER",
    "HKCR": "HKEY_CLASSES_ROOT",
    "HKU": "HKEY_USERS",
}


def _wow_flag() -> int:
    if winreg is None:
        return 0
    return getattr(winreg, "KEY_WOW64_64KEY", 0) if is_64bit_os() else 0


def _split_path(full_path: str) -> tuple[Any, str]:
    if winreg is None:
        return None, ""
    parts = full_path.replace("/", "\\").split("\\", 1)
    hive = parts[0].upper()
    sub = parts[1] if len(parts) > 1 else ""
    if hive in ("HKCU", "HKEY_CURRENT_USER"):
        from src.core.user_context import get_active_user_context
        uctx = get_active_user_context()
        if uctx.is_shadow_admin and uctx.sid:
            return winreg.HKEY_USERS, f"{uctx.sid}\\{sub}" if sub else uctx.sid
    root = getattr(winreg, ROOT_MAP.get(hive, hive), None)
    return root, sub


def reg_get(full_path: str, name: str, default: Any = None) -> Any:
    if winreg is None:
        return default
    root, sub = _split_path(full_path)
    if root is None:
        return default
    try:
        with winreg.OpenKey(root, sub, 0, winreg.KEY_READ | _wow_flag()) as key:
            val, _ = winreg.QueryValueEx(key, name)
            return val
    except OSError:
        return default


def reg_set_dword(full_path: str, name: str, value: int) -> bool:
    if winreg is None:
        return True
    root, sub = _split_path(full_path)
    if root is None:
        return False
    try:
        with winreg.CreateKeyEx(root, sub, 0, winreg.KEY_WRITE | _wow_flag()) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(value))
        return True
    except OSError:
        return False


def reg_set_sz(full_path: str, name: str, value: str) -> bool:
    if winreg is None:
        return True
    root, sub = _split_path(full_path)
    if root is None:
        return False
    try:
        with winreg.CreateKeyEx(root, sub, 0, winreg.KEY_WRITE | _wow_flag()) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(value))
        return True
    except OSError:
        return False


def reg_delete_value(full_path: str, name: str) -> bool:
    if winreg is None:
        return True
    root, sub = _split_path(full_path)
    if root is None:
        return False
    try:
        with winreg.OpenKey(root, sub, 0, winreg.KEY_WRITE | _wow_flag()) as key:
            winreg.DeleteValue(key, name)
        return True
    except FileNotFoundError:
        return True
    except OSError:
        return False


def reg_key_exists(full_path: str) -> bool:
    if winreg is None:
        return False
    root, sub = _split_path(full_path)
    if root is None:
        return False
    try:
        with winreg.OpenKey(root, sub, 0, winreg.KEY_READ | _wow_flag()):
            return True
    except OSError:
        return False

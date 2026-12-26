"""Safe Windows Registry read/write/delete helpers via winreg (zero console flashes)."""

from __future__ import annotations

import sys
from typing import Any

if sys.platform == "win32":
    import winreg
else:
    winreg = None  # type: ignore[assignment]

ROOT_MAP = {"HKLM": "HKEY_LOCAL_MACHINE", "HKCU": "HKEY_CURRENT_USER", "HKCR": "HKEY_CLASSES_ROOT", "HKU": "HKEY_USERS"}


def _split_path(full_path: str) -> tuple[Any, str]:
    if winreg is None:
        return None, ""
    parts = full_path.replace("/", "\\").split("\\", 1)
    root = getattr(winreg, ROOT_MAP.get(parts[0].upper(), parts[0].upper()), None)
    return root, parts[1] if len(parts) > 1 else ""


def reg_get(full_path: str, name: str, default: Any = None) -> Any:
    if winreg is None:
        return default
    root, sub = _split_path(full_path)
    if root is None:
        return default
    try:
        with winreg.OpenKey(root, sub, 0, winreg.KEY_READ) as key:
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
        with winreg.CreateKeyEx(root, sub, 0, winreg.KEY_WRITE) as key:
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
        with winreg.CreateKeyEx(root, sub, 0, winreg.KEY_WRITE) as key:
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
        with winreg.OpenKey(root, sub, 0, winreg.KEY_WRITE) as key:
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
        with winreg.OpenKey(root, sub, 0, winreg.KEY_READ):
            return True
    except OSError:
        return False

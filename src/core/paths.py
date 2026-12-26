"""Unified path resolution for 32-bit (x86), 64-bit (x64), ARM64, source mode & PyInstaller EXE."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Rabbit's WinForge X (Obsidian Edition)"
EXE_NAME = "RabbitsWinForgeX.exe"


def _native_program_files() -> Path:
    # ProgramW6432 points to true 64-bit Program Files even if running the 32-bit portable EXE on 64-bit Windows
    pf = os.environ.get("ProgramW6432") or os.environ.get("ProgramFiles") or r"C:\Program Files"
    return Path(pf)


INSTALL_DIR = _native_program_files() / "RabbitsWinForgeX"


def system_root() -> Path:
    return Path(os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows")


def system_drive() -> str:
    return (os.environ.get("SystemDrive") or "C:").rstrip("\\")


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"))


def bundle_root() -> Path:
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent.parent


def asset_path(*parts: str) -> Path:
    return bundle_root() / "assets" / Path(*parts)


def ui_cache_path(filename: str) -> Path:
    return bundle_root() / "assets" / "ui_cache" / filename


def data_path(filename: str) -> Path:
    return bundle_root() / "data" / filename


def real_user_home() -> Path:
    from src.core.user_context import get_active_user_context
    return get_active_user_context().profile_dir


def user_work_dir() -> Path:
    """All downloaded installers, scripts, mods & backups live under Downloads\\RabbitsWinForgeX (NEVER %TEMP%)."""
    base = real_user_home() / "Downloads" / "RabbitsWinForgeX"
    base.mkdir(parents=True, exist_ok=True)
    return base


def backups_dir() -> Path:
    d = user_work_dir() / "Backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def installers_dir() -> Path:
    d = user_work_dir() / "Installers"
    d.mkdir(parents=True, exist_ok=True)
    return d


def scripts_dir(sub_folder: str = "") -> Path:
    d = user_work_dir() / sub_folder if sub_folder else user_work_dir() / "Scripts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir() -> Path:
    d = user_work_dir() / "Logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def external_custom_scripts_path() -> Path:
    return user_work_dir() / "custom_scripts.json"


def config_file_path() -> Path:
    return user_work_dir() / "settings.json"


def startup_temp_log_path() -> Path:
    tmp = Path(os.environ.get("TEMP", os.path.expanduser("~")))
    return tmp / "RabbitsWinForgeX_startup.log"

"""Unified path resolution for both source mode and PyInstaller one-file EXE."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Rabbit's WinForge X (Obsidian Edition)"
EXE_NAME = "RabbitsWinForgeX.exe"
INSTALL_DIR = Path(r"C:\Program Files\RabbitsWinForgeX")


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


def user_work_dir() -> Path:
    """All downloaded installers, scripts, and backups live under Downloads\\RabbitsWinForgeX (NEVER %TEMP%)."""
    base = Path(os.path.expanduser("~")) / "Downloads" / "RabbitsWinForgeX"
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

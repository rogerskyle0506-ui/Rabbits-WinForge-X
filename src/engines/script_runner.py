"""Modular Custom Admin Script & Tool Launcher (Section 2).

Checks %USERPROFILE%\\Downloads\\RabbitsWinForgeX\\custom_scripts.json first,
then bundled data/custom_scripts.json. Never stores downloaded scripts in %TEMP%.
Supports both {"version": "1.0", "scripts": [...]} and flat [...] JSON formats.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Any, Callable

from src.core.logger import log
from src.core.os_detect import is_user_admin
from src.core.paths import data_path, external_custom_scripts_path, scripts_dir
from src.core.subprocess_utils import CREATE_NEW_CONSOLE, download_file, ps_escape, sys_tool


def _encode_ps_command(command: str) -> str:
    """Encode a PowerShell command in UTF-16LE Base64 so pipes and quotes never break."""
    return base64.b64encode(command.encode("utf-16-le")).decode("ascii")


def ensure_editable_scripts_json() -> Path:
    ext = external_custom_scripts_path()
    if not ext.exists():
        bundled = data_path("custom_scripts.json")
        if bundled.exists():
            shutil.copy2(bundled, ext)
        else:
            ext.write_text('{\n  "version": "1.0",\n  "scripts": []\n}\n', encoding="utf-8")
    return ext


def _extract_entries(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict):
        scripts = raw.get("scripts")
        if isinstance(scripts, list):
            return [item for item in scripts if isinstance(item, dict)]
    return []


def load_custom_scripts() -> tuple[list[dict[str, Any]], Path]:
    from src.core.backup_manager import get_setup_installer_marker

    ext = external_custom_scripts_path()
    if ext.exists():
        source = ext
    else:
        marker = get_setup_installer_marker()
        if marker is not None and marker.get("include_scripts") is False:
            return [], ext
        source = data_path("custom_scripts.json")
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
        entries = _extract_entries(raw)
        if entries or isinstance(raw, (list, dict)):
            return entries, source
    except Exception as exc:
        log(f"Failed to parse {source}: {exc}", level="ERROR")
    return [], source


def open_scripts_json_in_editor() -> Path:
    path = ensure_editable_scripts_json()
    if sys.platform == "win32":
        subprocess.Popen([sys_tool("notepad.exe"), str(path)])
    return path


def run_script_entry(
    entry: dict[str, Any],
    on_progress: Callable[[int, str], None] | None = None,
) -> tuple[bool, str]:
    mode = str(entry.get("mode", "browser_url")).strip().lower()
    title = str(entry.get("title", "Custom Script"))
    sub_folder = str(entry.get("sub_folder") or "Scripts").strip()
    filename = str(entry.get("filename") or "script.cmd").strip()
    urls = entry.get("urls") or []
    command = str(entry.get("command") or "").strip()
    fallback_url = str(entry.get("fallback_url") or "").strip()
    elevated = bool(entry.get("elevated", True))
    log(f"Running modular script '{title}' (mode={mode})")

    if mode == "browser_url":
        if not fallback_url:
            return False, "No URL configured."
        webbrowser.open(fallback_url)
        return True, f"Opened {fallback_url} in your browser."

    if mode == "powershell_cmd":
        if not command:
            if fallback_url:
                webbrowser.open(fallback_url)
                return True, f"Opened {fallback_url}."
            return False, "No PowerShell command configured."
        if sys.platform != "win32":
            if on_progress:
                on_progress(100, "Preview PowerShell launch")
            return True, f"Preview PowerShell: {command}"

        encoded = _encode_ps_command(command)
        if elevated and not is_user_admin():
            ps_args = f"-NoProfile -ExecutionPolicy Bypass -NoExit -EncodedCommand {encoded}"
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    f"Start-Process powershell.exe -Verb RunAs -ArgumentList '{ps_escape(ps_args)}'",
                ],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-NoExit",
                    "-EncodedCommand",
                    encoded,
                ],
                creationflags=CREATE_NEW_CONSOLE,
            )
        if on_progress:
            on_progress(100, "Launched in PowerShell console")
        return True, f"Launched '{title}' in an interactive PowerShell window."

    if mode == "download_cmd":
        dest_file = scripts_dir(sub_folder) / filename
        ok_dl, last_err = False, "No mirror URLs provided."
        for idx, url in enumerate(urls, start=1):
            if on_progress:
                on_progress(5, f"Downloading from mirror {idx}/{len(urls)}...")
            ok, info = download_file(str(url), dest_file, on_progress=on_progress)
            if ok:
                ok_dl = True
                break
            last_err = info
        if not ok_dl:
            if fallback_url:
                webbrowser.open(fallback_url)
                return False, f"Mirrors failed ({last_err}). Opened fallback page."
            return False, f"Download failed: {last_err}"
        return launch_local_script(dest_file, elevated=elevated)

    return False, f"Unknown script mode: {mode}"


def launch_local_script(script_path: Path, elevated: bool = True) -> tuple[bool, str]:
    if not script_path.exists():
        return False, f"File not found: {script_path}"
    if sys.platform != "win32":
        return True, f"Preview launch: {script_path}"

    already_admin = is_user_admin()
    ext = script_path.suffix.lower()
    if ext == ".ps1":
        if elevated and not already_admin:
            arg = f'-NoProfile -ExecutionPolicy Bypass -NoExit -File "{str(script_path)}"'
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    f"Start-Process powershell.exe -Verb RunAs -WorkingDirectory '{ps_escape(str(script_path.parent))}' -ArgumentList '{ps_escape(arg)}'",
                ],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-File", str(script_path)],
                cwd=str(script_path.parent),
                creationflags=CREATE_NEW_CONSOLE,
            )
    else:
        if elevated and not already_admin:
            cmd_arg = f'/k "{str(script_path)}"'
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    f"Start-Process cmd.exe -Verb RunAs -WorkingDirectory '{ps_escape(str(script_path.parent))}' -ArgumentList '{ps_escape(cmd_arg)}'",
                ],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(
                ["cmd.exe", "/k", str(script_path)],
                cwd=str(script_path.parent),
                creationflags=CREATE_NEW_CONSOLE,
            )
    log(f"Launched interactive script: {script_path}")
    return True, f"Launched {script_path.name} from:\n{script_path.parent}"

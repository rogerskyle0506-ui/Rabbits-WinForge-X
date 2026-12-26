"""Modular Custom Admin Script & Tool Launcher (Section 2).

Checks %USERPROFILE%\\Downloads\\RabbitsWinForgeX\\custom_scripts.json first,
then bundled data/custom_scripts.json. Never stores downloaded scripts in %TEMP%.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Any, Callable

from src.core.logger import log
from src.core.paths import data_path, external_custom_scripts_path, scripts_dir
from src.core.subprocess_utils import CREATE_NEW_CONSOLE, download_file, ps_escape


def ensure_editable_scripts_json() -> Path:
    ext = external_custom_scripts_path()
    if not ext.exists():
        bundled = data_path("custom_scripts.json")
        if bundled.exists():
            shutil.copy2(bundled, ext)
        else:
            ext.write_text("[]\n", encoding="utf-8")
    return ext


def load_custom_scripts() -> tuple[list[dict[str, Any]], Path]:
    ext = external_custom_scripts_path()
    source = ext if ext.exists() else data_path("custom_scripts.json")
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return raw, source
    except Exception as exc:
        log(f"Failed to parse {source}: {exc}", level="ERROR")
    return [], source


def open_scripts_json_in_editor() -> Path:
    path = ensure_editable_scripts_json()
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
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
            return True, f"Preview PowerShell: {command}"
        escaped_cmd = command.replace('"', '`"')
        ps_args = f'-NoProfile -ExecutionPolicy Bypass -NoExit -Command "{escaped_cmd}"'
        if elevated:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                 f"Start-Process powershell.exe -Verb RunAs -ArgumentList '{ps_escape(ps_args)}'"],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-Command", command],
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
    ext = script_path.suffix.lower()
    if ext == ".ps1":
        arg = f'-NoProfile -ExecutionPolicy Bypass -NoExit -File "{str(script_path)}"'
        if elevated:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-Command", f"Start-Process powershell.exe -Verb RunAs -ArgumentList '{ps_escape(arg)}'"],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-File", str(script_path)], creationflags=CREATE_NEW_CONSOLE)
    else:
        cmd_arg = f'/k "{str(script_path)}"'
        if elevated:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-Command",
                 f"Start-Process cmd.exe -Verb RunAs -WorkingDirectory '{ps_escape(str(script_path.parent))}' -ArgumentList '{ps_escape(cmd_arg)}'"],
                creationflags=CREATE_NEW_CONSOLE,
            )
        else:
            subprocess.Popen(["cmd.exe", "/k", str(script_path)], cwd=str(script_path.parent), creationflags=CREATE_NEW_CONSOLE)
    log(f"Launched interactive script: {script_path}")
    return True, f"Launched {script_path.name} from:\n{script_path.parent}"

"""WinGet App Store Engine with Direct Download Fallback (Downloads\\RabbitsWinForgeX\\Installers)."""

from __future__ import annotations

from functools import lru_cache
import json
import os
import shutil
import subprocess
import sys
import webbrowser
from typing import Any, Callable

from src.core.logger import log
from src.core.paths import data_path, installers_dir
from src.core.subprocess_utils import download_file, is_64bit_os, stream_cmd


@lru_cache(maxsize=1)
def load_apps_catalog() -> list[dict[str, Any]]:
    return json.loads(data_path("apps_catalog.json").read_text(encoding="utf-8"))


def has_winget() -> bool:
    return bool(shutil.which("winget")) if sys.platform == "win32" else False


def install_app(
    app: dict[str, Any],
    on_progress: Callable[[int, str], None] | None = None,
) -> tuple[bool, str]:
    name = str(app.get("name", "App"))
    winget_id = str(app.get("winget_id") or "").strip()
    direct_url = str(app.get("direct_url") or "").strip()
    log(f"Install requested: {name} (winget={winget_id or 'none'})")

    if sys.platform != "win32":
        if on_progress:
            on_progress(100, f"Installed {name} (preview)")
        return True, f"Simulated install of {name}."

    if winget_id and has_winget():
        if on_progress:
            on_progress(15, f"Installing {name} via WinGet...")
        cmd = [
            "winget", "install", "--id", winget_id, "-e",
            "--accept-package-agreements", "--accept-source-agreements", "--silent",
        ]
        if not is_64bit_os():
            cmd.extend(["--architecture", "x86"])
        rc, out = stream_cmd(
            cmd,
            on_line=lambda ln: on_progress(55, f"{name}: {ln[:65]}") if on_progress else None,
            on_percent=lambda pct: on_progress(pct, f"Installing {name} ({pct}%)...") if on_progress else None,
            timeout=900,
        )
        if rc == 0 or "already installed" in out.lower():
            if on_progress:
                on_progress(100, f"{name} ready!")
            return True, f"{name} installed cleanly via WinGet."
        log(f"WinGet returned {rc} for {name}; falling back to direct download.", level="WARN")

    if direct_url:
        low = direct_url.lower()
        if any(low.endswith(ext) for ext in (".exe", ".msi", ".zip")):
            fname = f"{app.get('id', 'app')}_{os.path.basename(direct_url.split('?')[0]) or 'setup.exe'}"
            dest = installers_dir() / fname
            ok, info = download_file(direct_url, dest, on_progress=on_progress)
            if ok:
                if dest.suffix.lower() in (".exe", ".msi"):
                    os.startfile(str(dest))  # type: ignore[attr-defined]
                    return True, f"Downloaded {name} to {dest} and launched installer."
                os.startfile(str(dest.parent))  # type: ignore[attr-defined]
                return True, f"Downloaded {name} archive to {dest}."
            return False, f"Direct download failed: {info}"
        webbrowser.open(direct_url)
        if on_progress:
            on_progress(100, f"Opened official page for {name}")
        return True, f"Opened official download page for {name} in your browser."

    return False, f"No WinGet ID or download link available for {name}."

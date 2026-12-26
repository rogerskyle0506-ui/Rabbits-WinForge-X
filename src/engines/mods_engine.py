"""Gaming Mod Hub Engine (PC Games, Steam, Xbox, PS5/PS4/PS3/Vita, Switch & Retro).

Supports:
  - github_release : Queries latest GitHub release API, picks matching asset, downloads into
                     Downloads\\RabbitsWinForgeX\\Mods\\<System>\\<Game>\\, auto-extracts .zip or launches .exe
  - winget         : Silent 1-click install via WinGet with automatic GitHub/direct fallback
  - direct_url     : Downloads file directly into Downloads\\RabbitsWinForgeX\\Mods\\
  - guide_url      : Opens official verified download/guide page cleanly in browser
  - PC Game Folder Auto-Installer : Finds common Steam/Epic/Rockstar folders or lets user pick folder,
                                    backs up replaced files, and extracts PC game mod cleanly.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
from typing import Any, Callable

from src.core.logger import log
from src.core.paths import config_file_path, data_path, user_work_dir
from src.core.subprocess_utils import download_file, stream_cmd, sys_tool
from src.engines.winget_engine import has_winget


def mods_root_dir() -> Path:
    d = user_work_dir() / "Mods"
    d.mkdir(parents=True, exist_ok=True)
    return d


def external_mods_catalog_path() -> Path:
    return user_work_dir() / "gaming_mods_catalog.json"


def _safe_folder(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "", name).strip()
    return cleaned[:48] or "General"


def mod_target_dir(mod: dict[str, Any]) -> Path:
    d = mods_root_dir() / _safe_folder(str(mod.get("system", "general"))) / _safe_folder(str(mod.get("game", "General")))
    d.mkdir(parents=True, exist_ok=True)
    return d


def is_mod_disclaimer_accepted() -> bool:
    cfg = config_file_path()
    if not cfg.exists():
        return False
    try:
        return bool(json.loads(cfg.read_text(encoding="utf-8")).get("mods_risk_accepted", False))
    except Exception:
        return False


def set_mod_disclaimer_accepted(accepted: bool = True) -> None:
    cfg = config_file_path()
    data: dict[str, object] = {}
    if cfg.exists():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["mods_risk_accepted"] = bool(accepted)
    cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_mods_catalog() -> tuple[dict[str, Any], Path]:
    ext = external_mods_catalog_path()
    source = ext if ext.exists() else data_path("gaming_mods_catalog.json")
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("systems"), list) and isinstance(raw.get("mods"), list):
            return raw, source
    except Exception as exc:
        log(f"Failed to load mods catalog from {source}: {exc}", level="ERROR")
    return {"version": "1.2", "systems": [], "mods": []}, source


def open_mods_catalog_in_editor() -> Path:
    ext = external_mods_catalog_path()
    if not ext.exists():
        bundled = data_path("gaming_mods_catalog.json")
        if bundled.exists():
            shutil.copy2(bundled, ext)
    if sys.platform == "win32":
        subprocess.Popen([sys_tool("notepad.exe"), str(ext)])
    return ext


def open_mods_folder() -> Path:
    d = mods_root_dir()
    if sys.platform == "win32":
        subprocess.Popen([sys_tool("explorer.exe"), str(d)])
    return d


def resolve_github_latest_asset(repo: str, match_hint: str = "") -> tuple[bool, str, str, str]:
    """Query GitHub Releases API and pick best matching asset.
    Returns (ok, download_url, filename, tag_name_or_error).
    """
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": "RabbitsWinForgeX/1.2 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception as exc:
        return False, "", "", str(exc)

    tag = str(data.get("tag_name") or "latest")
    assets = data.get("assets") or []
    if not assets:
        zipball = str(data.get("zipball_url") or "")
        if zipball:
            return True, zipball, f"{repo.split('/')[-1]}_{tag}.zip", tag
        return False, "", "", "No release files found."

    hint = (match_hint or "").lower()
    # 1. Prefer exact hint match (skipping .sha256 / .blockmap / .sig / .pdb)
    clean_assets = [
        a for a in assets
        if not any(str(a.get("name", "")).lower().endswith(bad) for bad in (".sha256", ".sig", ".asc", ".blockmap", ".pdb", ".installsize"))
    ]
    pool = clean_assets or assets

    if hint:
        for a in pool:
            name = str(a.get("name", ""))
            if hint in name.lower():
                return True, str(a.get("browser_download_url", "")), name, tag

    # 2. Fallback: prefer Windows .exe / .msi / .zip / .7z / .bin / .pkg / .nro / .vpk
    for ext in (".exe", ".msi", ".zip", ".7z", ".bin", ".pkg", ".nro", ".vpk"):
        for a in pool:
            name = str(a.get("name", ""))
            if name.lower().endswith(ext):
                return True, str(a.get("browser_download_url", "")), name, tag

    first = pool[0]
    return True, str(first.get("browser_download_url", "")), str(first.get("name", "mod_download.bin")), tag


def detect_pc_game_folder(hints: list[str] | None = None) -> Path | None:
    """Look in standard Steam, Epic, GOG, and Rockstar folders on C:-F: drives for a matching game folder."""
    if sys.platform != "win32" or not hints:
        return None
    base_roots = [
        r"Program Files (x86)\Steam\steamapps\common",
        r"Program Files\Epic Games",
        r"Program Files\Rockstar Games",
        r"Program Files (x86)\GOG Galaxy\Games",
        r"SteamLibrary\steamapps\common",
        r"Games",
    ]
    for drive in ("C:", "D:", "E:", "F:"):
        for rel in base_roots:
            root = Path(drive + "\\" + rel)
            if not root.exists():
                continue
            for hint in hints:
                candidate = root / hint
                if candidate.is_dir():
                    return candidate
    return None


def safe_extract_zip(zip_path: Path, dest_dir: Path, backup_dir: Path | None = None) -> tuple[bool, int, str]:
    """Safely extract a ZIP archive (blocking path traversal) with optional backup of overwritten files."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            dest_resolved = dest_dir.resolve()
            for member in zf.infolist():
                if member.is_dir():
                    continue
                target = (dest_dir / member.filename).resolve()
                if not str(target).startswith(str(dest_resolved)):
                    return False, extracted, f"Blocked unsafe archive path: {member.filename}"
                target.parent.mkdir(parents=True, exist_ok=True)
                if backup_dir is not None and target.exists():
                    b_target = backup_dir / member.filename
                    b_target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, b_target)
                with zf.open(member, "r") as src_fp, open(target, "wb") as dst_fp:
                    shutil.copyfileobj(src_fp, dst_fp)
                extracted += 1
        return True, extracted, f"Extracted {extracted} file(s) to {dest_dir}"
    except Exception as exc:
        return False, extracted, str(exc)


def download_or_install_mod(
    mod: dict[str, Any],
    install_to_game_dir: Path | None = None,
    on_progress: Callable[[int, str], None] | None = None,
) -> tuple[bool, str]:
    """Automate downloading, extracting, or installing a mod cleanly into Downloads\\RabbitsWinForgeX\\Mods."""
    name = str(mod.get("name", "Mod"))
    mode = str(mod.get("mode", "guide_url")).lower()
    winget_id = str(mod.get("winget_id") or "").strip()
    gh_repo = str(mod.get("github_repo") or "").strip()
    asset_match = str(mod.get("asset_match") or "").strip()
    direct_url = str(mod.get("direct_url") or "").strip()
    fallback_url = str(mod.get("fallback_url") or "").strip()
    target_folder = mod_target_dir(mod)

    log(f"Mod Hub action: '{name}' (mode={mode}, game_dir={install_to_game_dir})")

    if sys.platform != "win32":
        if on_progress:
            on_progress(100, f"Preview complete: {name}")
        return True, f"Simulated download/install of {name}."

    # 1. WinGet direct silent PC install
    if mode == "winget" and winget_id and has_winget():
        if on_progress:
            on_progress(15, f"Installing {name} via WinGet...")
        cmd = [
            "winget", "install", "--id", winget_id, "-e",
            "--accept-package-agreements", "--accept-source-agreements", "--silent",
        ]
        rc, out = stream_cmd(
            cmd,
            on_line=lambda ln: on_progress(55, f"{name}: {ln[:65]}") if on_progress else None,
            on_percent=lambda pct: on_progress(pct, f"Installing {name} ({pct}%)...") if on_progress else None,
            timeout=900,
        )
        if rc == 0 or "already installed" in out.lower():
            if on_progress:
                on_progress(100, f"{name} installed!")
            return True, f"{name} installed cleanly to your PC via WinGet!"
        log(f"WinGet returned {rc} for {name}, trying fallback...", level="WARN")

    # 2. GitHub Latest Release auto-download
    dl_url = direct_url
    fname = ""
    tag_note = ""
    if gh_repo and (mode == "github_release" or (mode == "winget" and not dl_url)):
        if on_progress:
            on_progress(8, f"Checking latest release for {name}...")
        ok_gh, resolved_url, resolved_name, tag = resolve_github_latest_asset(gh_repo, asset_match)
        if ok_gh and resolved_url:
            dl_url = resolved_url
            fname = resolved_name
            tag_note = f" ({tag})"
        else:
            log(f"GitHub release lookup failed for {gh_repo}: {tag}", level="WARN")

    if dl_url:
        if not fname:
            fname = os.path.basename(dl_url.split("?")[0]) or f"{mod.get('id', 'mod')}.zip"
        dest_file = target_folder / fname
        ok_dl, info = download_file(dl_url, dest_file, on_progress=on_progress, timeout=120)
        if not ok_dl:
            if fallback_url:
                webbrowser.open(fallback_url)
                return False, f"Download failed ({info}). Opened official release page in browser."
            return False, f"Download failed: {info}"

        ext = dest_file.suffix.lower()
        # If user picked a PC game folder & downloaded a ZIP, extract directly into game folder with automatic backup!
        if install_to_game_dir is not None and ext == ".zip":
            if on_progress:
                on_progress(95, f"Installing {name} into {install_to_game_dir.name}...")
            backup_dir = target_folder / f"Backup_Before_{_safe_folder(name)}"
            ok_ex, count, ex_msg = safe_extract_zip(dest_file, install_to_game_dir, backup_dir=backup_dir)
            if on_progress:
                on_progress(100, "Installed into game folder!" if ok_ex else "Extract failed")
            if ok_ex:
                return True, (
                    f"Installed {name}{tag_note} ({count} files) directly into:\n{install_to_game_dir}\n\n"
                    f"Archive saved in: {dest_file}\n"
                    f"Any replaced original files were backed up in: {backup_dir}"
                )
            return False, f"Could not extract into game folder: {ex_msg}"

        # If it's a Windows .exe / .msi PC mod installer, launch it directly!
        if ext in (".exe", ".msi") and bool(mod.get("pc_installable", False)):
            os.startfile(str(dest_file))  # type: ignore[attr-defined]
            return True, f"Downloaded {name}{tag_note} to:\n{dest_file}\n\nLaunched the Windows installer automatically!"

        # If it's a ZIP archive, auto-extract cleanly into a subfolder and open it!
        if ext == ".zip":
            unpack_dir = target_folder / dest_file.stem
            ok_ex, count, _ = safe_extract_zip(dest_file, unpack_dir)
            os.startfile(str(unpack_dir if ok_ex else target_folder))  # type: ignore[attr-defined]
            if ok_ex:
                return True, f"Downloaded & extracted {name}{tag_note} ({count} files) into:\n{unpack_dir}"
            return True, f"Downloaded {name}{tag_note} to:\n{dest_file}"

        # Other files (.7z, .bin, .pkg, .nro, .vpk, etc.) -> open containing folder
        os.startfile(str(target_folder))  # type: ignore[attr-defined]
        return True, f"Downloaded {name}{tag_note} cleanly to:\n{dest_file}"

    # 3. Official page fallback
    if fallback_url:
        webbrowser.open(fallback_url)
        if on_progress:
            on_progress(100, f"Opened official page for {name}")
        return True, f"Opened the official download page for {name} in your browser."

    return False, f"No download source configured for {name}."

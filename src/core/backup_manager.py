"""Safety Backup Manager (Restore Points + JSON Rollback Snapshots) & Guided PC Installer."""

from __future__ import annotations

import datetime
import json
import shutil
import sys
from pathlib import Path
from typing import Callable

from src.core.logger import log
from src.core.paths import EXE_NAME, INSTALL_DIR, asset_path, backups_dir, config_file_path, is_frozen
from src.core.subprocess_utils import ps_escape, run_ps

SNAPSHOT_KEYS = [
    r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
    r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate",
    r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection",
    r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsAI",
    r"HKCU\Software\Policies\Microsoft\Windows\WindowsCopilot",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR",
    r"HKLM\SOFTWARE\Microsoft\Windows\Dwm",
]


def get_setup_installer_marker() -> dict[str, object] | None:
    """Check if the app was installed via the Windows Setup Wizard (RabbitsWinForgeX-Setup.exe)."""
    candidates: list[Path] = [INSTALL_DIR / "installed_by_setup.json"]
    if is_frozen():
        candidates.insert(0, Path(sys.executable).resolve().parent / "installed_by_setup.json")
    for p in candidates:
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
    return None


def is_setup_completed() -> bool:
    marker = get_setup_installer_marker()
    if marker and bool(marker.get("installed_by_setup", False)):
        return True
    cfg = config_file_path()
    if not cfg.exists():
        return False
    try:
        return bool(json.loads(cfg.read_text(encoding="utf-8")).get("setup_completed", False))
    except Exception:
        return False


def mark_setup_completed() -> None:
    cfg = config_file_path()
    data: dict[str, object] = {}
    if cfg.exists():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["setup_completed"] = True
    data["installed_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")


def save_json_rollback_snapshot(tag: str = "manual") -> Path:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_path = backups_dir() / f"snapshot_{tag}_{ts}.json"
    snapshot: dict[str, object] = {
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "tag": tag,
        "registry": {},
    }
    if sys.platform == "win32":
        keys_literal = ",".join(f"'{ps_escape(k)}'" for k in SNAPSHOT_KEYS)
        ps = (
            "$result = @{}\n"
            f"foreach ($k in @({keys_literal})) {{\n"
            "    $psPath = 'Registry::' + $k\n"
            "    if (Test-Path $psPath) {\n"
            "        $props = Get-ItemProperty -Path $psPath -ErrorAction SilentlyContinue\n"
            "        if ($props) {\n"
            "            $clean = @{}\n"
            "            foreach ($p in $props.PSObject.Properties) {\n"
            "                if ($p.Name -notlike 'PS*') { $clean[$p.Name] = $p.Value }\n"
            "            }\n"
            "            $result[$k] = $clean\n"
            "        }\n"
            "    }\n"
            "}\n"
            "$result | ConvertTo-Json -Depth 5 -Compress\n"
        )
        rc, out, _ = run_ps(ps, timeout=30)
        if rc == 0 and out:
            try:
                snapshot["registry"] = json.loads(out)
            except Exception:
                snapshot["registry"] = {}
    snap_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    log(f"Saved JSON undo snapshot: {snap_path}")
    return snap_path


def create_safety_backup(on_status: Callable[[str], None] | None = None) -> tuple[bool, str]:
    def _emit(msg: str) -> None:
        log(msg)
        if on_status:
            on_status(msg)

    _emit("Saving local JSON undo snapshot...")
    snap = save_json_rollback_snapshot("pre_setup")
    if sys.platform != "win32":
        return True, f"JSON snapshot saved ({snap.name}). Restore Point runs on Windows."

    _emit("Auto-enabling System Protection on C: drive if needed...")
    ps = (
        "$ErrorActionPreference = 'Stop'\n"
        "try { Enable-ComputerRestore -Drive ($env:SystemDrive + '\\') } catch {}\n"
        "$srKey = 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\SystemRestore'\n"
        "if (-not (Test-Path $srKey)) { New-Item -Path $srKey -Force | Out-Null }\n"
        "Set-ItemProperty -Path $srKey -Name 'SystemRestorePointCreationFrequency' -Type DWord -Value 0 -Force\n"
        "Checkpoint-Computer -Description 'Rabbits WinForge X Safety Backup' -RestorePointType 'MODIFY_SETTINGS'\n"
        "Write-Output 'RESTORE_POINT_OK'\n"
    )
    _emit("Creating Windows System Restore Point (15-30 seconds)...")
    rc, out, err = run_ps(ps, timeout=120)
    if rc == 0 and "RESTORE_POINT_OK" in out:
        _emit("Safety Backup complete: System Restore Point + JSON snapshot created!")
        return True, f"System Restore Point created and JSON undo snapshot saved to:\n{snap}"
    _emit(f"JSON snapshot saved, but Restore Point returned warning: {err or out}")
    return False, f"Local JSON snapshot saved ({snap.name}), but Windows System Restore returned:\n{err or out}"


def install_to_pc(on_status: Callable[[str], None] | None = None) -> tuple[bool, str]:
    def _emit(msg: str) -> None:
        log(msg)
        if on_status:
            on_status(msg)

    if sys.platform != "win32":
        mark_setup_completed()
        return True, "Setup marked complete (preview mode)."

    try:
        INSTALL_DIR.mkdir(parents=True, exist_ok=True)
        target_exe = INSTALL_DIR / EXE_NAME
        target_ico = INSTALL_DIR / "rabbit_icon.ico"

        ico_src = asset_path("rabbit_icon.ico")
        if ico_src.exists():
            shutil.copy2(ico_src, target_ico)
            _emit(f"Copied custom icon -> {target_ico}")

        if is_frozen():
            current_exe = Path(sys.executable).resolve()
            if current_exe != target_exe.resolve():
                shutil.copy2(current_exe, target_exe)
                _emit(f"Installed standalone utility -> {target_exe}")
            shortcut_target = str(target_exe)
            shortcut_args = ""
        else:
            shortcut_target = sys.executable
            shortcut_args = f'"{Path(__file__).resolve().parent.parent.parent / "main.py"}"'
            _emit("Source mode — shortcuts point to main.py.")

        icon_loc = str(target_ico) if target_ico.exists() else shortcut_target
        _emit("Creating Desktop, Start Menu, and Right-Click -> Send To shortcuts...")
        ps = (
            "$ws = New-Object -ComObject WScript.Shell\n"
            "$targets = @(\n"
            "    (Join-Path ([Environment]::GetFolderPath('Desktop')) \"Rabbit's WinForge X.lnk\"),\n"
            "    (Join-Path ([Environment]::GetFolderPath('CommonStartMenu')) \"Programs\\Rabbit's WinForge X.lnk\"),\n"
            "    (Join-Path $env:APPDATA \"Microsoft\\Windows\\SendTo\\Rabbit's WinForge X.lnk\")\n"
            ")\n"
            "foreach ($lnk in $targets) {\n"
            "    $sc = $ws.CreateShortcut($lnk)\n"
            f"    $sc.TargetPath = '{ps_escape(shortcut_target)}'\n"
            f"    $sc.Arguments = '{ps_escape(shortcut_args)}'\n"
            f"    $sc.WorkingDirectory = '{ps_escape(str(INSTALL_DIR))}'\n"
            f"    $sc.IconLocation = '{ps_escape(icon_loc)},0'\n"
            "    $sc.Description = \"Rabbit's WinForge X (Obsidian Edition)\"\n"
            "    $sc.Save()\n"
            "}\n"
            "Write-Output 'SHORTCUTS_OK'\n"
        )
        rc, out, err = run_ps(ps, timeout=30)
        mark_setup_completed()
        if rc == 0 and "SHORTCUTS_OK" in out:
            _emit("Installation complete! Opening Main Control Center...")
            return True, f"Installed cleanly to {INSTALL_DIR} with Desktop, Start Menu & Send To shortcuts."
        return True, f"Installed to {INSTALL_DIR}. (Shortcut notice: {err})"
    except Exception as exc:
        _emit(f"Install error: {exc}")
        return False, str(exc)

"""Rabbit's WinForge X (Obsidian Edition) — Windows 10 / 11 / 12 System Utility (v1.0)."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path


def _show_fatal_error(title: str, detail: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, detail)
        root.destroy()
    except Exception:
        print(f"{title}\n{detail}", file=sys.stderr)


def main() -> None:
    from src.core.logger import init_crash_safety, log, log_exception
    from src.core.menu_music import music_player
    from src.core.paths import startup_temp_log_path

    init_crash_safety()
    log("Launching Rabbit's WinForge X (Obsidian Edition) v1.0")

    try:
        from src.ui.app_shell import launch_app

        music_player.start()
        launch_app()
    except Exception as exc:
        tb = log_exception("Fatal startup/runtime crash", exc)
        _show_fatal_error(
            "Rabbit's WinForge X (Obsidian Edition) — Startup Error",
            f"Something went wrong while opening the app:\n\n{exc}\n\n"
            f"A crash log was saved to:\n{startup_temp_log_path()}\n\n"
            f"Technical summary:\n{tb[-600:]}",
        )
    finally:
        music_player.stop()


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    try:
        main()
    except BaseException as fatal:
        _show_fatal_error(
            "Rabbit's WinForge X (Obsidian Edition) — Fatal Error",
            f"{fatal}\n\n{traceback.format_exc()[-600:]}",
        )

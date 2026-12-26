"""Auto-looping background soundtrack via native Windows winsound.PlaySound (NO mute, NO slider)."""

from __future__ import annotations

import sys
from pathlib import Path

from src.core.logger import log
from src.core.paths import asset_path


class MenuMusicPlayer:
    def __init__(self) -> None:
        self._playing = False
        self._active_file: Path | None = None

    @property
    def is_playing(self) -> bool:
        return self._playing

    @property
    def status_label(self) -> str:
        if self._playing:
            return "Audio: WinForge X Obsidian Loop (50%)"
        return "Audio: Standby (Drop MP3/WAV into assets/)"

    def start(self) -> None:
        if self._playing or sys.platform != "win32":
            return
        wav = asset_path("menu_music.wav")
        if not wav.exists():
            wavs = sorted(asset_path().glob("*.wav"))
            if not wavs:
                return
            wav = wavs[0]
        try:
            import winsound

            winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
            self._playing = True
            self._active_file = wav
            log(f"Menu music started: {wav.name}")
        except Exception as exc:
            log(f"Menu music unavailable: {exc}", level="WARN")

    def stop(self) -> None:
        if sys.platform != "win32":
            return
        try:
            import winsound

            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        self._playing = False


music_player = MenuMusicPlayer()

"""Section 5: Gaming Command Center (FPS Switches, Stutter Fixes & All Game Launchers)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.gaming_engine import (
    check_directstorage_and_rebar,
    clean_shader_caches,
    clear_epic_webcache,
    clear_steam_cache,
    get_gaming_states,
    open_controller_panel,
    repair_xbox_and_gaming_services,
    toggle_disable_mpo,
    toggle_game_mode,
    toggle_gamebar_dvr,
    toggle_hags,
    toggle_mouse_acceleration,
    toggle_vbs_gaming_boost,
    toggle_windowed_optimizations,
)
from src.engines.winget_engine import install_app, load_apps_catalog
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, TweakRow, make_card, make_section_banner


class GamingTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._rows: dict[str, TweakRow] = {}
        self._build()
        bus.subscribe("state_changed", lambda _: self.refresh_states())
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro())
        self.refresh_states()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "gaming",
            "Section 5 — Gaming Command Center (FPS, Stutter Fixes & All Launchers)",
            "Reversible FPS Switches, GPU Shader Cache Cleaner, DirectStorage/ReBAR Check & Full Launcher Hub",
        )

        # Card 1: Reversible Gaming & Latency Switches
        c1 = make_card(self.inner, "Reversible Gaming & FPS Switches", "Every switch shows its live status and can be turned back to default in 1 click.")
        self._rows["game_mode"] = TweakRow(c1, self.ctx, "Windows Game Mode", "Prioritizes CPU & GPU threads for your active game and pauses background update restarts.", r"HKCU\Software\Microsoft\GameBar\AutoGameModeEnabled=1", lambda: self._run("Game Mode ON", lambda: toggle_game_mode(True)), lambda: self._run("Game Mode OFF", lambda: toggle_game_mode(False)))
        self._rows["hags"] = TweakRow(c1, self.ctx, "Hardware-Accelerated GPU Scheduling (HAGS)", "Lets modern GPUs schedule their own VRAM queues (required for DLSS Frame Gen).", r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers\HwSchMode=2", lambda: self._run("HAGS ON", lambda: toggle_hags(True)), lambda: self._run("HAGS OFF", lambda: toggle_hags(False)))
        self._rows["windowed_opt"] = TweakRow(c1, self.ctx, "Optimizations for Windowed Games", "Lowers frame latency and unlocks Auto HDR / VRR in borderless windowed games.", r"DirectX\UserGpuPreferences\SwapEffectUpgradeEnable=1", lambda: self._run("Windowed Optimizations ON", lambda: toggle_windowed_optimizations(True)), lambda: self._run("Windowed Optimizations OFF", lambda: toggle_windowed_optimizations(False)))
        self._rows["mpo_disabled"] = TweakRow(c1, self.ctx, "Disable MPO (Fix Alt-Tab Flicker & Black Screens)", "Sets OverlayTestMode=5 to eliminate multi-monitor/browser-video stutter while gaming.", r"HKLM\SOFTWARE\Microsoft\Windows\Dwm\OverlayTestMode=5", lambda: self._run("Disable MPO", lambda: toggle_disable_mpo(True)), lambda: self._run("Restore MPO", lambda: toggle_disable_mpo(False)), "MPO OFF", "DEFAULT")
        self._rows["vbs_off"] = TweakRow(c1, self.ctx, "VBS / Memory Integrity Gaming Boost (FPS vs. Security)", "Turning Memory Integrity OFF can boost CPU-bound FPS by 3-8%, but reduces kernel isolation.", r"DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity\Enabled=0", lambda: self._run("Disable VBS (Max FPS)", lambda: toggle_vbs_gaming_boost(True)), lambda: self._run("Enable VBS (Max Security)", lambda: toggle_vbs_gaming_boost(False)), "FPS BOOST", "SECURITY ON")
        self._rows["gamebar_off"] = TweakRow(c1, self.ctx, "Disable Game Bar & Background DVR Capture", "Stops hidden background screen recording from eating GPU frames.", r"GameDVR\AppCaptureEnabled=0 & GameConfigStore\GameDVR_Enabled=0", lambda: self._run("Disable Game Bar/DVR", lambda: toggle_gamebar_dvr(True)), lambda: self._run("Enable Game Bar/DVR", lambda: toggle_gamebar_dvr(False)), "DISABLED", "ACTIVE")
        self._rows["mouse_accel_off"] = TweakRow(c1, self.ctx, "Disable Mouse Acceleration (Raw 1:1 Aim)", "Turns off 'Enhance pointer precision' for consistent competitive FPS aim.", r"HKCU\Control Panel\Mouse\MouseSpeed=0", lambda: self._run("Disable Mouse Accel", lambda: toggle_mouse_acceleration(True)), lambda: self._run("Restore Mouse Accel", lambda: toggle_mouse_acceleration(False)), "RAW 1:1", "DEFAULT")

        # Card 2: GPU Shader Cache Cleaner, DirectStorage/ReBAR & Launcher Repairs
        c2 = make_card(self.inner, "1-Click GPU Shader Cleaner, Hardware Check & Launcher Repairs", "Quick fixes for corrupted shaders, broken Xbox Gaming Services, and slow Steam/Epic caches.")
        q1 = tk.Frame(c2, bg=COLORS["card"])
        q1.pack(fill="x", pady=(0, 8))
        ObsidianButton(q1, "Clean GPU & DX Shader Cache", lambda: self._run("Clean Shader Caches", clean_shader_caches), self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(q1, "Check DirectStorage & ReBAR", self._check_ds_rebar, self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(q1, "Controller Calibration (joy.cpl)", open_controller_panel, self.ctx.images, variant="steel", size="md").pack(side="left")

        q2 = tk.Frame(c2, bg=COLORS["card"])
        q2.pack(fill="x", pady=(0, 6))
        ObsidianButton(q2, "Repair Xbox & Gaming Services", lambda: self._run("Repair Xbox Services", repair_xbox_and_gaming_services), self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(q2, "Clear Steam Web Cache", lambda: self._run("Clear Steam Cache", clear_steam_cache), self.ctx.images, variant="steel", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(q2, "Clear Epic WebCache", lambda: self._run("Clear Epic Cache", clear_epic_webcache), self.ctx.images, variant="steel", size="md").pack(side="left")

        self.hw_info = tk.Label(c2, text="", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card"], anchor="w", justify="left")
        self.hw_info.pack(fill="x", pady=(4, 0))

        # Card 3: All Major Game Launchers, Runtimes & Tuning Tools Hub
        c3 = make_card(self.inner, "All Major Game Launchers, Runtimes & Pro Tools Hub", "Installs cleanly via WinGet (with automatic direct download fallback).")
        self.dl_pbar = ttk.Progressbar(c3, style="Cyan.Horizontal.TProgressbar", maximum=100)
        self.dl_pbar.pack(fill="x", pady=(0, 4))
        self.dl_status = tk.Label(c3, text="Select any launcher, runtime, or gaming tool below to install.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.dl_status.pack(fill="x", pady=(0, 8))

        gaming_apps = [a for a in load_apps_catalog() if a.get("category") in ("Gaming Launchers", "Gaming Runtimes", "Gaming Tools")]
        grid = tk.Frame(c3, bg=COLORS["card"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        for idx, app in enumerate(gaming_apps):
            card = tk.Frame(grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=4)
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=8, pady=6)
            tk.Label(left, text=app["name"], font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w").pack(fill="x")
            tk.Label(left, text=app["plain"], font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", wraplength=260, justify="left").pack(fill="x")
            ObsidianButton(card, "Install", lambda a=app: self._install_tool(a), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=6, pady=6)

    def _run(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Gaming Change", f"Apply '{title}' now?"):
            return
        self.ctx.run_bg(title, fn, on_done=lambda res: (self.refresh_states(), self.ctx.info(title, res[1])))

    def _check_ds_rebar(self) -> None:
        self.ctx.run_bg("Check DirectStorage & ReBAR", check_directstorage_and_rebar, on_done=lambda txt: self.hw_info.configure(text=txt))

    def _install_tool(self, app: dict[str, Any]) -> None:
        self.dl_pbar["value"] = 0
        self.dl_status.configure(text=f"Starting {app['name']}...")

        def _task():
            return install_app(app, on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.dl_pbar.configure(value=pv), self.dl_status.configure(text=mv))))

        self.ctx.run_bg(f"Install {app['name']}", _task, on_done=lambda res: self.dl_status.configure(text=res[1]))

    def refresh_states(self) -> None:
        st = get_gaming_states()
        for k, row in self._rows.items():
            row.set_state(bool(st.get(k, False)))

    def _on_pro(self) -> None:
        for r in self._rows.values():
            r.update_pro_visibility()

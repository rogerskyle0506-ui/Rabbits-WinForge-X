"""Section 5: Gaming Command Center — FPS/Stutter/Launchers + Dedicated Gaming Mod Hub."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk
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
from src.engines.mods_engine import (
    detect_pc_game_folder,
    download_or_install_mod,
    is_mod_disclaimer_accepted,
    load_mods_catalog,
    open_mods_catalog_in_editor,
    open_mods_folder,
    set_mod_disclaimer_accepted,
)
from src.engines.winget_engine import install_app, load_apps_catalog
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, TweakRow, make_card, make_section_banner


class GamingTab(tk.Frame):
    """Section 5 shell with instant sub-menu switching between FPS/Launchers and Gaming Mod Hub."""

    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._rows: dict[str, TweakRow] = {}
        self._submode = "fps"
        self._mods_unlocked = is_mod_disclaimer_accepted()
        self._mods_catalog, self._mods_source = load_mods_catalog()
        self._selected_system = "pc_games"
        self._selected_game = "All Games"
        self._mod_search = tk.StringVar(value="")
        self._build()
        bus.subscribe("state_changed", lambda _: self.refresh_states())
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro())
        self.refresh_states()

    def _build(self) -> None:
        # Top Sub-Menu Switcher inside Section 5
        sub_bar = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        sub_bar.pack(fill="x", side="top")

        tk.Label(sub_bar, text="GAMING COMMAND:", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["sidebar"]).pack(side="left", padx=(14, 10), pady=8)
        self.btn_sub_fps = ObsidianButton(sub_bar, "FPS, Stutter Fixes & Launchers", lambda: self._switch_sub("fps"), self.ctx.images, variant="cyan", size="md")
        self.btn_sub_fps.pack(side="left", padx=(0, 8), pady=6)
        self.btn_sub_mods = ObsidianButton(sub_bar, "Gaming Mod Hub (PC / Consoles)", lambda: self._switch_sub("mods"), self.ctx.images, variant="primary", size="md")
        self.btn_sub_mods.pack(side="left", pady=6)

        self.sub_hint = tk.Label(sub_bar, text="Includes PC, Steam, Xbox, PS5/PS4, Switch & Retro Mods", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"])
        self.sub_hint.pack(side="right", padx=14)

        # Sub-View Container
        self.view_host = tk.Frame(self, bg=COLORS["bg"])
        self.view_host.pack(fill="both", expand=True)

        self.fps_view = ScrollableFrame(self.view_host)
        self._build_fps_view(self.fps_view.inner)

        self.mods_view = tk.Frame(self.view_host, bg=COLORS["bg"])
        self._build_mods_view(self.mods_view)

        self._switch_sub("fps")

    def _switch_sub(self, mode: str) -> None:
        self._submode = mode
        if mode == "fps":
            self.mods_view.pack_forget()
            self.fps_view.pack(fill="both", expand=True)
        else:
            self.fps_view.pack_forget()
            self.mods_view.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # SUB-MENU A: FPS, STUTTER FIXES & ALL LAUNCHERS
    # ------------------------------------------------------------------
    def _build_fps_view(self, parent: tk.Frame) -> None:
        make_section_banner(
            parent, self.ctx, "gaming",
            "Section 5 — Gaming Command Center (FPS, Stutter Fixes & All Launchers)",
            "Reversible FPS Switches, GPU Shader Cache Cleaner, DirectStorage/ReBAR Check & Full Launcher Hub",
        )

        c1 = make_card(parent, "Reversible Gaming & FPS Switches", "Every switch shows its live status and can be turned back to default in 1 click.")
        self._rows["game_mode"] = TweakRow(c1, self.ctx, "Windows Game Mode", "Prioritizes CPU & GPU threads for your active game and pauses background update restarts.", r"HKCU\Software\Microsoft\GameBar\AutoGameModeEnabled=1", lambda: self._run("Game Mode ON", lambda: toggle_game_mode(True)), lambda: self._run("Game Mode OFF", lambda: toggle_game_mode(False)))
        self._rows["hags"] = TweakRow(c1, self.ctx, "Hardware-Accelerated GPU Scheduling (HAGS)", "Lets modern GPUs schedule their own VRAM queues (required for DLSS Frame Gen).", r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers\HwSchMode=2", lambda: self._run("HAGS ON", lambda: toggle_hags(True)), lambda: self._run("HAGS OFF", lambda: toggle_hags(False)))
        self._rows["windowed_opt"] = TweakRow(c1, self.ctx, "Optimizations for Windowed Games", "Lowers frame latency and unlocks Auto HDR / VRR in borderless windowed games.", r"DirectX\UserGpuPreferences\SwapEffectUpgradeEnable=1", lambda: self._run("Windowed Optimizations ON", lambda: toggle_windowed_optimizations(True)), lambda: self._run("Windowed Optimizations OFF", lambda: toggle_windowed_optimizations(False)))
        self._rows["mpo_disabled"] = TweakRow(c1, self.ctx, "Disable MPO (Fix Alt-Tab Flicker & Black Screens)", "Sets OverlayTestMode=5 to eliminate multi-monitor/browser-video stutter while gaming.", r"HKLM\SOFTWARE\Microsoft\Windows\Dwm\OverlayTestMode=5", lambda: self._run("Disable MPO", lambda: toggle_disable_mpo(True)), lambda: self._run("Restore MPO", lambda: toggle_disable_mpo(False)), "MPO OFF", "DEFAULT")
        self._rows["vbs_off"] = TweakRow(c1, self.ctx, "VBS / Memory Integrity Gaming Boost (FPS vs. Security)", "Turning Memory Integrity OFF can boost CPU-bound FPS by 3-8%, but reduces kernel isolation.", r"DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity\Enabled=0", lambda: self._run("Disable VBS (Max FPS)", lambda: toggle_vbs_gaming_boost(True)), lambda: self._run("Enable VBS (Max Security)", lambda: toggle_vbs_gaming_boost(False)), "FPS BOOST", "SECURITY ON")
        self._rows["gamebar_off"] = TweakRow(c1, self.ctx, "Disable Game Bar & Background DVR Capture", "Stops hidden background screen recording from eating GPU frames.", r"GameDVR\AppCaptureEnabled=0 & GameConfigStore\GameDVR_Enabled=0", lambda: self._run("Disable Game Bar/DVR", lambda: toggle_gamebar_dvr(True)), lambda: self._run("Enable Game Bar/DVR", lambda: toggle_gamebar_dvr(False)), "DISABLED", "ACTIVE")
        self._rows["mouse_accel_off"] = TweakRow(c1, self.ctx, "Disable Mouse Acceleration (Raw 1:1 Aim)", "Turns off 'Enhance pointer precision' for consistent competitive FPS aim.", r"HKCU\Control Panel\Mouse\MouseSpeed=0", lambda: self._run("Disable Mouse Accel", lambda: toggle_mouse_acceleration(True)), lambda: self._run("Restore Mouse Accel", lambda: toggle_mouse_acceleration(False)), "RAW 1:1", "DEFAULT")

        c2 = make_card(parent, "1-Click GPU Shader Cleaner, Hardware Check & Launcher Repairs", "Quick fixes for corrupted shaders, broken Xbox Gaming Services, and slow Steam/Epic caches.")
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

        c3 = make_card(parent, "All Major Game Launchers, Runtimes & Pro Tools Hub", "Installs cleanly via WinGet (with automatic direct download fallback).")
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

    # ------------------------------------------------------------------
    # SUB-MENU B: GAMING MOD HUB (STRICT RISK GATE + 3-STEP BROWSER)
    # ------------------------------------------------------------------
    def _build_mods_view(self, parent: tk.Frame) -> None:
        # Docked Bottom Mod Download Progress Bar
        dock = tk.Frame(parent, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        dock.pack(fill="x", side="bottom")
        self.mod_status = tk.Label(dock, text="Gaming Mod Hub Ready — Pick a System -> Game -> Mod.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.mod_status.pack(side="left", padx=12, pady=8)
        self.mod_pbar = ttk.Progressbar(dock, style="Obsidian.Horizontal.TProgressbar", maximum=100, length=260)
        self.mod_pbar.pack(side="right", padx=12, pady=8)

        self.mods_scroller = ScrollableFrame(parent)
        self.mods_scroller.pack(fill="both", expand=True)
        self._render_mods_body()

    def _render_mods_body(self) -> None:
        inner = self.mods_scroller.inner
        for w in inner.winfo_children():
            w.destroy()

        make_section_banner(
            inner, self.ctx, "gaming",
            "Gaming Mod Hub — PC, Steam, Xbox, PS5 / PS4, Switch & Retro",
            "Simple 3-Step Browser: 1. Pick System -> 2. Pick Game -> 3. Click Download or Install to PC",
        )

        # MANDATORY STRICT RISK & BAN WARNING GATE
        if not self._mods_unlocked:
            gate = tk.Frame(inner, bg="#1C1014", highlightbackground=COLORS["crimson"], highlightthickness=2)
            gate.pack(fill="x", padx=16, pady=(4, 14))
            gbody = tk.Frame(gate, bg="#1C1014")
            gbody.pack(fill="x", padx=20, pady=18)

            tk.Label(gbody, text="STRICT WARNING — READ BEFORE ACCESSING GAME MODS", font=FONTS["h1"], fg=COLORS["crimson"], bg="#1C1014", anchor="w").pack(fill="x", pady=(0, 8))
            warn_text = (
                "1. ACCOUNT, CONSOLE & DEVICE BAN RISK: Using mods, script hooks, or custom firmware can get your "
                "gaming accounts (Steam/VAC, Rockstar, Xbox Live, PSN, Nintendo Online, anti-cheat games) or consoles "
                "PERMANENTLY BANNED, suspended, or locked out of online services.\n\n"
                "2. HARDWARE & SAVE FILE RISK: Modifying console firmware (PS5, PS4, Switch, Xbox, 3DS, Vita) or game "
                "files carries a risk of corrupted saves or bricked hardware if done carelessly. Always back up your "
                "saves and console NAND first, and keep modded consoles/games OFFLINE.\n\n"
                "3. PERSONAL ENJOYMENT & CODING KNOWLEDGE ONLY: This Gaming Mod Hub is provided strictly for personal "
                "offline enjoyment, single-player customization, and coding/modding education. Rabbit's WinForge X is "
                "not responsible for any bans, penalties, or device issues resulting from mod usage."
            )
            tk.Label(gbody, text=warn_text, font=FONTS["body"], fg=COLORS["text"], bg="#1C1014", anchor="w", justify="left", wraplength=860).pack(fill="x", pady=(0, 14))

            ack_var = tk.BooleanVar(value=False)
            tk.Checkbutton(
                gbody,
                text="I understand that mods can cause account/device bans or punishment, and I will use them solely for personal enjoyment and learning at my own risk.",
                variable=ack_var,
                bg="#1C1014",
                fg=COLORS["warn"],
                selectcolor=COLORS["input_bg"],
                activebackground="#1C1014",
                activeforeground=COLORS["text"],
                font=FONTS["body_b"],
                wraplength=830,
                justify="left",
                cursor="hand2",
            ).pack(anchor="w", pady=(0, 14))

            def _accept() -> None:
                if not ack_var.get():
                    self.ctx.warn("Confirmation Required", "Please check the box confirming you understand the account & device ban risks before continuing.")
                    return
                set_mod_disclaimer_accepted(True)
                self._mods_unlocked = True
                self._render_mods_body()

            ObsidianButton(gbody, "I Understand the Risks — Enter Mod Hub", _accept, self.ctx.images, variant="primary", size="lg").pack(anchor="w")
            return

        # Persistent Compact Risk Banner (Always visible even after accepting!)
        banner = tk.Frame(inner, bg="#1C1014", highlightbackground=COLORS["crimson"], highlightthickness=1)
        banner.pack(fill="x", padx=16, pady=(0, 10))
        tk.Label(
            banner,
            text="RISK NOTICE: Mods are for personal offline enjoyment & coding knowledge only. Online/multiplayer or connected console use can result in permanent account or device BANS. You assume all risk.",
            font=FONTS["small_b"],
            fg="#FCA5A5",
            bg="#1C1014",
            anchor="w",
            wraplength=880,
            justify="left",
            padx=12,
            pady=7,
        ).pack(fill="x")

        # STEP 1: PICK GAMING SYSTEM
        c_sys = make_card(inner, "Step 1 — Pick Your Gaming System", "Choose PC Games, Steam & Launchers, Xbox, PlayStation, Nintendo Switch, or Retro & Handhelds.")
        sys_row = tk.Frame(c_sys, bg=COLORS["card"])
        sys_row.pack(fill="x", pady=(0, 6))
        systems = self._mods_catalog.get("systems", [])
        for idx, sys_obj in enumerate(systems):
            sid = str(sys_obj["id"])
            is_sel = sid == self._selected_system
            variant = "primary" if is_sel else "steel"
            btn = ObsidianButton(sys_row, str(sys_obj.get("short", sys_obj["name"])), lambda s=sid: self._select_system(s), self.ctx.images, variant=variant, size="sm")
            btn.grid(row=idx // 3, column=idx % 3, padx=5, pady=4, sticky="ew")
            sys_row.columnconfigure(idx % 3, weight=1)

        active_sys = next((s for s in systems if s["id"] == self._selected_system), None)
        if active_sys:
            tk.Label(c_sys, text=f"{active_sys['name']}: {active_sys['tagline']}", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card"], anchor="w").pack(fill="x", pady=(4, 2))
            tk.Label(c_sys, text="System Warning: " + str(active_sys.get("default_warning", "")), font=FONTS["small"], fg=COLORS["warn"], bg=COLORS["card"], anchor="w", wraplength=860, justify="left").pack(fill="x")

        # STEP 2: PICK GAME / CATEGORY + INSTANT SEARCH + FOLDER TOOLS
        c_game = make_card(inner, "Step 2 — Pick Game / Category (Or Search Any Mod)", "Filter by game or search across all systems in 1 click.")
        sys_mods = [m for m in self._mods_catalog.get("mods", []) if m.get("system") == self._selected_system]
        games = ["All Games"] + sorted({str(m.get("game", "General")) for m in sys_mods})
        if self._selected_game not in games:
            self._selected_game = "All Games"

        g_wrap = tk.Frame(c_game, bg=COLORS["card"])
        g_wrap.pack(fill="x", pady=(0, 8))
        for idx, gname in enumerate(games):
            is_sel = gname == self._selected_game
            btn = ObsidianButton(g_wrap, gname[:28], lambda g=gname: self._select_game(g), self.ctx.images, variant="cyan" if is_sel else "steel", size="md")
            btn.grid(row=idx // 3, column=idx % 3, padx=4, pady=4, sticky="ew")
            g_wrap.columnconfigure(idx % 3, weight=1)

        sbar = tk.Frame(c_game, bg=COLORS["card"])
        sbar.pack(fill="x", pady=(4, 0))
        tk.Label(sbar, text="Search All Mods:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, 6))
        ent = tk.Entry(sbar, textvariable=self._mod_search, bg=COLORS["input_bg"], fg=COLORS["text"], insertbackground=COLORS["cyan"], font=FONTS["body"], width=28, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        ent.pack(side="left", ipady=5, padx=(0, 10))
        ent.bind("<KeyRelease>", lambda _e: self._render_mod_cards())

        ObsidianButton(sbar, "Open Mods Folder", open_mods_folder, self.ctx.images, variant="steel", size="sm").pack(side="right", padx=(6, 0))
        ObsidianButton(sbar, "Edit Catalog JSON", self._edit_mods_catalog, self.ctx.images, variant="steel", size="sm").pack(side="right", padx=(6, 0))
        ObsidianButton(sbar, "Reload", self._reload_mods_catalog, self.ctx.images, variant="steel", size="sm").pack(side="right")

        # STEP 3: POPULAR MODS LIST WITH 1-CLICK AUTOMATED DOWNLOAD / PC INSTALL
        c_list = make_card(inner, "Step 3 — Select & Download / Install Mod", "Files save cleanly into Downloads\\RabbitsWinForgeX\\Mods\\<System>\\<Game>\\ (never Temp). PC mods can install directly to Windows or straight into your game folder!")
        self.mod_count_lbl = tk.Label(c_list, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.mod_count_lbl.pack(fill="x", pady=(0, 6))
        self.mod_cards_host = tk.Frame(c_list, bg=COLORS["card"])
        self.mod_cards_host.pack(fill="x")
        self._render_mod_cards()

    def _select_system(self, sid: str) -> None:
        self._selected_system = sid
        self._selected_game = "All Games"
        self._mod_search.set("")
        self._render_mods_body()

    def _select_game(self, gname: str) -> None:
        self._selected_game = gname
        self._render_mods_body()

    def _reload_mods_catalog(self) -> None:
        self._mods_catalog, self._mods_source = load_mods_catalog()
        self._render_mods_body()

    def _edit_mods_catalog(self) -> None:
        p = open_mods_catalog_in_editor()
        self.ctx.info("Gaming Mods Catalog", f"Opened:\n{p}\n\nSave your edits and click 'Reload' to see your new mods!")

    def _risk_pill(self, risk: str) -> tuple[str, str, str]:
        r = risk.upper()
        if r == "HIGH":
            return "HIGH RISK — OFFLINE ONLY", COLORS["crimson"], COLORS["text"]
        if r == "MEDIUM":
            return "MEDIUM RISK — SINGLE-PLAYER", COLORS["warn"], COLORS["bg"]
        return "LOW RISK — LOCAL/OFFLINE", COLORS["ok"], "#06120B"

    def _render_mod_cards(self) -> None:
        if not hasattr(self, "mod_cards_host"):
            return
        for w in self.mod_cards_host.winfo_children():
            w.destroy()

        all_mods = self._mods_catalog.get("mods", [])
        q = self._mod_search.get().strip().lower()
        if q:
            filtered = [
                m for m in all_mods
                if q in f"{m.get('name','')} {m.get('game','')} {m.get('system','')} {m.get('plain','')} {m.get('notes','')}".lower()
            ]
            self.mod_count_lbl.configure(text=f"Search across ALL systems: {len(filtered)} matching mod(s) | Source: {self._mods_source}")
        else:
            filtered = [
                m for m in all_mods
                if m.get("system") == self._selected_system
                and (self._selected_game == "All Games" or m.get("game") == self._selected_game)
            ]
            self.mod_count_lbl.configure(text=f"Showing {len(filtered)} popular mod(s) for {self._selected_game} | Source: {self._mods_source}")

        show_tech = self.ctx.pro_mode.get()
        for mod in filtered:
            card = tk.Frame(self.mod_cards_host, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.pack(fill="x", pady=5)

            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=12, pady=10)

            top = tk.Frame(left, bg=COLORS["card_alt"])
            top.pack(fill="x")
            tk.Label(top, text=str(mod.get("badge", "MOD")).upper(), font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["cyan"], padx=6, pady=1).pack(side="left", padx=(0, 6))
            r_txt, r_bg, r_fg = self._risk_pill(str(mod.get("risk", "MEDIUM")))
            tk.Label(top, text=r_txt, font=FONTS["small_b"], fg=r_fg, bg=r_bg, padx=6, pady=1).pack(side="left", padx=(0, 8))
            tk.Label(top, text=f"[{mod.get('game', '')}]", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(side="left")

            tk.Label(left, text=str(mod.get("name", "Mod")), font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x", pady=(4, 2))
            tk.Label(left, text=str(mod.get("plain", "")), font=FONTS["small"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x")
            if mod.get("notes"):
                tk.Label(left, text="Note: " + str(mod["notes"]), font=FONTS["small"], fg=COLORS["warn"] if str(mod.get("risk", "")).upper() == "HIGH" else COLORS["muted"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x", pady=(2, 0))
            if show_tech:
                src_info = mod.get("winget_id") or mod.get("github_repo") or mod.get("fallback_url", "")
                tk.Label(left, text=f"Tech ({mod.get('mode')}): {src_info}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], anchor="w").pack(fill="x", pady=(3, 0))

            right = tk.Frame(card, bg=COLORS["card_alt"])
            right.pack(side="right", padx=12, pady=10)
            mode = str(mod.get("mode", "guide_url")).lower()
            if mode == "guide_url":
                btn_lbl = "Open Official Page"
            elif bool(mod.get("pc_installable", False)):
                btn_lbl = "Install to PC"
            else:
                btn_lbl = "Download Latest"

            ObsidianButton(right, btn_lbl, lambda m=mod: self._run_mod_download(m, False), self.ctx.images, variant="primary" if mode != "guide_url" else "cyan", size="sm").pack(pady=(0, 5))

            if bool(mod.get("game_folder_drop", False)):
                ObsidianButton(right, "Install to Game", lambda m=mod: self._run_mod_download(m, True), self.ctx.images, variant="cyan", size="sm").pack(pady=(0, 5))

            fb = str(mod.get("fallback_url") or "").strip()
            if fb and mode != "guide_url":
                ObsidianButton(right, "Official Page", lambda u=fb: webbrowser.open(u), self.ctx.images, variant="steel", size="sm").pack()

    def _run_mod_download(self, mod: dict[str, Any], pick_game_folder: bool) -> None:
        name = str(mod.get("name", "Mod"))
        risk = str(mod.get("risk", "MEDIUM")).upper()
        if risk == "HIGH":
            if not self.ctx.confirm(
                "High Ban / Device Risk Reminder",
                f"You selected '{name}' (HIGH RISK).\n\n"
                "Never use this online, in multiplayer, or connected to official console networks (PSN, Xbox Live, Nintendo Online).\n\n"
                "Continue downloading for personal offline enjoyment / coding knowledge?",
            ):
                return

        game_dir: Path | None = None
        if pick_game_folder:
            detected = detect_pc_game_folder(mod.get("game_hints"))
            initial = str(detected) if detected else ""
            chosen = filedialog.askdirectory(title=f"Select Your {mod.get('game', 'PC Game')} Install Folder", initialdir=initial or None)
            if not chosen:
                return
            game_dir = Path(chosen)
            if not self.ctx.confirm(
                "Install Mod Into Game Folder",
                f"Download and extract '{name}' directly into:\n{game_dir}\n\nAny overwritten original files will be backed up automatically first.",
            ):
                return

        self.mod_pbar["value"] = 0
        self.mod_status.configure(text=f"Starting {name}...")

        def _task():
            return download_or_install_mod(
                mod,
                install_to_game_dir=game_dir,
                on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.mod_pbar.configure(value=pv), self.mod_status.configure(text=mv))),
            )

        def _done(res: tuple[bool, str]) -> None:
            ok, msg = res
            self.mod_status.configure(text=msg.splitlines()[0][:100])
            if ok:
                self.ctx.info("Gaming Mod Hub", msg)
            else:
                self.ctx.warn("Gaming Mod Hub Notice", msg)

        self.ctx.run_bg(f"Mod Hub: {name}", _task, on_done=_done)

    # ------------------------------------------------------------------
    # SHARED HELPERS FOR FPS TAB
    # ------------------------------------------------------------------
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
        if self._mods_unlocked:
            self._render_mod_cards()

"""Section 5: Gaming Command Center — Instant Lazy Sub-Views, Chunked Cards & Zero-Lag Gaming Mod Hub."""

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
from src.ui.theme import (
    AppContext,
    AutoWrapLabel,
    COLORS,
    FONTS,
    FlowRow,
    ObsidianButton,
    ScrollableFrame,
    TweakRow,
    make_card,
    make_section_banner,
    px,
)


class GamingTab(tk.Frame):
    """Section 5 with lazy-built sub-views, chunked card rendering, and debounced search."""

    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._rows: dict[str, TweakRow] = {}
        self._submode = "fps"
        self._mods_built = False
        self._mods_unlocked = is_mod_disclaimer_accepted()
        self._mods_catalog: dict[str, Any] = {"systems": [], "mods": []}
        self._mods_source: Path | None = None
        self._selected_system = "pc_games"
        self._selected_game = "All Games"
        self._mod_search = tk.StringVar(value="")
        self._search_job: str | None = None
        self._mod_render_token = 0
        self._build()
        bus.subscribe("state_changed", lambda t: self.refresh_states() if t == "gaming" else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro(), owner=self)
        self.refresh_states()

    def _build(self) -> None:
        sub_bar = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        sub_bar.pack(fill="x", side="top")
        s_flow = FlowRow(sub_bar, bg=COLORS["sidebar"])
        s_flow.pack(fill="x", padx=px(12), pady=px(6))
        s_flow.add(ObsidianButton(s_flow, "FPS & Launchers", lambda: self._switch_sub("fps"), self.ctx.images, variant="cyan", size="md"))
        s_flow.add(ObsidianButton(s_flow, "Gaming Mod Hub", lambda: self._switch_sub("mods"), self.ctx.images, variant="primary", size="md"))

        self.view_host = tk.Frame(self, bg=COLORS["bg"])
        self.view_host.pack(fill="both", expand=True)

        self.fps_view = ScrollableFrame(self.view_host)
        self._build_fps_view(self.fps_view.inner)
        self.mods_view: tk.Frame | None = None

        self._switch_sub("fps")

    def _switch_sub(self, mode: str) -> None:
        self._submode = mode
        if mode == "fps":
            if self.mods_view is not None:
                self.mods_view.pack_forget()
            self.fps_view.pack(fill="both", expand=True)
            self.ctx.set_status("Viewing: Gaming Command — FPS & Launchers")
        else:
            self.fps_view.pack_forget()
            if not self._mods_built:
                self._mods_catalog, self._mods_source = load_mods_catalog()
                self.mods_view = tk.Frame(self.view_host, bg=COLORS["bg"])
                self._build_mods_view(self.mods_view)
                self._mods_built = True
            assert self.mods_view is not None
            self.mods_view.pack(fill="both", expand=True)
            self.ctx.set_status("Viewing: Gaming Mod Hub (PC, Steam, Xbox, PS5/PS4, Switch & Retro)")

    # ------------------------------------------------------------------
    # SUB-MENU A: FPS, STUTTER FIXES & ALL LAUNCHERS
    # ------------------------------------------------------------------
    def _build_fps_view(self, parent: tk.Frame) -> None:
        make_section_banner(
            parent, self.ctx, "gaming",
            "Section 5 — Gaming Command Center (FPS, Stutter Fixes & Launchers)",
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
        q_flow = FlowRow(c2)
        q_flow.pack(fill="x", pady=(0, px(6)))
        q_flow.add(ObsidianButton(q_flow, "Clean Shader Cache", lambda: self._run("Clean Shader Caches", clean_shader_caches), self.ctx.images, variant="primary", size="md"))
        q_flow.add(ObsidianButton(q_flow, "DirectStorage & ReBAR", self._check_ds_rebar, self.ctx.images, variant="cyan", size="md"))
        q_flow.add(ObsidianButton(q_flow, "Controller Setup", lambda: self.ctx.set_status(open_controller_panel()), self.ctx.images, variant="steel", size="md"))
        q_flow.add(ObsidianButton(q_flow, "Repair Xbox Services", lambda: self._run("Repair Xbox Services", repair_xbox_and_gaming_services), self.ctx.images, variant="cyan", size="md"))
        q_flow.add(ObsidianButton(q_flow, "Clear Steam Cache", lambda: self._run("Clear Steam Cache", clear_steam_cache), self.ctx.images, variant="steel", size="md"))
        q_flow.add(ObsidianButton(q_flow, "Clear Epic Cache", lambda: self._run("Clear Epic Cache", clear_epic_webcache), self.ctx.images, variant="steel", size="md"))

        self.hw_info = AutoWrapLabel(c2, text="", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card"])
        self.hw_info.pack(fill="x", pady=(px(4), 0))

        c3 = make_card(parent, "All Major Game Launchers, Runtimes & Pro Tools Hub", "Installs cleanly via WinGet (with automatic direct download fallback).")
        self.dl_pbar = ttk.Progressbar(c3, style="Cyan.Horizontal.TProgressbar", maximum=100)
        self.dl_pbar.pack(fill="x", pady=(0, px(4)))
        self.dl_status = AutoWrapLabel(c3, text="Select any launcher, runtime, or gaming tool below to install.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.dl_status.pack(fill="x", pady=(0, px(8)))

        gaming_apps = [a for a in load_apps_catalog() if a.get("category") in ("Gaming Launchers", "Gaming Runtimes", "Gaming Tools")]
        grid = tk.Frame(c3, bg=COLORS["card"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="gapp")
        grid.columnconfigure(1, weight=1, uniform="gapp")
        self._render_launcher_chunk(grid, gaming_apps, 0)

    def _render_launcher_chunk(self, grid: tk.Frame, apps: list[dict[str, Any]], start: int) -> None:
        if not grid.winfo_exists():
            return
        end = min(start + 8, len(apps))
        for idx in range(start, end):
            app = apps[idx]
            card = tk.Frame(grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            ObsidianButton(card, "Install", lambda a=app: self._install_tool(a), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=px(6), pady=px(6))
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=(px(8), px(4)), pady=px(6))
            AutoWrapLabel(left, text=app["name"], font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(left, text=app["plain"], font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")
        if end < len(apps):
            self.after(8, lambda: self._render_launcher_chunk(grid, apps, end))

    # ------------------------------------------------------------------
    # SUB-MENU B: GAMING MOD HUB (LAZY BUILT + ZERO-REBUILD FILTERING!)
    # ------------------------------------------------------------------
    def _build_mods_view(self, parent: tk.Frame) -> None:
        dock = tk.Frame(parent, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        dock.pack(fill="x", side="bottom")
        dock.columnconfigure(0, weight=1)
        self.mod_status = tk.Label(dock, text="Gaming Mod Hub Ready — Pick a System -> Game -> Mod.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.mod_status.grid(row=0, column=0, sticky="ew", padx=px(12), pady=px(7))
        self.mod_pbar = ttk.Progressbar(dock, style="Obsidian.Horizontal.TProgressbar", maximum=100, length=px(240))
        self.mod_pbar.grid(row=0, column=1, sticky="e", padx=px(12), pady=px(7))

        self.mods_scroller = ScrollableFrame(parent)
        self.mods_scroller.pack(fill="both", expand=True)
        self._render_mods_shell()

    def _render_mods_shell(self) -> None:
        inner = self.mods_scroller.inner
        for w in inner.winfo_children():
            w.destroy()

        make_section_banner(
            inner, self.ctx, "gaming",
            "Gaming Mod Hub — PC, Steam, Xbox, PS5 / PS4, Switch & Retro",
            "Simple 3-Step Browser: 1. Pick System -> 2. Pick Game -> 3. Click Download or Install to PC",
        )

        if not self._mods_unlocked:
            gate = tk.Frame(inner, bg="#1C1014", highlightbackground=COLORS["crimson"], highlightthickness=2)
            gate.pack(fill="x", padx=px(14), pady=(px(4), px(14)))
            gbody = tk.Frame(gate, bg="#1C1014")
            gbody.pack(fill="x", padx=px(18), pady=px(16))

            AutoWrapLabel(gbody, text="STRICT WARNING — READ BEFORE ACCESSING GAME MODS", font=FONTS["h1"], fg=COLORS["crimson"], bg="#1C1014").pack(fill="x", pady=(0, px(8)))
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
            AutoWrapLabel(gbody, text=warn_text, font=FONTS["body"], fg=COLORS["text"], bg="#1C1014").pack(fill="x", pady=(0, px(12)))

            ack_var = tk.BooleanVar(value=False)
            ack_row = tk.Frame(gbody, bg="#1C1014")
            ack_row.pack(fill="x", pady=(0, px(12)))
            tk.Checkbutton(ack_row, variable=ack_var, bg="#1C1014", fg=COLORS["warn"], selectcolor=COLORS["input_bg"], activebackground="#1C1014", cursor="hand2").pack(side="left", anchor="n")
            ack_lbl = AutoWrapLabel(
                ack_row,
                text="I understand that mods can cause account/device bans or punishment, and I will use them solely for personal enjoyment and learning at my own risk.",
                font=FONTS["body_b"], fg=COLORS["warn"], bg="#1C1014", cursor="hand2",
            )
            ack_lbl.pack(side="left", fill="x", expand=True, padx=(px(4), 0))
            ack_lbl.bind("<Button-1>", lambda _e: ack_var.set(not ack_var.get()))

            def _accept() -> None:
                if not ack_var.get():
                    self.ctx.warn("Confirmation Required", "Please check the box confirming you understand the account & device ban risks before continuing.")
                    return
                set_mod_disclaimer_accepted(True)
                self._mods_unlocked = True
                self._render_mods_shell()

            ObsidianButton(gbody, "I Understand — Enter Mod Hub", _accept, self.ctx.images, variant="primary", size="lg").pack(anchor="w")
            return

        banner = tk.Frame(inner, bg="#1C1014", highlightbackground=COLORS["crimson"], highlightthickness=1)
        banner.pack(fill="x", padx=px(14), pady=(0, px(10)))
        AutoWrapLabel(
            banner,
            text="RISK NOTICE: Mods are for personal offline enjoyment & coding knowledge only. Online/multiplayer or connected console use can result in permanent account or device BANS. You assume all risk.",
            font=FONTS["small_b"], fg="#FCA5A5", bg="#1C1014", padx=px(12), pady=px(7),
        ).pack(fill="x")

        # STEP 1 (Persistent shell — only buttons update, never destroys the page!)
        c_sys = make_card(inner, "Step 1 — Pick Your Gaming System", "Choose PC Games, Steam & Launchers, Xbox, PlayStation, Nintendo Switch, or Retro & Handhelds.")
        self.sys_flow = FlowRow(c_sys)
        self.sys_flow.pack(fill="x", pady=(0, px(6)))
        self.sys_tagline_lbl = AutoWrapLabel(c_sys, text="", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card"])
        self.sys_tagline_lbl.pack(fill="x", pady=(px(4), 2))
        self.sys_warn_lbl = AutoWrapLabel(c_sys, text="", font=FONTS["small"], fg=COLORS["warn"], bg=COLORS["card"])
        self.sys_warn_lbl.pack(fill="x")

        # STEP 2 (Persistent search entry — typing NEVER loses focus!)
        c_game = make_card(inner, "Step 2 — Pick Game / Category (Or Search Any Mod)", "Filter by game or search across all systems in 1 click.")
        self.g_flow = FlowRow(c_game)
        self.g_flow.pack(fill="x", pady=(0, px(8)))

        sbar = tk.Frame(c_game, bg=COLORS["card"])
        sbar.pack(fill="x", pady=(px(4), px(6)))
        tk.Label(sbar, text="Search All Mods:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, px(6)))
        ent = tk.Entry(sbar, textvariable=self._mod_search, bg=COLORS["input_bg"], fg=COLORS["text"], insertbackground=COLORS["cyan"], font=FONTS["body"], width=28, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        ent.pack(side="left", ipady=px(5))
        ent.bind("<KeyRelease>", self._on_mod_search_key)

        mtools = FlowRow(c_game)
        mtools.pack(fill="x")
        mtools.add(ObsidianButton(mtools, "Open Mods Folder", lambda: self.ctx.set_status(f"Opened {open_mods_folder()}"), self.ctx.images, variant="steel", size="sm"))
        mtools.add(ObsidianButton(mtools, "Edit Catalog JSON", self._edit_mods_catalog, self.ctx.images, variant="steel", size="sm"))
        mtools.add(ObsidianButton(mtools, "Reload", self._reload_mods_catalog, self.ctx.images, variant="steel", size="sm"))

        # STEP 3
        c_list = make_card(inner, "Step 3 — Select & Download / Install Mod", "Files save cleanly into Downloads\\RabbitsWinForgeX\\Mods\\<System>\\<Game>\\ (never Temp). PC mods can install directly to Windows or straight into your game folder!")
        self.mod_count_lbl = AutoWrapLabel(c_list, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.mod_count_lbl.pack(fill="x", pady=(0, px(6)))
        self.mod_cards_host = tk.Frame(c_list, bg=COLORS["card"])
        self.mod_cards_host.pack(fill="x")

        self._refresh_mod_filters()
        self._render_mod_cards()

    def _on_mod_search_key(self, _evt: Any = None) -> None:
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(150, self._render_mod_cards)

    def _refresh_mod_filters(self) -> None:
        self.sys_flow.clear()
        systems = self._mods_catalog.get("systems", [])
        for sys_obj in systems:
            sid = str(sys_obj["id"])
            is_sel = sid == self._selected_system
            self.sys_flow.add(ObsidianButton(self.sys_flow, str(sys_obj.get("short", sys_obj["name"])), lambda s=sid: self._select_system(s), self.ctx.images, variant="primary" if is_sel else "steel", size="sm", min_width_px=130))

        active_sys = next((s for s in systems if s["id"] == self._selected_system), None)
        if active_sys:
            self.sys_tagline_lbl.configure(text=f"{active_sys['name']}: {active_sys['tagline']}")
            self.sys_warn_lbl.configure(text="System Warning: " + str(active_sys.get("default_warning", "")))

        self.g_flow.clear()
        sys_mods = [m for m in self._mods_catalog.get("mods", []) if m.get("system") == self._selected_system]
        games = ["All Games"] + sorted({str(m.get("game", "General")) for m in sys_mods})
        if self._selected_game not in games:
            self._selected_game = "All Games"
        for gname in games:
            is_sel = gname == self._selected_game
            short_g = gname if len(gname) <= 28 else gname[:26] + "…"
            self.g_flow.add(ObsidianButton(self.g_flow, short_g, lambda g=gname: self._select_game(g), self.ctx.images, variant="cyan" if is_sel else "steel", size="sm"))

    def _select_system(self, sid: str) -> None:
        self._selected_system = sid
        self._selected_game = "All Games"
        self._mod_search.set("")
        self._refresh_mod_filters()
        self._render_mod_cards()

    def _select_game(self, gname: str) -> None:
        self._selected_game = gname
        self._refresh_mod_filters()
        self._render_mod_cards()

    def _reload_mods_catalog(self) -> None:
        self._mods_catalog, self._mods_source = load_mods_catalog()
        self._refresh_mod_filters()
        self._render_mod_cards()
        self.ctx.set_status("Reloaded Gaming Mods catalog.")

    def _edit_mods_catalog(self) -> None:
        p = open_mods_catalog_in_editor()
        self.ctx.info("Gaming Mods Catalog", f"Opened in Notepad:\n{p}\n\nSave your edits and click 'Reload' to see your new mods!")

    def _risk_pill(self, risk: str) -> tuple[str, str, str]:
        r = risk.upper()
        if r == "HIGH":
            return "HIGH RISK — OFFLINE ONLY", COLORS["crimson"], COLORS["text"]
        if r == "MEDIUM":
            return "MEDIUM RISK — SINGLE-PLAYER", COLORS["warn"], COLORS["bg"]
        return "LOW RISK — LOCAL/OFFLINE", COLORS["ok"], "#06120B"

    def _render_mod_cards(self) -> None:
        self._search_job = None
        if not hasattr(self, "mod_cards_host") or not self.mod_cards_host.winfo_exists():
            return
        self._mod_render_token += 1
        token = self._mod_render_token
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

        self._render_mod_chunk(filtered, 0, token, self.ctx.pro_mode.get())

    def _render_mod_chunk(self, mods: list[dict[str, Any]], start: int, token: int, show_tech: bool) -> None:
        if token != self._mod_render_token or not self.mod_cards_host.winfo_exists():
            return
        end = min(start + 8, len(mods))
        for idx in range(start, end):
            mod = mods[idx]
            card = tk.Frame(self.mod_cards_host, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.pack(fill="x", pady=5)

            right = tk.Frame(card, bg=COLORS["card_alt"])
            right.pack(side="right", padx=px(12), pady=px(10))
            mode = str(mod.get("mode", "guide_url")).lower()
            if mode == "guide_url":
                btn_lbl = "Open Page"
            elif bool(mod.get("pc_installable", False)):
                btn_lbl = "Install to PC"
            else:
                btn_lbl = "Download"

            ObsidianButton(right, btn_lbl, lambda m=mod: self._run_mod_download(m, False), self.ctx.images, variant="primary" if mode != "guide_url" else "cyan", size="sm", min_width_px=126).pack(pady=(0, 5))
            if bool(mod.get("game_folder_drop", False)):
                ObsidianButton(right, "Install to Game", lambda m=mod: self._run_mod_download(m, True), self.ctx.images, variant="cyan", size="sm", min_width_px=126).pack(pady=(0, 5))
            fb = str(mod.get("fallback_url") or "").strip()
            if fb and mode != "guide_url":
                ObsidianButton(right, "Official Site", lambda u=fb: (webbrowser.open(u), self.ctx.set_status(f"Opened {u}")), self.ctx.images, variant="steel", size="sm", min_width_px=126).pack()

            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=(px(12), px(6)), pady=px(10))

            top = tk.Frame(left, bg=COLORS["card_alt"])
            top.pack(fill="x")
            tk.Label(top, text=str(mod.get("badge", "MOD")).upper(), font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["cyan"], padx=6, pady=1).pack(side="left", padx=(0, 6))
            r_txt, r_bg, r_fg = self._risk_pill(str(mod.get("risk", "MEDIUM")))
            tk.Label(top, text=r_txt, font=FONTS["small_b"], fg=r_fg, bg=r_bg, padx=6, pady=1).pack(side="left", padx=(0, 8))
            AutoWrapLabel(top, text=f"[{mod.get('game', '')}]", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(side="left", fill="x", expand=True)

            AutoWrapLabel(left, text=str(mod.get("name", "Mod")), font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x", pady=(4, 2))
            AutoWrapLabel(left, text=str(mod.get("plain", "")), font=FONTS["small"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            if mod.get("notes"):
                AutoWrapLabel(left, text="Note: " + str(mod["notes"]), font=FONTS["small"], fg=COLORS["warn"] if str(mod.get("risk", "")).upper() == "HIGH" else COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x", pady=(2, 0))
            if show_tech:
                src_info = mod.get("winget_id") or mod.get("github_repo") or mod.get("fallback_url", "")
                AutoWrapLabel(left, text=f"Tech ({mod.get('mode')}): {src_info}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(fill="x", pady=(3, 0))

        if end < len(mods):
            self.after(8, lambda: self._render_mod_chunk(mods, end, token, show_tech))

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
        if self._mods_built and self._mods_unlocked:
            self._render_mod_cards()

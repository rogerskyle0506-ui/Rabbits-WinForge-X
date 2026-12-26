"""Section 7: Modern Power Mods — Instant Chunked 60+ Store & Lazy Windows 7 Mode."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.rescue_engine import get_rescue_readiness
from src.engines.tweaks_engine import TWEAKS, get_tweak_state, set_tweak
from src.engines.win7_mode_engine import (
    CLASSIC_CONTROL_PANELS,
    WINDHAWK_WIN7_MODS,
    apply_tier1_win7_feel,
    apply_tier2_full_win7,
    get_win7_mode_state,
    launch_classic_panel,
    open_aero_glass_page,
    return_to_stock_windows,
)
from src.engines.winget_engine import install_app, load_apps_catalog
from src.ui.gadgets import AnalogClockGadget, CpuSpeedometerGadget, StickyNoteGadget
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


class ModsTab(tk.Frame):
    """Section 7 with chunked 67-app rendering, 150ms debounced search, and lazy Windows 7 Mode sub-view."""

    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._tweak_rows: dict[str, TweakRow] = {}
        self._apps = load_apps_catalog()
        self._search_var = tk.StringVar(value="")
        self._cat_var = tk.StringVar(value="All Categories")
        self._search_job: str | None = None
        self._store_token = 0
        self._win7_built = False
        self.win7_scroller: ScrollableFrame | None = None
        self._build()
        bus.subscribe("state_changed", lambda t: self.refresh_states() if t in ("tweaks", "win7", "rescue") else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro(), owner=self)
        self.refresh_states()

    def _build(self) -> None:
        sub_bar = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        sub_bar.pack(fill="x", side="top")
        s_flow = FlowRow(sub_bar, bg=COLORS["sidebar"])
        s_flow.pack(fill="x", padx=px(12), pady=px(6))
        s_flow.add(ObsidianButton(s_flow, "Tweaks & App Store", lambda: self._switch("store"), self.ctx.images, variant="cyan", size="md"))
        s_flow.add(ObsidianButton(s_flow, "Windows 7 Mode & Gadgets", lambda: self._switch("win7"), self.ctx.images, variant="primary", size="md"))

        dock = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        dock.pack(fill="x", side="bottom")
        dock.columnconfigure(0, weight=1)
        self.store_status = tk.Label(dock, text="WinGet App Store & Windows 7 Mode Ready.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.store_status.grid(row=0, column=0, sticky="ew", padx=px(12), pady=px(7))
        self.store_pbar = ttk.Progressbar(dock, style="Obsidian.Horizontal.TProgressbar", maximum=100, length=px(240))
        self.store_pbar.grid(row=0, column=1, sticky="e", padx=px(12), pady=px(7))

        self.host = tk.Frame(self, bg=COLORS["bg"])
        self.host.pack(fill="both", expand=True)

        self.store_scroller = ScrollableFrame(self.host)
        self._build_store_view(self.store_scroller.inner)

        self._switch("store")

    def _switch(self, view: str) -> None:
        if view == "store":
            if self.win7_scroller is not None:
                self.win7_scroller.pack_forget()
            self.store_scroller.pack(fill="both", expand=True)
            self.ctx.set_status("Viewing: 16 Offline Tweaks & 60+ App Store")
        else:
            self.store_scroller.pack_forget()
            if not self._win7_built:
                self.win7_scroller = ScrollableFrame(self.host)
                self._build_win7_view(self.win7_scroller.inner)
                self._win7_built = True
            assert self.win7_scroller is not None
            self.win7_scroller.pack(fill="both", expand=True)
            self._refresh_win7_cards()
            self.ctx.set_status("Viewing: Windows 7 Mode, Classic Control Panel & Safe Gadgets")

    def _build_store_view(self, inner: tk.Frame) -> None:
        make_section_banner(
            inner, self.ctx, "mods",
            "Section 7 — Modern Power Mods, Built-In Tweaks & WinGet App Store",
            "16 Instant 1-Click Offline Windows Tweaks + Searchable 60+ Power Mods & Utilities Store",
        )

        c1 = make_card(inner, "16 Built-In 1-Click Reversible Offline Tweaks", "No internet required — every tweak shows live status and restores to default in 1 click.")
        for tw in TWEAKS:
            self._tweak_rows[tw.id] = TweakRow(
                c1, self.ctx, tw.title, tw.plain_desc, tw.tech_desc,
                lambda tid=tw.id, tname=tw.title: self._apply_tweak(tid, tname, True),
                lambda tid=tw.id, tname=tw.title: self._apply_tweak(tid, tname, False),
            )

        c2 = make_card(inner, "Curated Power Mods & WinGet App Store (60+ Tools)", "Uses official WinGet silent installs with automatic direct download fallback into Downloads\\RabbitsWinForgeX\\Installers.")
        fbar = tk.Frame(c2, bg=COLORS["card"])
        fbar.pack(fill="x", pady=(0, px(8)))
        tk.Label(fbar, text="Search:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, px(6)))
        search_entry = tk.Entry(fbar, textvariable=self._search_var, bg=COLORS["input_bg"], fg=COLORS["text"], insertbackground=COLORS["cyan"], font=FONTS["body"], width=24, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        search_entry.pack(side="left", ipady=px(5), padx=(0, px(10)))
        self._search_var.trace_add("write", self._on_search_change)

        cats = ["All Categories"] + sorted({str(a["category"]) for a in self._apps})
        cat_menu = ttk.Combobox(fbar, textvariable=self._cat_var, values=cats, state="readonly", width=22)
        cat_menu.pack(side="left", padx=(0, px(10)))
        cat_menu.bind("<<ComboboxSelected>>", lambda *_: self._render_store())

        self.store_count_lbl = tk.Label(fbar, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.store_count_lbl.pack(side="right")

        self.store_grid = tk.Frame(c2, bg=COLORS["card"])
        self.store_grid.pack(fill="x")
        self.store_grid.columnconfigure(0, weight=1, uniform="store")
        self.store_grid.columnconfigure(1, weight=1, uniform="store")
        self._render_store()

    def _on_search_change(self, *_args: Any) -> None:
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(150, self._render_store)

    def _build_win7_view(self, inner: tk.Frame) -> None:
        make_section_banner(
            inner, self.ctx, "mods",
            "Windows 7 Mode — Classic Feel, Control Panel Hub & Safe Gadgets",
            "Zero Signed-DLL Patching! Protected by 4-Layer Crash Watchdog, Build-Fingerprint Shield & Offline Rescue Kit",
        )

        c_top = make_card(inner, "Windows 7 Mode Status & Instant Stock Reset", "Never patches signed Windows files on disk. Switch back to 100% stock Windows 10/11/12 anytime in 1 click.")
        srow = FlowRow(c_top)
        srow.pack(fill="x", pady=(0, px(8)))
        self.w7_t1_pill = tk.Label(srow, text="TIER 1 NATIVE: OFF", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["card_alt"], padx=px(10), pady=px(5))
        srow.add(self.w7_t1_pill)
        self.w7_t2_pill = tk.Label(srow, text="TIER 2 VISUAL: OFF", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["card_alt"], padx=px(10), pady=px(5))
        srow.add(self.w7_t2_pill)
        self.w7_guard_pill = tk.Label(srow, text="WATCHDOG: CHECKING", font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["cyan"], padx=px(10), pady=px(5))
        srow.add(self.w7_guard_pill)

        rst_flow = FlowRow(c_top)
        rst_flow.pack(fill="x")
        rst_flow.add(ObsidianButton(rst_flow, "Return to Stock Windows", self._return_stock, self.ctx.images, variant="steel", size="md"))

        c_t1 = make_card(inner, "Tier 1 — Zero-Risk Native Windows 7 Feel (0% Crash Risk)", "Uses 100% native Windows settings — survives every Patch Tuesday update cleanly without third-party hooks.")
        AutoWrapLabel(
            c_t1,
            text="Applies: Left-aligned Taskbar • Full Classic Right-Click Menu • Classic Alt+Tab • Classic Photo Viewer • Desktop Computer/Control Panel/Network Icons • Show File Extensions • Widgets, Copilot & Bing Search OFF.",
            font=FONTS["small"], fg=COLORS["text"], bg=COLORS["card"],
        ).pack(fill="x", pady=(0, px(10)))
        t1_flow = FlowRow(c_t1)
        t1_flow.pack(fill="x")
        t1_flow.add(ObsidianButton(t1_flow, "Apply Tier 1 Win7 Feel", self._apply_t1, self.ctx.images, variant="cyan", size="lg"))

        c_t2 = make_card(inner, "Tier 2 — Full Windows 7 Visual Transformation (Protected by 4-Layer Safety Net)", "Automatically writes C:\\WinForgeX_Rescue.cmd, arms the Login Crash Watchdog & Patch-Tuesday Build Shield, creates a System Restore Point, and sets up Open-Shell + Windhawk in-memory Win7 hooks.")
        self.w7_conflict_lbl = AutoWrapLabel(c_t2, text="", font=FONTS["small_b"], fg=COLORS["ok"], bg=COLORS["card"])
        self.w7_conflict_lbl.pack(fill="x", pady=(0, px(8)))

        t2_btns = FlowRow(c_t2)
        t2_btns.pack(fill="x", pady=(0, px(10)))
        t2_btns.add(ObsidianButton(t2_btns, "Enable Tier 2 Win7 Mode", self._apply_t2, self.ctx.images, variant="primary", size="lg"))
        t2_btns.add(ObsidianButton(t2_btns, "Aero Glass Engine", self._open_aero, self.ctx.images, variant="steel", size="md"))

        AutoWrapLabel(c_t2, text="Curated Safe In-Memory Windhawk Windows 7 Mods (Zero Disk Patching):", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card"]).pack(fill="x", pady=(px(4), px(4)))
        for title, url, desc in WINDHAWK_WIN7_MODS:
            r = tk.Frame(c_t2, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            r.pack(fill="x", pady=3)
            ObsidianButton(r, "Open Mod", lambda u=url: (webbrowser.open(u), self.ctx.set_status(f"Opened {u}")), self.ctx.images, variant="steel", size="sm").pack(side="right", padx=px(8), pady=px(5))
            info = tk.Frame(r, bg=COLORS["card_alt"])
            info.pack(side="left", fill="both", expand=True, padx=(px(10), px(6)), pady=px(5))
            AutoWrapLabel(info, text=title, font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(info, text=desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")

        c_gad = make_card(inner, "Safe Modern Windows 7 Desktop Gadgets (Zero Legacy Security Holes)", "Draggable obsidian-glass desktop widgets built natively — no vulnerable 2009 sidebar.exe needed.")
        grow = FlowRow(c_gad)
        grow.pack(fill="x")
        grow.add(ObsidianButton(grow, "Win7 Analog Clock", lambda: (AnalogClockGadget(self.ctx.root), self.ctx.set_status("Launched Win7 Analog Clock gadget.")), self.ctx.images, variant="cyan", size="md"))
        grow.add(ObsidianButton(grow, "CPU & RAM Meter", lambda: (CpuSpeedometerGadget(self.ctx.root), self.ctx.set_status("Launched CPU & RAM Speedometer gadget.")), self.ctx.images, variant="primary", size="md"))
        grow.add(ObsidianButton(grow, "Classic Sticky Note", lambda: (StickyNoteGadget(self.ctx.root), self.ctx.set_status("Launched Classic Sticky Note gadget.")), self.ctx.images, variant="steel", size="md"))

        c_cpl = make_card(inner, "Classic Windows 7 Control Panel Quick-Launcher", "Jump straight into fast classic Windows Control Panel dialogs without digging through modern Settings menus.")
        grid = tk.Frame(c_cpl, bg=COLORS["card"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="cpl")
        grid.columnconfigure(1, weight=1, uniform="cpl")
        for idx, (label, exe, arg, desc) in enumerate(CLASSIC_CONTROL_PANELS):
            box = tk.Frame(grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            box.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            ObsidianButton(box, "Open", lambda e=exe, a=arg: self.ctx.set_status(launch_classic_panel(e, a)), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=px(6), pady=px(6))
            left = tk.Frame(box, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=(px(8), px(4)), pady=px(6))
            AutoWrapLabel(left, text=label, font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(left, text=desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")

    def _refresh_win7_cards(self) -> None:
        if not self._win7_built:
            return
        st = get_win7_mode_state()
        rd = get_rescue_readiness()
        self.w7_t1_pill.configure(
            text="TIER 1 NATIVE: ACTIVE" if st["tier1_active"] else "TIER 1 NATIVE: OFF",
            bg=COLORS["ok"] if st["tier1_active"] else COLORS["card_alt"],
            fg="#06120B" if st["tier1_active"] else COLORS["muted"],
        )
        self.w7_t2_pill.configure(
            text="TIER 2 VISUAL: ACTIVE" if st["tier2_active"] else "TIER 2 VISUAL: OFF",
            bg=COLORS["crimson"] if st["tier2_active"] else COLORS["card_alt"],
            fg=COLORS["text"] if st["tier2_active"] else COLORS["muted"],
        )
        self.w7_guard_pill.configure(
            text="WATCHDOG: ARMED" if rd["watchdog_armed"] else "WATCHDOG: STANDBY",
            bg=COLORS["ok"] if rd["watchdog_armed"] else COLORS["warn"],
            fg="#06120B",
        )
        self.w7_conflict_lbl.configure(
            text=rd["conflict_msg"],
            fg=COLORS["err"] if rd["has_conflict"] else COLORS["ok"],
        )

    def _apply_t1(self) -> None:
        if not self.ctx.confirm("Apply Tier 1 Native Windows 7 Feel", "Switch to the classic left taskbar, full right-click menu, classic Alt+Tab, classic desktop icons & clean taskbar now?\n\n0% crash risk — 1-click undo anytime."):
            return
        self.ctx.run_bg("Apply Tier 1 Win7 Feel", lambda: apply_tier1_win7_feel(on_status=lambda m: self.ctx.root.after(0, lambda t=m: self.store_status.configure(text=t))), on_done=lambda res: (self.refresh_states(), self.ctx.info("Windows 7 Mode (Tier 1)", res[1])))

    def _apply_t2(self) -> None:
        if not self.ctx.confirm("Enable Tier 2 Full Windows 7 Mode", "WinForge X will automatically:\n1. Write offline C:\\WinForgeX_Rescue.cmd\n2. Arm the Crash Watchdog & Build-Fingerprint Shield\n3. Create a System Restore Point & JSON backup\n4. Install Open-Shell + Windhawk (zero signed DLL patching)\n\nContinue?"):
            return
        self.store_pbar["value"] = 0

        def _task():
            return apply_tier2_full_win7(
                self.ctx.profile,
                on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.store_pbar.configure(value=pv), self.store_status.configure(text=mv))),
            )

        self.ctx.run_bg("Enable Tier 2 Full Win7 Mode", _task, on_done=lambda res: (self.refresh_states(), self.ctx.info("Windows 7 Mode (Tier 2)", res[1]) if res[0] else self.ctx.warn("Safety Block", res[1])))

    def _return_stock(self) -> None:
        if not self.ctx.confirm("Return to Stock Windows", "Pause third-party UI hooks and restore all stock Windows 10/11/12 taskbar, menu, and desktop defaults now?"):
            return
        self.ctx.run_bg("Return to Stock Windows", lambda: return_to_stock_windows(on_status=lambda m: self.ctx.root.after(0, lambda t=m: self.store_status.configure(text=t))), on_done=lambda res: (self.refresh_states(), self.ctx.info("Stock Windows Restored", res[1])))

    def _open_aero(self) -> None:
        msg = open_aero_glass_page(self.ctx.profile)
        self.store_status.configure(text=msg)
        self.ctx.set_status(msg)

    def _apply_tweak(self, tid: str, tname: str, enable: bool) -> None:
        verb = "Enable" if enable else "Restore Default for"
        if not self.ctx.confirm("Confirm Tweak", f"{verb} '{tname}'?"):
            return
        self.ctx.run_bg(f"{verb} {tname}", lambda: set_tweak(tid, enable), on_done=lambda res: (self.refresh_states(), self.ctx.info(tname, res[1])))

    def _render_store(self) -> None:
        self._search_job = None
        self._store_token += 1
        token = self._store_token
        for w in self.store_grid.winfo_children():
            w.destroy()
        q = self._search_var.get().strip().lower()
        cat = self._cat_var.get()
        filtered = [
            a for a in self._apps
            if (cat == "All Categories" or a.get("category") == cat)
            and (not q or q in f"{a.get('name','')} {a.get('plain','')} {a.get('category','')} {a.get('winget_id','')}".lower())
        ]
        self.store_count_lbl.configure(text=f"Showing {len(filtered)} of {len(self._apps)} tools")
        self._render_store_chunk(filtered, 0, token, self.ctx.pro_mode.get())

    def _render_store_chunk(self, apps: list[dict[str, Any]], start: int, token: int, show_tech: bool) -> None:
        if token != self._store_token or not self.store_grid.winfo_exists():
            return
        end = min(start + 12, len(apps))
        for idx in range(start, end):
            app = apps[idx]
            card = tk.Frame(self.store_grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            ObsidianButton(card, "Install", lambda a=app: self._install_store_app(a), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=px(6), pady=px(6))
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=(px(8), px(4)), pady=px(6))
            AutoWrapLabel(left, text=f"{app['name']}  [{app['category']}]", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(left, text=app["plain"], font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")
            if show_tech and app.get("winget_id"):
                AutoWrapLabel(left, text=f"WinGet ID: {app['winget_id']}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(fill="x")
        if end < len(apps):
            self.after(8, lambda: self._render_store_chunk(apps, end, token, show_tech))

    def _install_store_app(self, app: dict[str, Any]) -> None:
        self.store_pbar["value"] = 0
        self.store_status.configure(text=f"Installing {app['name']}...")

        def _task():
            return install_app(app, on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.store_pbar.configure(value=pv), self.store_status.configure(text=mv))))

        self.ctx.run_bg(f"Install {app['name']}", _task, on_done=lambda res: self.store_status.configure(text=res[1]))

    def refresh_states(self) -> None:
        for tw in TWEAKS:
            self._tweak_rows[tw.id].set_state(get_tweak_state(tw.id))
        self._refresh_win7_cards()

    def _on_pro(self) -> None:
        for r in self._tweak_rows.values():
            r.update_pro_visibility()
        self._render_store()

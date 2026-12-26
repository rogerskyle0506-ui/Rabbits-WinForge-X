"""Section 7: Modern Power Mods, 16 Built-In Tweaks & Searchable WinGet App Store."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.tweaks_engine import TWEAKS, get_tweak_state, set_tweak
from src.engines.winget_engine import install_app, load_apps_catalog
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, TweakRow, make_card, make_section_banner


class ModsTab(tk.Frame):
    """Includes a docked bottom progress bar so you always see WinGet download progress while browsing."""

    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._tweak_rows: dict[str, TweakRow] = {}
        self._apps = load_apps_catalog()
        self._search_var = tk.StringVar(value="")
        self._cat_var = tk.StringVar(value="All Categories")
        self._build()
        bus.subscribe("state_changed", lambda _: self.refresh_states())
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro())
        self.refresh_states()

    def _build(self) -> None:
        self.scroller = ScrollableFrame(self)
        self.scroller.pack(fill="both", expand=True)

        # Docked Bottom Store Progress Bar
        dock = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        dock.pack(fill="x", side="bottom")
        self.store_status = tk.Label(dock, text="WinGet App Store Ready — Search & install 60+ curated tools.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.store_status.pack(side="left", padx=12, pady=8)
        self.store_pbar = ttk.Progressbar(dock, style="Obsidian.Horizontal.TProgressbar", maximum=100, length=280)
        self.store_pbar.pack(side="right", padx=12, pady=8)

        make_section_banner(
            self.scroller.inner, self.ctx, "mods",
            "Section 7 — Modern Power Mods, Built-In Tweaks & WinGet App Store",
            "16 Instant 1-Click Offline Windows Tweaks + Searchable 60+ Power Mods & Utilities Store",
        )

        # Card 1: 16 Built-In Offline Tweaks
        c1 = make_card(self.scroller.inner, "16 Built-In 1-Click Reversible Offline Tweaks", "No internet required — every tweak shows live status and restores to default in 1 click.")
        for tw in TWEAKS:
            self._tweak_rows[tw.id] = TweakRow(
                c1, self.ctx, tw.title, tw.plain_desc, tw.tech_desc,
                lambda tid=tw.id, tname=tw.title: self._apply_tweak(tid, tname, True),
                lambda tid=tw.id, tname=tw.title: self._apply_tweak(tid, tname, False),
            )

        # Card 2: Searchable & Category-Filtered WinGet App Store
        c2 = make_card(self.scroller.inner, "Curated Power Mods & WinGet App Store (60+ Tools)", "Uses official WinGet silent installs with automatic direct download fallback into Downloads\\RabbitsWinForgeX\\Installers.")
        fbar = tk.Frame(c2, bg=COLORS["card"])
        fbar.pack(fill="x", pady=(0, 8))
        tk.Label(fbar, text="Search:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, 6))
        search_entry = tk.Entry(fbar, textvariable=self._search_var, bg=COLORS["input_bg"], fg=COLORS["text"], insertbackground=COLORS["cyan"], font=FONTS["body"], width=28, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        search_entry.pack(side="left", ipady=5, padx=(0, 12))
        self._search_var.trace_add("write", lambda *_: self._render_store())

        cats = ["All Categories"] + sorted({str(a["category"]) for a in self._apps})
        cat_menu = ttk.Combobox(fbar, textvariable=self._cat_var, values=cats, state="readonly", width=24)
        cat_menu.pack(side="left", padx=(0, 10))
        cat_menu.bind("<<ComboboxSelected>>", lambda *_: self._render_store())

        self.store_count_lbl = tk.Label(fbar, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.store_count_lbl.pack(side="right")

        self.store_grid = tk.Frame(c2, bg=COLORS["card"])
        self.store_grid.pack(fill="x")
        self._render_store()

    def _apply_tweak(self, tid: str, tname: str, enable: bool) -> None:
        verb = "Enable" if enable else "Restore Default for"
        if not self.ctx.confirm("Confirm Tweak", f"{verb} '{tname}'?"):
            return
        self.ctx.run_bg(f"{verb} {tname}", lambda: set_tweak(tid, enable), on_done=lambda res: (self.refresh_states(), self.ctx.info(tname, res[1])))

    def _render_store(self) -> None:
        for w in self.store_grid.winfo_children():
            w.destroy()
        q = self._search_var.get().strip().lower()
        cat = self._cat_var.get()
        filtered = []
        for a in self._apps:
            if cat != "All Categories" and a.get("category") != cat:
                continue
            if q and q not in f"{a.get('name','')} {a.get('plain','')} {a.get('category','')} {a.get('winget_id','')}".lower():
                continue
            filtered.append(a)
        self.store_count_lbl.configure(text=f"Showing {len(filtered)} of {len(self._apps)} tools")

        self.store_grid.columnconfigure(0, weight=1)
        self.store_grid.columnconfigure(1, weight=1)
        show_tech = self.ctx.pro_mode.get()
        for idx, app in enumerate(filtered):
            card = tk.Frame(self.store_grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=4)
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=8, pady=6)
            tk.Label(left, text=f"{app['name']}  [{app['category']}]", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w").pack(fill="x")
            tk.Label(left, text=app["plain"], font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", wraplength=270, justify="left").pack(fill="x")
            if show_tech and app.get("winget_id"):
                tk.Label(left, text=f"WinGet ID: {app['winget_id']}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], anchor="w").pack(fill="x")
            ObsidianButton(card, "Install", lambda a=app: self._install_store_app(a), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=6, pady=6)

    def _install_store_app(self, app: dict[str, Any]) -> None:
        self.store_pbar["value"] = 0
        self.store_status.configure(text=f"Installing {app['name']}...")

        def _task():
            return install_app(app, on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.store_pbar.configure(value=pv), self.store_status.configure(text=mv))))

        self.ctx.run_bg(f"Install {app['name']}", _task, on_done=lambda res: self.store_status.configure(text=res[1]))

    def refresh_states(self) -> None:
        for tw in TWEAKS:
            self._tweak_rows[tw.id].set_state(get_tweak_state(tw.id))

    def _on_pro(self) -> None:
        for r in self._tweak_rows.values():
            r.update_pro_visibility()
        self._render_store()

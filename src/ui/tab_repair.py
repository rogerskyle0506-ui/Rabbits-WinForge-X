"""Section 8: Deep Repair Suite & Offline Plain-English Error / BSOD Translator."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from src.core.event_bus import bus
from src.engines.error_engine import search_errors
from src.engines.repair_engine import (
    generate_battery_report,
    rebuild_icon_cache_and_explorer,
    repair_store_and_winget,
    reset_spooler_audio_search,
    run_chkdsk_scan,
    run_component_store_cleanup,
    run_dism_restore,
    run_sfc_scan,
)
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, make_card, make_section_banner


class RepairTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._err_query = tk.StringVar(value="")
        self._build()
        bus.subscribe("pro_mode_changed", lambda _: self._render_errors())

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "repair",
            "Section 8 — Deep Repair Suite & Plain-English Error Translator",
            "1-Click Streamed DISM, SFC, Store/WinGet, Icon Cache & Disk Repairs + 40+ Offline Error & BSOD Solutions",
        )

        # Card 1: 1-Click Streamed Repairs
        c1 = make_card(self.inner, "1-Click Deep System Repairs (Live Output)", "All repairs run safely in the background with live progress — zero frozen windows.")
        r1 = tk.Frame(c1, bg=COLORS["card"])
        r1.pack(fill="x", pady=(0, 6))
        ObsidianButton(r1, "DISM /RestoreHealth", self._dism, self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(r1, "SFC /scannow", self._sfc, self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(r1, "Component Store Cleanup", self._cleanup, self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(r1, "Check Disk (C: /scan)", self._chkdsk, self.ctx.images, variant="steel", size="md").pack(side="left")

        r2 = tk.Frame(c1, bg=COLORS["card"])
        r2.pack(fill="x", pady=(0, 8))
        ObsidianButton(r2, "Rebuild Icons + Explorer", lambda: self._simple("Rebuild Icon Cache & Explorer", rebuild_icon_cache_and_explorer), self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(r2, "Repair Store & WinGet", lambda: self._simple("Repair Store & WinGet", repair_store_and_winget), self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(r2, "Reset Printer Spooler", lambda: self._simple("Reset Print Spooler", lambda on_line=None: reset_spooler_audio_search("spooler", on_line)), self.ctx.images, variant="steel", size="sm").pack(side="left", padx=(0, 6))
        ObsidianButton(r2, "Reset Audio", lambda: self._simple("Reset Windows Audio", lambda on_line=None: reset_spooler_audio_search("audio", on_line)), self.ctx.images, variant="steel", size="sm").pack(side="left", padx=(0, 6))
        ObsidianButton(r2, "Reset Search", lambda: self._simple("Reset Search Service", lambda on_line=None: reset_spooler_audio_search("search", on_line)), self.ctx.images, variant="steel", size="sm").pack(side="left", padx=(0, 6))
        ObsidianButton(r2, "Battery Report", self._battery, self.ctx.images, variant="steel", size="sm").pack(side="left")

        self.rep_pbar = ttk.Progressbar(c1, style="Obsidian.Horizontal.TProgressbar", maximum=100)
        self.rep_pbar.pack(fill="x", pady=(0, 6))
        self.rep_log = tk.Text(c1, bg=COLORS["input_bg"], fg=COLORS["text"], font=FONTS["mono"], height=9, bd=0, highlightthickness=1, highlightbackground=COLORS["border"], wrap="word")
        self.rep_log.pack(fill="x")
        self._append("Repair console ready. Click any repair button above.")

        # Card 2: Offline Plain-English Error & BSOD Code Translator
        c2 = make_card(self.inner, "Plain-English Windows Error & BSOD Code Translator (Offline)", "Type any error code (like 0x80070002, 0xC000007B, VIDEO_TDR_FAILURE, or WHEA) for an instant plain-English fix.")
        sbar = tk.Frame(c2, bg=COLORS["card"])
        sbar.pack(fill="x", pady=(0, 8))
        tk.Label(sbar, text="Error / BSOD Code:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, 8))
        ent = tk.Entry(sbar, textvariable=self._err_query, bg=COLORS["input_bg"], fg=COLORS["cyan"], insertbackground=COLORS["cyan"], font=FONTS["body_b"], width=36, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        ent.pack(side="left", ipady=6, padx=(0, 10))
        self._err_query.trace_add("write", lambda *_: self._render_errors())
        self.err_count = tk.Label(sbar, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.err_count.pack(side="left")

        self.err_list = tk.Frame(c2, bg=COLORS["card"])
        self.err_list.pack(fill="x")
        self._render_errors()

    def _append(self, line: str) -> None:
        self.rep_log.configure(state="normal")
        self.rep_log.insert("end", line + "\n")
        self.rep_log.see("end")
        self.rep_log.configure(state="disabled")

    def _run_streamed(self, title: str, fn) -> None:
        if not self.ctx.confirm("Run System Repair", f"Start '{title}' now?"):
            return
        self.rep_pbar["value"] = 0
        self._append(f"=== Starting {title} ===")

        def _task():
            return fn(
                on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self._append(t)),
                on_percent=lambda pct: self.ctx.root.after(0, lambda v=pct: self.rep_pbar.configure(value=v)),
            )

        self.ctx.run_bg(title, _task, on_done=lambda res: (self._append(f"=== {res[1]} ==="), self.ctx.info(title, res[1])))

    def _dism(self) -> None:
        self._run_streamed("DISM /RestoreHealth", run_dism_restore)

    def _sfc(self) -> None:
        self._run_streamed("SFC /scannow", run_sfc_scan)

    def _cleanup(self) -> None:
        self._run_streamed("Component Store Cleanup", run_component_store_cleanup)

    def _chkdsk(self) -> None:
        if not self.ctx.confirm("Check Disk", "Run online Check Disk (chkdsk C: /scan) now?"):
            return
        self._append("=== Starting chkdsk C: /scan ===")
        self.ctx.run_bg("chkdsk C: /scan", lambda: run_chkdsk_scan(on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self._append(t))), on_done=lambda res: self.ctx.info("Check Disk", res[1]))

    def _simple(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Repair", f"Run '{title}' now?"):
            return
        self._append(f"=== Starting {title} ===")
        self.ctx.run_bg(title, lambda: fn(on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self._append(t))), on_done=lambda res: (self._append(res[1]), self.ctx.info(title, res[1])))

    def _battery(self) -> None:
        self.ctx.run_bg("Battery Health Report", generate_battery_report, on_done=lambda res: self.ctx.info("Battery Health Report", res[1]))

    def _render_errors(self) -> None:
        for w in self.err_list.winfo_children():
            w.destroy()
        matches = search_errors(self._err_query.get())
        self.err_count.configure(text=f"{len(matches)} matching error(s)")
        show_tech = self.ctx.pro_mode.get()
        for item in matches[:25]:
            card = tk.Frame(self.err_list, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.pack(fill="x", pady=4)
            top = tk.Frame(card, bg=COLORS["card_alt"])
            top.pack(fill="x", padx=10, pady=(7, 2))
            tk.Label(top, text=item["code"], font=FONTS["mono"], fg=COLORS["bg"], bg=COLORS["crimson"], padx=6, pady=1).pack(side="left", padx=(0, 8))
            tk.Label(top, text=item["name"], font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(side="left")
            tk.Label(top, text=f"  [{item['category']}]", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(side="right")
            tk.Label(card, text="What it means: " + item["plain"], font=FONTS["small"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w", wraplength=840, justify="left").pack(fill="x", padx=10, pady=1)
            tk.Label(card, text="How to fix it: " + item["fix"], font=FONTS["small_b"], fg=COLORS["ok"], bg=COLORS["card_alt"], anchor="w", wraplength=840, justify="left").pack(fill="x", padx=10, pady=(1, 6 if not show_tech else 2))
            if show_tech:
                tk.Label(card, text="Pro / Tech: " + item["tech"], font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], anchor="w", wraplength=840, justify="left").pack(fill="x", padx=10, pady=(0, 6))

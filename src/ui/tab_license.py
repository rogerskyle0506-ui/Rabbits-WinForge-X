"""Section 2: License Diagnostics & Modular Admin Script Launcher."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.license_engine import (
    LicenseReport,
    apply_product_key,
    inspect_license,
    open_activation_settings,
    open_phone_activation,
    read_uefi_oem_key,
    uninstall_retail_key,
)
from src.engines.script_runner import (
    launch_local_script,
    load_custom_scripts,
    open_scripts_json_in_editor,
    run_script_entry,
)
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, make_card, make_section_banner


class LicenseTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._last_report: LicenseReport | None = None
        self._oem_key_str = ""
        self._build()
        bus.subscribe("state_changed", lambda topic: self._refresh_license() if topic == "license" else None)
        bus.subscribe("pro_mode_changed", lambda _: (self._render_license_details(), self._render_script_cards()))
        self._refresh_license()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "license",
            "Section 2 — License Diagnostics & Modular Admin Script Launcher",
            "Live License Inspector, Motherboard OEM Key Reader, Official Key Controls & Custom Script Cards",
        )

        # Card 1: Live License Inspector & UEFI OEM Key Reader
        c1 = make_card(self.inner, "Live Windows License Inspector & Motherboard OEM Key", "Reads your activation status in plain English and checks if your motherboard has a built-in factory Windows key.")
        top_btns = tk.Frame(c1, bg=COLORS["card"])
        top_btns.pack(fill="x", pady=(0, 8))
        ObsidianButton(top_btns, "Refresh License Status", self._refresh_license, self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(top_btns, "Read Motherboard OEM Key", self._read_oem, self.ctx.images, variant="steel", size="md").pack(side="left", padx=(0, 8))
        self.copy_oem_btn = ObsidianButton(top_btns, "Copy OEM Key", self._copy_oem, self.ctx.images, variant="steel", size="sm")
        self.copy_oem_btn.pack(side="left")
        self.copy_oem_btn.set_enabled(False)

        self.lic_summary = tk.Label(c1, text="Reading Windows license status...", font=FONTS["body"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w", justify="left", padx=12, pady=10)
        self.lic_summary.pack(fill="x", pady=(0, 6))
        self.oem_label = tk.Label(c1, text="Motherboard UEFI OEM Key: Click 'Read Motherboard OEM Key' to check.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card"], anchor="w")
        self.oem_label.pack(fill="x")
        self.tech_box = tk.Text(c1, bg=COLORS["input_bg"], fg=COLORS["cyan"], font=FONTS["mono"], height=6, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])

        # Card 2: Official Key & Edition Controls
        c2 = make_card(self.inner, "Official Product Key & Activation Controls", "Apply a valid 25-character key, transfer a retail key to another PC, or open official Windows Activation tools.")
        krow = tk.Frame(c2, bg=COLORS["card"])
        krow.pack(fill="x", pady=(0, 8))
        self.key_entry = tk.Entry(krow, bg=COLORS["input_bg"], fg=COLORS["text"], insertbackground=COLORS["cyan"], font=FONTS["mono"], width=34, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        self.key_entry.pack(side="left", ipady=7, padx=(0, 10))
        self.key_entry.insert(0, "XXXXX-XXXXX-XXXXX-XXXXX-XXXXX")
        ObsidianButton(krow, "Apply & Activate Key", self._apply_key, self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(krow, "Uninstall / Transfer Key", self._uninstall_key, self.ctx.images, variant="steel", size="md").pack(side="left")

        orow = tk.Frame(c2, bg=COLORS["card"])
        orow.pack(fill="x")
        ObsidianButton(orow, "Open Windows Activation", open_activation_settings, self.ctx.images, variant="steel", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(orow, "Phone Activation (slui 4)", open_phone_activation, self.ctx.images, variant="steel", size="md").pack(side="left")

        # Card 3: Modular Custom Admin Script & Tool Launcher
        c3 = make_card(self.inner, "Modular Custom Admin Script & Tool Launcher", "Dynamically loaded from Downloads\\RabbitsWinForgeX\\custom_scripts.json (or bundled data/custom_scripts.json). Drop in any custom admin scripts without touching Python!")
        sbar = tk.Frame(c3, bg=COLORS["card"])
        sbar.pack(fill="x", pady=(0, 8))
        ObsidianButton(sbar, "Browse & Run Local .CMD/.BAT/.PS1", self._browse_local_script, self.ctx.images, variant="primary", size="lg").pack(side="left", padx=(0, 8))
        ObsidianButton(sbar, "Edit custom_scripts.json", self._edit_json, self.ctx.images, variant="cyan", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(sbar, "Reload Cards", self._render_script_cards, self.ctx.images, variant="steel", size="sm").pack(side="left")

        self.script_src_lbl = tk.Label(c3, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.script_src_lbl.pack(fill="x", pady=(0, 6))

        self.script_pbar = ttk.Progressbar(c3, style="Obsidian.Horizontal.TProgressbar", maximum=100)
        self.script_pbar.pack(fill="x", pady=(0, 4))
        self.script_status = tk.Label(c3, text="Ready to run custom admin scripts.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card"], anchor="w")
        self.script_status.pack(fill="x", pady=(0, 8))

        self.cards_container = tk.Frame(c3, bg=COLORS["card"])
        self.cards_container.pack(fill="x")
        self._render_script_cards()

    def _refresh_license(self) -> None:
        def _done(rep: LicenseReport) -> None:
            self._last_report = rep
            self._render_license_details()

        self.ctx.run_bg("Inspect Windows License", inspect_license, on_done=_done)

    def _render_license_details(self) -> None:
        rep = self._last_report
        if rep is None:
            return
        self.lic_summary.configure(
            text=(
                f"Edition: {rep.edition}\n"
                f"Status: {rep.status_plain}   |   Channel: {rep.channel}   |   Last 5 Chars: {rep.partial_key}\n"
                f"Expiration: {rep.expiration_plain}"
            )
        )
        if self.ctx.pro_mode.get():
            self.tech_box.configure(state="normal")
            self.tech_box.delete("1.0", "end")
            self.tech_box.insert("1.0", f"--- slmgr /dli ---\n{rep.raw_dli}\n\n--- slmgr /xpr ---\n{rep.raw_xpr}\n\n--- slmgr /dlv ---\n{rep.raw_dlv[:1200]}")
            self.tech_box.configure(state="disabled")
            self.tech_box.pack(fill="x", pady=(8, 0))
        else:
            self.tech_box.pack_forget()

    def _read_oem(self) -> None:
        def _done(res: tuple[bool, str]) -> None:
            ok, val = res
            if ok:
                self._oem_key_str = val
                self.oem_label.configure(text=f"Motherboard UEFI OEM Key: {val}", fg=COLORS["ok"])
                self.copy_oem_btn.set_enabled(True)
            else:
                self.oem_label.configure(text=f"Motherboard UEFI OEM Key: {val}", fg=COLORS["warn"])

        self.ctx.run_bg("Read Motherboard OEM Key", read_uefi_oem_key, on_done=_done)

    def _copy_oem(self) -> None:
        if self._oem_key_str:
            self.ctx.root.clipboard_clear()
            self.ctx.root.clipboard_append(self._oem_key_str)
            self.ctx.info("Copied", "Motherboard OEM key copied to clipboard!")

    def _apply_key(self) -> None:
        key = self.key_entry.get().strip()
        if not self.ctx.confirm("Apply Product Key", f"Install and activate Windows product key ending in {key[-5:]}?"):
            return
        self.ctx.run_bg("Apply Product Key", lambda: apply_product_key(key), on_done=lambda res: (self._refresh_license(), self.ctx.info("Product Key", res[1])))

    def _uninstall_key(self) -> None:
        if not self.ctx.confirm("Uninstall Product Key", "Remove the current product key from this PC so you can transfer your retail license?"):
            return
        self.ctx.run_bg("Uninstall Product Key", uninstall_retail_key, on_done=lambda res: (self._refresh_license(), self.ctx.info("Uninstall Key", res[1])))

    def _edit_json(self) -> None:
        path = open_scripts_json_in_editor()
        self.ctx.info("Custom Scripts Catalog", f"Opened:\n{path}\n\nSave your edits and click 'Reload Cards' to see them immediately!")
        self._render_script_cards()

    def _browse_local_script(self) -> None:
        chosen = filedialog.askopenfilename(title="Select Local Admin Script", filetypes=[("Windows Scripts", "*.cmd *.bat *.ps1"), ("All Files", "*.*")])
        if not chosen:
            return
        p = Path(chosen)
        if not self.ctx.confirm("Run Local Script", f"Launch '{p.name}' in an interactive Administrator console window?"):
            return
        self.ctx.run_bg(f"Run {p.name}", lambda: launch_local_script(p, elevated=True), on_done=lambda res: self.script_status.configure(text=res[1].replace("\n", " ")))

    def _badge_style(self, badge: str) -> tuple[str, str]:
        up = badge.upper()
        if "RECOMMENDED" in up:
            return COLORS["crimson"], COLORS["text"]
        if "BACKUP" in up:
            return COLORS["warn"], COLORS["bg"]
        if "OPEN SOURCE" in up:
            return COLORS["ok"], "#06120B"
        return COLORS["cyan"], COLORS["bg"]

    def _render_script_cards(self) -> None:
        for w in self.cards_container.winfo_children():
            w.destroy()
        entries, source = load_custom_scripts()
        self.script_src_lbl.configure(text=f"Loaded {len(entries)} script card(s) from: {source}")
        show_tech = self.ctx.pro_mode.get()

        for entry in entries:
            card = tk.Frame(self.cards_container, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.pack(fill="x", pady=5)
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=12, pady=10)

            hdr = tk.Frame(left, bg=COLORS["card_alt"])
            hdr.pack(fill="x")
            badge = str(entry.get("badge") or entry.get("mode") or "SCRIPT").upper()
            bg_c, fg_c = self._badge_style(badge)
            tk.Label(hdr, text=badge, font=FONTS["small_b"], fg=fg_c, bg=bg_c, padx=7, pady=1).pack(side="left", padx=(0, 8))
            tk.Label(hdr, text=f"[{entry.get('category', 'Admin')}]", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(side="left")

            tk.Label(left, text=str(entry.get("title", "Script")), font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x", pady=(4, 2))
            tk.Label(left, text=str(entry.get("description", "")), font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x")

            if show_tech:
                mode = str(entry.get("mode", ""))
                detail = entry.get("command") or (entry.get("urls")[0] if entry.get("urls") else entry.get("fallback_url", ""))
                tk.Label(left, text=f"Tech ({mode}): {detail}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], anchor="w", wraplength=540, justify="left").pack(fill="x", pady=(4, 0))

            right = tk.Frame(card, bg=COLORS["card_alt"])
            right.pack(side="right", padx=12, pady=10)
            ObsidianButton(right, "Run Script", lambda e=entry: self._run_card(e), self.ctx.images, variant="primary", size="sm").pack(pady=(0, 5))
            fb = str(entry.get("fallback_url") or "").strip()
            if fb:
                ObsidianButton(right, "Open Site", lambda u=fb: webbrowser.open(u), self.ctx.images, variant="steel", size="sm").pack()

    def _run_card(self, entry: dict[str, Any]) -> None:
        title = str(entry.get("title", "Custom Script"))
        if not self.ctx.confirm("Run Admin Script", f"Run '{title}' now?"):
            return
        self.script_pbar["value"] = 0
        self.script_status.configure(text=f"Starting {title}...")

        def _task() -> tuple[bool, str]:
            return run_script_entry(
                entry,
                on_progress=lambda pct, msg: self.ctx.root.after(0, lambda p=pct, m=msg: (self.script_pbar.configure(value=p), self.script_status.configure(text=m))),
            )

        self.ctx.run_bg(title, _task, on_done=lambda res: self.script_status.configure(text=res[1].replace("\n", " ")))

"""Section 1: System Health, Updates & OS Control Center."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.health_scanner import HealthItem, run_20_point_scan
from src.engines.update_engine import (
    evaluate_win11_readiness,
    get_update_states,
    install_local_package,
    reset_windows_update,
    scan_downloads_for_updates,
    set_pause_updates,
    set_security_updates_only,
    set_stop_forced_reboots,
)
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton, ScrollableFrame, TweakRow, make_card, make_section_banner


class HealthTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._tweak_rows: dict[str, TweakRow] = {}
        self._health_items: list[HealthItem] = []
        self._build()
        bus.subscribe("state_changed", lambda _: self.refresh_states())
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro_toggle())
        self.refresh_states()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "health",
            "Section 1 — System Health, Updates & OS Control Center",
            "20-Point PC Checkup, Safe Update Controls, Win10/11 Readiness & Local .MSU/.CAB Installer",
        )

        # Card 1: 20-Point Deep Health Scanner
        c1 = make_card(self.inner, "20-Point Deep Health Scanner", "Checks Windows build, updates, WinGet, VC++, .NET, DirectX, WebView2, GPU, TPM, Secure Boot, Defender & SSD TRIM.")
        bar = tk.Frame(c1, bg=COLORS["card"])
        bar.pack(fill="x", pady=(0, 8))
        ObsidianButton(bar, "Run 20-Point Health Scan", self._run_scan, self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 10))
        self.scan_summary = tk.Label(bar, text="Click 'Run 20-Point Health Scan' to inspect this PC.", font=FONTS["body"], fg=COLORS["muted"], bg=COLORS["card"])
        self.scan_summary.pack(side="left")

        self.scan_grid = tk.Frame(c1, bg=COLORS["card"])
        self.scan_grid.pack(fill="x")

        # Card 2: Windows 10 ESU & Windows 11 Hardware Readiness
        c2 = make_card(self.inner, "OS Lifecycle & Windows 11 Hardware Readiness", "Instant hardware check for TPM 2.0, Secure Boot, 64-bit CPU, and RAM.")
        self.readiness_frame = tk.Frame(c2, bg=COLORS["card"])
        self.readiness_frame.pack(fill="x")
        self._render_readiness()

        # Card 3: Reversible Windows Update Master Controls
        c3 = make_card(self.inner, "Windows Update Master Controls (Reversible)", "Keep security patches flowing while stopping unwanted major feature upgrades and surprise restarts.")
        self._tweak_rows["security_only"] = TweakRow(
            c3, self.ctx,
            "Security Updates Only (Defer Major Feature Upgrades 365 Days)",
            "Gets monthly security fixes while holding back disruptive yearly Windows feature upgrades.",
            r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\DeferFeatureUpdatesPeriodInDays=365",
            lambda: self._confirm_run("Security Updates Only", lambda: set_security_updates_only(True)),
            lambda: self._confirm_run("Restore Default Updates", lambda: set_security_updates_only(False)),
        )
        self._tweak_rows["no_auto_reboot"] = TweakRow(
            c3, self.ctx,
            "Stop Forced Auto-Reboots While Signed In",
            "Stops Windows from restarting your PC on its own while you are using it.",
            r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU\NoAutoRebootWithLoggedOnUsers=1",
            lambda: self._confirm_run("Stop Forced Reboots", lambda: set_stop_forced_reboots(True)),
            lambda: self._confirm_run("Restore Default Reboots", lambda: set_stop_forced_reboots(False)),
        )
        self._tweak_rows["paused"] = TweakRow(
            c3, self.ctx,
            "Pause Windows Updates (35 Days)",
            "Temporarily pauses updates for 35 days; click Undo / Default anytime to resume immediately.",
            r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings\PauseUpdatesExpiryTime",
            lambda: self._confirm_run("Pause Updates 35 Days", lambda: set_pause_updates(True, 35)),
            lambda: self._confirm_run("Resume Updates", lambda: set_pause_updates(False)),
            active_label="PAUSED",
            off_label="RUNNING",
        )
        rst_bar = tk.Frame(c3, bg=COLORS["card"])
        rst_bar.pack(fill="x", pady=(8, 0))
        ObsidianButton(rst_bar, "1-Click Windows Update Reset", self._reset_wu, self.ctx.images, variant="cyan", size="md").pack(side="left")
        tk.Label(rst_bar, text="Fixes stuck downloads & 0x8007xxxx errors by cleanly rebuilding the update cache.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"]).pack(side="left", padx=12)

        # Card 4: Local .MSU / .CAB DISM Installer + Downloads Watcher
        c4 = make_card(self.inner, "Local .MSU / .CAB Update Installer (Live DISM Progress)", "Automatically finds .MSU or .CAB files in your Downloads folder, or pick any file manually.")
        u_bar = tk.Frame(c4, bg=COLORS["card"])
        u_bar.pack(fill="x", pady=(0, 8))
        ObsidianButton(u_bar, "Browse .MSU / .CAB File", self._browse_pkg, self.ctx.images, variant="primary", size="md").pack(side="left", padx=(0, 8))
        ObsidianButton(u_bar, "Scan Downloads Folder", self._scan_downloads, self.ctx.images, variant="steel", size="md").pack(side="left")

        self.dl_list_frame = tk.Frame(c4, bg=COLORS["card"])
        self.dl_list_frame.pack(fill="x", pady=(0, 6))

        self.pkg_pbar = ttk.Progressbar(c4, style="Cyan.Horizontal.TProgressbar", maximum=100)
        self.pkg_pbar.pack(fill="x", pady=(4, 4))
        self.pkg_status = tk.Label(c4, text="Idle — Ready for .MSU / .CAB install.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w")
        self.pkg_status.pack(fill="x")
        self._scan_downloads()

    def _render_readiness(self) -> None:
        for w in self.readiness_frame.winfo_children():
            w.destroy()
        checks = evaluate_win11_readiness(self.ctx.profile)
        row = tk.Frame(self.readiness_frame, bg=COLORS["card"])
        row.pack(fill="x")
        for label, (passed, detail) in checks.items():
            box = tk.Frame(row, bg=COLORS["card_alt"], highlightbackground=COLORS["ok"] if passed else COLORS["warn"], highlightthickness=1)
            box.pack(side="left", fill="x", expand=True, padx=4, pady=2)
            tk.Label(box, text=("PASS: " if passed else "CHECK: ") + label, font=FONTS["small_b"], fg=COLORS["ok"] if passed else COLORS["warn"], bg=COLORS["card_alt"]).pack(anchor="w", padx=8, pady=(6, 1))
            tk.Label(box, text=detail, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(anchor="w", padx=8, pady=(0, 6))

    def _run_scan(self) -> None:
        self.scan_summary.configure(text="Scanning 20 system checkpoints...", fg=COLORS["cyan"])

        def _done(res: Any) -> None:
            prof, items = res
            self.ctx.profile = prof
            self._health_items = items
            self._render_readiness()
            self._render_health_items()

        self.ctx.run_bg("20-Point Health Scan", lambda: run_20_point_scan(self.ctx.profile), on_done=_done)

    def _render_health_items(self) -> None:
        for w in self.scan_grid.winfo_children():
            w.destroy()
        ok_n = sum(1 for i in self._health_items if i.status == "OK")
        warn_n = sum(1 for i in self._health_items if i.status in ("WARN", "ISSUE"))
        self.scan_summary.configure(text=f"Scan complete: {ok_n} Healthy | {warn_n} Need Attention | {len(self._health_items)} Total Checks", fg=COLORS["ok"] if warn_n == 0 else COLORS["warn"])
        color_map = {"OK": COLORS["ok"], "WARN": COLORS["warn"], "ISSUE": COLORS["err"], "INFO": COLORS["cyan"]}
        show_tech = self.ctx.pro_mode.get()
        for item in self._health_items:
            row = tk.Frame(self.scan_grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            row.pack(fill="x", pady=2)
            st_col = color_map.get(item.status, COLORS["muted"])
            tk.Label(row, text=f"{item.index:02d}. {item.status}", font=FONTS["small_b"], fg=COLORS["bg"], bg=st_col, width=9).pack(side="left", padx=6, pady=5)
            tk.Label(row, text=item.name, font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"], width=28, anchor="w").pack(side="left", padx=6)
            detail = item.plain_detail + (f"   [{item.tech_detail}]" if show_tech else "")
            tk.Label(row, text=detail, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", wraplength=480, justify="left").pack(side="left", fill="x", expand=True, padx=6, pady=4)

    def _confirm_run(self, title: str, fn: Any) -> None:
        if not self.ctx.confirm("Confirm System Change", f"Apply '{title}' now? You can undo this anytime with 1 click."):
            return
        self.ctx.run_bg(title, fn, on_done=lambda res: (self.refresh_states(), self.ctx.info(title, res[1])))

    def _reset_wu(self) -> None:
        if not self.ctx.confirm("Reset Windows Update", "Stop update services, refresh the update cache, and restart services now?"):
            return
        self.ctx.run_bg("Windows Update Reset", reset_windows_update, on_done=lambda res: self.ctx.info("Windows Update Reset", res[1]))

    def _scan_downloads(self) -> None:
        for w in self.dl_list_frame.winfo_children():
            w.destroy()
        found = scan_downloads_for_updates()
        if not found:
            tk.Label(self.dl_list_frame, text="No .MSU or .CAB files found in your Downloads folder right now.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"]).pack(anchor="w")
            return
        for p in found[:6]:
            row = tk.Frame(self.dl_list_frame, bg=COLORS["card_alt"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"Found: {p.name}", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(side="left", padx=8, pady=4)
            ObsidianButton(row, "Install Now", lambda path=p: self._install_pkg(path), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=6, pady=3)

    def _browse_pkg(self) -> None:
        chosen = filedialog.askopenfilename(title="Select Windows Update (.MSU or .CAB)", filetypes=[("Windows Update Packages", "*.msu *.cab"), ("All Files", "*.*")])
        if chosen:
            self._install_pkg(Path(chosen))

    def _install_pkg(self, pkg: Path) -> None:
        if not self.ctx.confirm("Install Update Package", f"Install {pkg.name} using Windows DISM now?"):
            return
        self.pkg_pbar["value"] = 0
        self.pkg_status.configure(text=f"Installing {pkg.name}...")

        def _task() -> tuple[bool, str]:
            return install_local_package(
                pkg,
                on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self.pkg_status.configure(text=t[:110])),
                on_percent=lambda pct: self.ctx.root.after(0, lambda v=pct: self.pkg_pbar.configure(value=v)),
            )

        self.ctx.run_bg(f"Install {pkg.name}", _task, on_done=lambda res: self.ctx.info("DISM Package Installer", res[1]))

    def refresh_states(self) -> None:
        st = get_update_states()
        for k, row in self._tweak_rows.items():
            row.set_state(bool(st.get(k, False)))

    def _on_pro_toggle(self) -> None:
        for row in self._tweak_rows.values():
            row.update_pro_visibility()
        if self._health_items:
            self._render_health_items()

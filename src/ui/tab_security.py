"""Section 6: Privacy & Security Hardening Vault."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from src.core.event_bus import bus
from src.engines.security_engine import (
    apply_hosts_blocker,
    export_bitlocker_recovery_key,
    get_privacy_security_states,
    harden_defender,
    harden_legacy_protocols,
    restore_hosts_file,
    toggle_activity_and_ceip,
    toggle_ads_and_suggestions,
    toggle_bing_start_search,
    toggle_location_tracking,
    toggle_telemetry,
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


class SecurityTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._rows: dict[str, TweakRow] = {}
        self._build()
        bus.subscribe("state_changed", lambda t: self.refresh_states() if t == "security" else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro(), owner=self)
        self.refresh_states()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "security",
            "Section 6 — Privacy & Security Hardening Vault",
            "Reversible Privacy Lockdown, Defender Hardening, BitLocker Key Backup & System-Wide Hosts Blocker",
        )

        # Card 1: Reversible Privacy Lockdown
        c1 = make_card(self.inner, "Reversible Privacy Lockdown", "Stop Windows tracking, built-in ads, and Start Menu Bing clutter with 1-click undo.")
        self._rows["telemetry_off"] = TweakRow(c1, self.ctx, "Lock Down Windows Telemetry & Feedback", "Sets diagnostic data to minimum, stops DiagTrack, and silences feedback popups.", "DataCollection\\AllowTelemetry=0 + DiagTrack Disabled", lambda: self._run("Lock Down Telemetry", lambda: toggle_telemetry(True)), lambda: self._run("Restore Telemetry", lambda: toggle_telemetry(False)), "LOCKED", "DEFAULT")
        self._rows["ads_off"] = TweakRow(c1, self.ctx, "Disable Advertising ID & Windows Ads", "Stops Start Menu promos, Lock Screen tips, Settings ads, and Tailored Experiences.", "AdvertisingInfo\\Enabled=0 + ContentDeliveryManager", lambda: self._run("Disable Windows Ads", lambda: toggle_ads_and_suggestions(True)), lambda: self._run("Restore Windows Ads", lambda: toggle_ads_and_suggestions(False)), "AD-FREE", "DEFAULT")
        self._rows["activity_off"] = TweakRow(c1, self.ctx, "Disable Activity History & CEIP Tracking", "Stops Windows from logging your app/file timeline and uploading it to Microsoft.", "Policies\\System\\EnableActivityFeed=0 & CEIPEnable=0", lambda: self._run("Disable Activity History", lambda: toggle_activity_and_ceip(True)), lambda: self._run("Restore Activity History", lambda: toggle_activity_and_ceip(False)), "OFF", "DEFAULT")
        self._rows["bing_off"] = TweakRow(c1, self.ctx, "Disable Bing Web Search in Start Menu", "Makes Start search instant and local-only without web results.", "Policies\\Explorer\\DisableSearchBoxSuggestions=1", lambda: self._run("Disable Start Bing", lambda: toggle_bing_start_search(True)), lambda: self._run("Restore Start Bing", lambda: toggle_bing_start_search(False)), "LOCAL ONLY", "BING ON")
        self._rows["location_off"] = TweakRow(c1, self.ctx, "Disable System Location Tracking", "Turns off Windows geolocation tracking for apps and services.", "Policies\\LocationAndSensors\\DisableLocation=1", lambda: self._run("Disable Location", lambda: toggle_location_tracking(True)), lambda: self._run("Restore Location", lambda: toggle_location_tracking(False)), "BLOCKED", "DEFAULT")

        # Card 2: Security Hardening, BitLocker & Hosts Blocker (Clean FlowRows!)
        c2 = make_card(self.inner, "Security Hardening, BitLocker Key Backup & Hosts Blocker", "Strengthen Defender, lock legacy attack surfaces, export BitLocker recovery keys, and block ads/malware system-wide.")
        srow = FlowRow(c2)
        srow.pack(fill="x", pady=(0, px(8)))
        srow.add(ObsidianButton(srow, "Harden Defender", lambda: self._run("Harden Defender (PUA + Network + ASR)", lambda: harden_defender(True)), self.ctx.images, variant="primary", size="md"))
        srow.add(ObsidianButton(srow, "Block SMBv1 & AutoRun", lambda: self._run("Harden Legacy Protocols", lambda: harden_legacy_protocols(True)), self.ctx.images, variant="cyan", size="md"))
        srow.add(ObsidianButton(srow, "Export BitLocker Key", lambda: self._run("Export BitLocker Recovery Key", export_bitlocker_recovery_key), self.ctx.images, variant="steel", size="md"))

        h_status_row = tk.Frame(c2, bg=COLORS["card"])
        h_status_row.pack(fill="x", pady=(px(2), px(6)))
        self.hosts_pill = tk.Label(h_status_row, text="HOSTS: DEFAULT", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["card_alt"], padx=px(10), pady=px(4))
        self.hosts_pill.pack(side="left")

        hrow = FlowRow(c2)
        hrow.pack(fill="x")
        hrow.add(ObsidianButton(hrow, "StevenBlack Hosts", lambda: self._run("StevenBlack Hosts Blocker", lambda: apply_hosts_blocker("stevenblack")), self.ctx.images, variant="cyan", size="md"))
        hrow.add(ObsidianButton(hrow, "HaGeZi Pro Hosts", lambda: self._run("HaGeZi Pro Hosts Blocker", lambda: apply_hosts_blocker("hagezi")), self.ctx.images, variant="cyan", size="md"))
        hrow.add(ObsidianButton(hrow, "Restore Hosts", lambda: self._run("Restore Original Hosts", restore_hosts_file), self.ctx.images, variant="steel", size="md"))

        # Card 3: Companion Privacy & Security Tools
        c3 = make_card(self.inner, "Trusted Privacy & Security Companion Tools", "Install directly via WinGet with automatic direct fallback.")
        self.sec_pbar = ttk.Progressbar(c3, style="Cyan.Horizontal.TProgressbar", maximum=100)
        self.sec_pbar.pack(fill="x", pady=(0, px(4)))
        self.sec_status = AutoWrapLabel(c3, text="Pick any security companion below to install.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.sec_status.pack(fill="x", pady=(0, px(8)))

        sec_apps = [a for a in load_apps_catalog() if a.get("category") == "Security & Privacy"]
        grid = tk.Frame(c3, bg=COLORS["card"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="secapp")
        grid.columnconfigure(1, weight=1, uniform="secapp")
        for idx, app in enumerate(sec_apps):
            card = tk.Frame(grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            ObsidianButton(card, "Install", lambda a=app: self._install_sec(a), self.ctx.images, variant="cyan", size="sm").pack(side="right", padx=px(6), pady=px(6))
            left = tk.Frame(card, bg=COLORS["card_alt"])
            left.pack(side="left", fill="both", expand=True, padx=(px(8), px(4)), pady=px(6))
            AutoWrapLabel(left, text=app["name"], font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(left, text=app["plain"], font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")

    def _run(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Security Change", f"Apply '{title}' now?"):
            return
        self.ctx.run_bg(title, fn, on_done=lambda res: (self.refresh_states(), self.ctx.info(title, res[1])))

    def _install_sec(self, app: dict[str, Any]) -> None:
        self.sec_pbar["value"] = 0
        self.sec_status.configure(text=f"Installing {app['name']}...")

        def _task():
            return install_app(app, on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.sec_pbar.configure(value=pv), self.sec_status.configure(text=mv))))

        self.ctx.run_bg(f"Install {app['name']}", _task, on_done=lambda res: self.sec_status.configure(text=res[1]))

    def refresh_states(self) -> None:
        st = get_privacy_security_states()
        for k, row in self._rows.items():
            row.set_state(bool(st.get(k, False)))
        if st.get("hosts_blocker"):
            self.hosts_pill.configure(text="HOSTS BLOCKER: ACTIVE", bg=COLORS["ok"], fg="#06120B")
        else:
            self.hosts_pill.configure(text="HOSTS: DEFAULT", bg=COLORS["card_alt"], fg=COLORS["muted"])

    def _on_pro(self) -> None:
        for r in self._rows.values():
            r.update_pro_visibility()

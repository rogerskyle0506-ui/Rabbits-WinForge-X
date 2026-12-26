"""Section 4: Extreme Speed, Latency & Performance Engine."""

from __future__ import annotations

import tkinter as tk

from src.core.event_bus import bus
from src.engines.performance_engine import (
    SAFE_SERVICES,
    apply_preset,
    get_performance_states,
    list_startup_apps,
    remove_startup_app,
    reset_network_stack,
    run_ssd_trim,
    set_dns_provider,
    set_hibernation,
    set_service_state,
    set_ultimate_power_plan,
    toggle_background_apps,
    toggle_delivery_optimization,
    toggle_network_throttling,
    toggle_ntfs_last_access,
    toggle_tcp_nagle,
    toggle_visual_effects_speed,
)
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


class SpeedTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._rows: dict[str, TweakRow] = {}
        self._build()
        bus.subscribe("state_changed", lambda t: self.refresh_states() if t == "performance" else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro(), owner=self)
        self.refresh_states()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "speed",
            "Section 4 — Extreme Speed, Latency & Performance Engine",
            "1-Click Speed Presets, Startup App Manager, Safe Services Optimizer, SSD TRIM & Fast DNS",
        )

        # Card 1: 1-Click Presets (Auto-wrapping FlowRow!)
        c1 = make_card(self.inner, "1-Click Performance Presets", "Automatically warns before applying desktop-only power tweaks if this PC is running on a laptop battery.")
        prow = FlowRow(c1)
        prow.pack(fill="x")
        prow.add(ObsidianButton(prow, "Safe Speed", lambda: self._apply_preset("safe"), self.ctx.images, variant="cyan", size="md"))
        prow.add(ObsidianButton(prow, "Extreme Desktop", lambda: self._apply_preset("extreme"), self.ctx.images, variant="primary", size="md"))
        prow.add(ObsidianButton(prow, "Laptop Battery-Safe", lambda: self._apply_preset("laptop"), self.ctx.images, variant="steel", size="md"))
        prow.add(ObsidianButton(prow, "Restore Defaults", lambda: self._apply_preset("restore"), self.ctx.images, variant="steel", size="md"))

        # Card 2: Individual Reversible Speed Tweaks
        c2 = make_card(self.inner, "Individual Speed & Storage Controls", "Every tweak below is 100% reversible.")
        self._rows["hibernation_off"] = TweakRow(c2, self.ctx, "Disable Hibernation (Free Up GBs on System Drive)", "Removes hiberfil.sys to reclaim several gigabytes of SSD space.", "powercfg -h off", lambda: self._run("Disable Hibernation", lambda: set_hibernation(True)), lambda: self._run("Enable Hibernation", lambda: set_hibernation(False)), "OFF (FREED)", "ENABLED")
        self._rows["delivery_opt_off"] = TweakRow(c2, self.ctx, "Disable Windows Update P2P Bandwidth Sharing", "Stops Windows from uploading updates to other PCs over your internet connection.", "DeliveryOptimization\\DODownloadMode=0", lambda: self._run("Disable P2P Updates", lambda: toggle_delivery_optimization(True)), lambda: self._run("Restore Delivery Opt", lambda: toggle_delivery_optimization(False)))
        self._rows["bg_apps_off"] = TweakRow(c2, self.ctx, "Disable Unneeded Background UWP Apps", "Stops Microsoft Store apps from quietly using RAM & CPU when closed.", "BackgroundAccessApplications\\GlobalUserDisabled=1", lambda: self._run("Disable Background Apps", lambda: toggle_background_apps(True)), lambda: self._run("Enable Background Apps", lambda: toggle_background_apps(False)))
        self._rows["visual_perf"] = TweakRow(c2, self.ctx, "Snappy Visual Effects (Best Performance)", "Reduces heavy window animation lag for instant menu response.", "Explorer\\VisualEffects\\VisualFXSetting=2", lambda: self._run("Visual Effects Speed", lambda: toggle_visual_effects_speed(True)), lambda: self._run("Default Visual Effects", lambda: toggle_visual_effects_speed(False)))

        util_row = FlowRow(c2)
        util_row.pack(fill="x", pady=(px(8), 0))
        util_row.add(ObsidianButton(util_row, "Ultimate Power + Unpark", self._ultimate_power, self.ctx.images, variant="primary", size="md"))
        util_row.add(ObsidianButton(util_row, "Run SSD TRIM", lambda: self._run("SSD TRIM", run_ssd_trim), self.ctx.images, variant="cyan", size="md"))
        util_row.add(ObsidianButton(util_row, "Reduce SSD Writes", lambda: self._run("NTFS Last-Access Off", lambda: toggle_ntfs_last_access(True)), self.ctx.images, variant="steel", size="md"))

        # Card 3: Low-Latency Network & Encrypted DNS
        c3 = make_card(self.inner, "Low-Latency Network Boost & Fast DNS Switcher", "Switch to fast privacy DNS servers, reduce gaming ping jitter, or reset a broken network stack.")
        drow = FlowRow(c3)
        drow.pack(fill="x", pady=(0, px(8)))
        drow.add(ObsidianButton(drow, "Cloudflare 1.1.1.1", lambda: self._run("Cloudflare DNS", lambda: set_dns_provider("cloudflare")), self.ctx.images, variant="cyan", size="sm"))
        drow.add(ObsidianButton(drow, "Quad9 9.9.9.9", lambda: self._run("Quad9 DNS", lambda: set_dns_provider("quad9")), self.ctx.images, variant="cyan", size="sm"))
        drow.add(ObsidianButton(drow, "AdGuard DNS", lambda: self._run("AdGuard DNS", lambda: set_dns_provider("adguard")), self.ctx.images, variant="cyan", size="sm"))
        drow.add(ObsidianButton(drow, "Reset DHCP DNS", lambda: self._run("Reset DNS to DHCP", lambda: set_dns_provider("dhcp")), self.ctx.images, variant="steel", size="sm"))
        drow.add(ObsidianButton(drow, "Reset Network", lambda: self._run("Full Network Stack Reset", reset_network_stack), self.ctx.images, variant="primary", size="sm"))

        self._rows["net_throttle_off"] = TweakRow(c3, self.ctx, "Disable Windows Network Throttling Index", "Prevents Windows from throttling background network packets during media or games.", "Multimedia\\SystemProfile\\NetworkThrottlingIndex=0xFFFFFFFF", lambda: self._run("Disable Network Throttling", lambda: toggle_network_throttling(True)), lambda: self._run("Restore Network Throttling", lambda: toggle_network_throttling(False)))
        nrow = FlowRow(c3)
        nrow.pack(fill="x", pady=(px(6), 0))
        nrow.add(ObsidianButton(nrow, "TCP/Nagle Low Latency", lambda: self._run("TCP/Nagle Gaming Mode", lambda: toggle_tcp_nagle(True)), self.ctx.images, variant="cyan", size="md"))
        nrow.add(ObsidianButton(nrow, "Restore TCP/Nagle", lambda: self._run("Restore TCP/Nagle", lambda: toggle_tcp_nagle(False)), self.ctx.images, variant="steel", size="md"))

        # Card 4: Safe Background Services Optimizer (Clean stacked left text + right buttons!)
        c4 = make_card(self.inner, "Safe Background Services Optimizer (1-Click Undo)", "Only lists non-critical services that are safe to disable and easy to restore.")
        for svc, title, desc in SAFE_SERVICES:
            r = tk.Frame(c4, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            r.pack(fill="x", pady=3)
            btns = tk.Frame(r, bg=COLORS["card_alt"])
            btns.pack(side="right", padx=px(8), pady=px(6))
            ObsidianButton(btns, "Disable", lambda s=svc: self._run(f"Disable {s}", lambda: set_service_state(s, True)), self.ctx.images, variant="steel", size="sm").pack(side="left", padx=(0, 6))
            ObsidianButton(btns, "Restore", lambda s=svc: self._run(f"Restore {s}", lambda: set_service_state(s, False)), self.ctx.images, variant="cyan", size="sm").pack(side="left")

            info = tk.Frame(r, bg=COLORS["card_alt"])
            info.pack(side="left", fill="both", expand=True, padx=(px(10), px(6)), pady=px(6))
            AutoWrapLabel(info, text=f"{title} ({svc})", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
            AutoWrapLabel(info, text=desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")

        # Card 5: Async Startup App Manager
        c5 = make_card(self.inner, "Startup App Manager", "Stop slow programs from launching automatically every time you turn on your PC.")
        srow = FlowRow(c5)
        srow.pack(fill="x", pady=(0, px(8)))
        srow.add(ObsidianButton(srow, "Scan Startup Apps", self._load_startup, self.ctx.images, variant="cyan", size="md"))
        self.startup_frame = tk.Frame(c5, bg=COLORS["card"])
        self.startup_frame.pack(fill="x")

    def _laptop_warn(self) -> bool:
        if self.ctx.profile.is_laptop:
            return self.ctx.confirm(
                "Laptop Battery Warning",
                "This PC appears to be a laptop with a battery.\nDesktop-only Ultimate Performance power tweaks increase fan noise and drain battery faster.\n\nContinue anyway?",
            )
        return True

    def _ultimate_power(self) -> None:
        if not self._laptop_warn():
            return
        self._run("Ultimate Performance Power Plan", lambda: set_ultimate_power_plan(True))

    def _apply_preset(self, preset: str) -> None:
        if preset == "extreme" and not self._laptop_warn():
            return
        self._run(f"Apply '{preset.title()}' Preset", lambda: apply_preset(preset))

    def _run(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Performance Change", f"Run '{title}' now?"):
            return
        self.ctx.run_bg(title, fn, on_done=lambda res: (self.refresh_states(), self.ctx.info(title, res[1])))

    def _load_startup(self) -> None:
        for w in self.startup_frame.winfo_children():
            w.destroy()
        AutoWrapLabel(self.startup_frame, text="Loading startup apps...", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card"]).pack(fill="x")

        def _done(items: list[dict[str, str]]) -> None:
            for w in self.startup_frame.winfo_children():
                w.destroy()
            if not items:
                AutoWrapLabel(self.startup_frame, text="No registry Run startup items detected.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"]).pack(fill="x")
                return
            for it in items:
                r = tk.Frame(self.startup_frame, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
                r.pack(fill="x", pady=2)
                ObsidianButton(r, "Remove", lambda sc=it["scope"], nm=it["name"]: self._remove_startup(sc, nm), self.ctx.images, variant="primary", size="sm").pack(side="right", padx=px(8), pady=px(5))
                info = tk.Frame(r, bg=COLORS["card_alt"])
                info.pack(side="left", fill="both", expand=True, padx=(px(10), px(6)), pady=px(5))
                AutoWrapLabel(info, text=f"[{it['scope']}] {it['name']}", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(fill="x")
                AutoWrapLabel(info, text=it["command"][:120], font=FONTS["mono"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x")

        self.ctx.run_bg("Scan Startup Apps", list_startup_apps, on_done=_done)

    def _remove_startup(self, scope: str, name: str) -> None:
        if not self.ctx.confirm("Remove Startup Entry", f"Stop '{name}' from auto-starting with Windows?"):
            return
        self.ctx.run_bg(f"Remove Startup {name}", lambda: remove_startup_app(scope, name), on_done=lambda res: (self._load_startup(), self.ctx.info("Startup Manager", res[1])))

    def refresh_states(self) -> None:
        st = get_performance_states()
        for k, row in self._rows.items():
            row.set_state(bool(st.get(k, False)))

    def _on_pro(self) -> None:
        for r in self._rows.values():
            r.update_pro_visibility()

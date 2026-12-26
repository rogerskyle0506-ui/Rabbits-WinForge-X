"""Section 3: Bloatware, AI, Copilot & Recall Remover (100% Reversible)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from src.core.event_bus import bus
from src.engines.ai_remover import (
    get_ai_states,
    remove_all_windows_ai,
    restore_all_windows_ai,
    toggle_app_ai_features,
    toggle_click_to_do,
    toggle_copilot,
    toggle_input_insights,
    toggle_recall,
)
from src.engines.debloat_engine import (
    get_clutter_states,
    load_bloatware_catalog,
    remove_selected_bloat,
    scan_installed_bloat,
    toggle_edge_bloat,
    toggle_onedrive,
    toggle_widgets_and_chat,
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


class DebloatTab(ScrollableFrame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._ai_rows: dict[str, TweakRow] = {}
        self._clutter_rows: dict[str, TweakRow] = {}
        self._bloat_vars: dict[str, tk.BooleanVar] = {}
        self._bloat_badges: dict[str, tk.Label] = {}
        self._build()
        bus.subscribe("state_changed", lambda t: self.refresh_states() if t in ("debloat", "ai", "win7") else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._on_pro(), owner=self)
        self.refresh_states()

    def _build(self) -> None:
        make_section_banner(
            self.inner, self.ctx, "debloat",
            "Section 3 — Bloatware, AI, Copilot & Recall Remover",
            "Clean Pre-Installed Junk Safely (Store, Calculator & Gaming Services Protected) + 100% Reversible AI Controls",
        )

        # Card 1: Complete Windows AI, Copilot & Recall Remover
        c1 = make_card(self.inner, "Windows AI, Copilot & Recall Remover (100% Reversible)", "Turn off every Windows AI screen-capture and assistant feature in 1 click, or toggle them individually.")
        top = FlowRow(c1)
        top.pack(fill="x", pady=(0, px(8)))
        top.add(ObsidianButton(top, "Disable All AI", lambda: self._confirm("Disable ALL Windows AI", remove_all_windows_ai), self.ctx.images, variant="primary", size="md"))
        top.add(ObsidianButton(top, "Restore AI Defaults", lambda: self._confirm("Restore Windows AI Defaults", restore_all_windows_ai), self.ctx.images, variant="steel", size="md"))

        self._ai_rows["recall_blocked"] = TweakRow(c1, self.ctx, "Block & Remove Windows Recall", "Stops Windows from taking continuous background AI screenshots of your screen.", "DISM /Disable-Feature:Recall + DisableAIDataAnalysis=1", lambda: self._confirm("Block Recall", lambda: toggle_recall(True)), lambda: self._confirm("Restore Recall", lambda: toggle_recall(False)), "BLOCKED", "DEFAULT")
        self._ai_rows["copilot_blocked"] = TweakRow(c1, self.ctx, "Remove Windows Copilot", "Removes Copilot AppX, hides the taskbar button, and locks it off via Group Policy.", "TurnOffWindowsCopilot=1 + Remove-AppxPackage Microsoft.Copilot", lambda: self._confirm("Remove Copilot", lambda: toggle_copilot(True)), lambda: self._confirm("Restore Copilot", lambda: toggle_copilot(False)), "BLOCKED", "DEFAULT")
        self._ai_rows["click_to_do_blocked"] = TweakRow(c1, self.ctx, "Disable Click to Do AI Overlay", "Turns off AI screen-analysis shortcuts on Windows 11 24H2/25H2+.", "WindowsAI\\DisableClickToDo=1", lambda: self._confirm("Disable Click to Do", lambda: toggle_click_to_do(True)), lambda: self._confirm("Restore Click to Do", lambda: toggle_click_to_do(False)), "BLOCKED", "DEFAULT")
        self._ai_rows["app_ai_blocked"] = TweakRow(c1, self.ctx, "Turn Off Notepad, Paint & Edge AI", "Removes built-in AI rewrite, Cocreator, and Edge Copilot page-reading sidebars.", "WindowsNotepad/Paint/Edge AI Policies", lambda: self._confirm("Disable App AI", lambda: toggle_app_ai_features(True)), lambda: self._confirm("Restore App AI", lambda: toggle_app_ai_features(False)), "BLOCKED", "DEFAULT")
        self._ai_rows["input_insights_blocked"] = TweakRow(c1, self.ctx, "Disable Typing & Ink AI Insights", "Stops Windows from collecting typing & handwriting patterns.", "InputPersonalization\\RestrictImplicitTextCollection=1", lambda: self._confirm("Disable Input Insights", lambda: toggle_input_insights(True)), lambda: self._confirm("Restore Input Insights", lambda: toggle_input_insights(False)), "BLOCKED", "DEFAULT")

        # Card 2: OneDrive, Widgets & Edge Cleanup
        c2 = make_card(self.inner, "OneDrive, Taskbar Widgets & Edge Clutter Cleanup", "Reversible Group Policy & taskbar cleanup.")
        self._clutter_rows["widgets_off"] = TweakRow(c2, self.ctx, "Disable Taskbar Widgets, MSN News & Chat", "Removes the weather/news popup board and consumer Chat button from your taskbar.", "Policies\\Microsoft\\Dsh\\AllowNewsAndInterests=0", lambda: self._confirm("Disable Widgets", lambda: toggle_widgets_and_chat(True)), lambda: self._confirm("Restore Widgets", lambda: toggle_widgets_and_chat(False)), "CLEANED", "DEFAULT")
        self._clutter_rows["edge_clean"] = TweakRow(c2, self.ctx, "Clean Edge Startup Boost & Sidebar Bloat", "Stops Edge from pre-loading in the background at boot and hides its cluttered sidebar.", "Policies\\Microsoft\\Edge\\StartupBoostEnabled=0", lambda: self._confirm("Clean Edge Bloat", lambda: toggle_edge_bloat(True)), lambda: self._confirm("Restore Edge Defaults", lambda: toggle_edge_bloat(False)), "CLEANED", "DEFAULT")
        self._clutter_rows["onedrive_disabled"] = TweakRow(c2, self.ctx, "Disable & Uninstall OneDrive", "Stops OneDrive sync nagging and cleanly uninstalls the OneDrive app (your cloud files stay safe online).", "OneDrive\\DisableFileSyncNGSC=1 + OneDriveSetup /uninstall", lambda: self._confirm("Disable & Uninstall OneDrive", lambda: toggle_onedrive(True, True)), lambda: self._confirm("Re-enable OneDrive Policy", lambda: toggle_onedrive(False, False)), "REMOVED", "ACTIVE")

        # Card 3: Smart AppX / UWP Bloatware Scanner
        c3 = make_card(self.inner, "Smart Pre-Installed AppX Bloatware Scanner", "Protected automatically: Microsoft Store, Calculator, Snipping Tool, Audio/GPU Panels & Gaming Services.")
        bbar = FlowRow(c3)
        bbar.pack(fill="x", pady=(0, px(8)))
        bbar.add(ObsidianButton(bbar, "Scan Bloatware", self._scan_bloat, self.ctx.images, variant="cyan", size="md"))
        bbar.add(ObsidianButton(bbar, "Safe Preset", self._select_safe_preset, self.ctx.images, variant="steel", size="md"))
        bbar.add(ObsidianButton(bbar, "Remove Checked", self._remove_checked, self.ctx.images, variant="primary", size="md"))

        self.bloat_pbar = ttk.Progressbar(c3, style="Obsidian.Horizontal.TProgressbar", maximum=100)
        self.bloat_pbar.pack(fill="x", pady=(0, px(4)))
        self.bloat_status = AutoWrapLabel(c3, text="Ready — Click 'Scan Bloatware' to see which apps are currently on this PC.", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.bloat_status.pack(fill="x", pady=(0, px(6)))

        cat = load_bloatware_catalog()
        grid = tk.Frame(c3, bg=COLORS["card"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="bloat")
        grid.columnconfigure(1, weight=1, uniform="bloat")
        for idx, pkg in enumerate(cat["packages"]):
            var = tk.BooleanVar(value=bool(pkg.get("default_checked", False)))
            self._bloat_vars[pkg["id"]] = var
            row = tk.Frame(grid, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            row.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=3)
            badge = tk.Label(row, text="Not Scanned", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"])
            badge.pack(side="right", padx=px(8))
            tk.Checkbutton(row, text=pkg["name"], variable=var, bg=COLORS["card_alt"], fg=COLORS["text"], selectcolor=COLORS["input_bg"], activebackground=COLORS["card_alt"], activeforeground=COLORS["cyan"], font=FONTS["small_b"], anchor="w").pack(side="left", fill="x", expand=True, padx=px(6), pady=px(4))
            self._bloat_badges[pkg["id"]] = badge

    def _confirm(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Change", f"Apply '{title}' now?"):
            return
        self.ctx.run_bg(title, fn, on_done=lambda res: (self.refresh_states(), self.ctx.info(title, res[1])))

    def _scan_bloat(self) -> None:
        self.bloat_status.configure(text="Scanning installed AppX packages...")

        def _done(found: set[str]) -> None:
            for pid, lbl in self._bloat_badges.items():
                if pid in found:
                    lbl.configure(text="INSTALLED", fg=COLORS["warn"])
                else:
                    lbl.configure(text="Clean", fg=COLORS["ok"])
            self.bloat_status.configure(text=f"Found {len(found)} removable bloatware package(s) currently installed.")

        self.ctx.run_bg("Scan Bloatware", scan_installed_bloat, on_done=_done)

    def _select_safe_preset(self) -> None:
        cat = load_bloatware_catalog()
        cnt = 0
        for pkg in cat["packages"]:
            chk = bool(pkg.get("default_checked", False))
            self._bloat_vars[pkg["id"]].set(chk)
            if chk:
                cnt += 1
        msg = f"Safe Preset applied: {cnt} safe bloatware app(s) checked (Store, Calculator & Gaming Services protected)."
        self.bloat_status.configure(text=msg, fg=COLORS["cyan"])
        self.ctx.set_status(msg)

    def _remove_checked(self) -> None:
        ids = [pid for pid, v in self._bloat_vars.items() if v.get()]
        if not ids:
            self.ctx.warn("Nothing Selected", "Check at least one app to remove.")
            return
        if not self.ctx.confirm("Remove Bloatware", f"Remove {len(ids)} selected pre-installed app(s)? Core Windows apps stay protected."):
            return
        self.bloat_pbar["value"] = 0

        def _task():
            return remove_selected_bloat(ids, on_progress=lambda p, m: self.ctx.root.after(0, lambda pv=p, mv=m: (self.bloat_pbar.configure(value=pv), self.bloat_status.configure(text=mv))))

        self.ctx.run_bg("Remove Selected Bloatware", _task, on_done=lambda res: (self._scan_bloat(), self.ctx.info("Debloat Complete", res[1])))

    def refresh_states(self) -> None:
        ai_st = get_ai_states()
        for k, row in self._ai_rows.items():
            row.set_state(bool(ai_st.get(k, False)))
        cl_st = get_clutter_states()
        for k, row in self._clutter_rows.items():
            row.set_state(bool(cl_st.get(k, False)))

    def _on_pro(self) -> None:
        for r in list(self._ai_rows.values()) + list(self._clutter_rows.values()):
            r.update_pro_visibility()

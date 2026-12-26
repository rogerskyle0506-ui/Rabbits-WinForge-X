"""Section 8: Deep Repair Suite, Chunked Error Translator & Lazy 4-Layer Emergency Rescue Kit."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any

from src.core.event_bus import bus
from src.core.user_context import get_active_user_context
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
from src.engines.rescue_engine import (
    add_boot_menu_rescue_entry,
    check_winre_status,
    create_emergency_rescue_usb,
    enable_winre,
    get_rescue_readiness,
    list_removable_usb_drives,
    remove_boot_menu_rescue_entry,
    set_crash_watchdog,
    stamp_known_good_build,
    write_local_rescue_kit,
)
from src.ui.theme import (
    AppContext,
    AutoWrapLabel,
    COLORS,
    FONTS,
    FlowRow,
    ObsidianButton,
    ScrollableFrame,
    make_card,
    make_section_banner,
    px,
)


class RepairTab(tk.Frame):
    """Section 8 with lazy Rescue Kit, chunked Error Translator, and 150ms debounced search."""

    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._err_query = tk.StringVar(value="")
        self._err_job: str | None = None
        self._err_token = 0
        self._usb_var = tk.StringVar(value="")
        self._usb_map: dict[str, str] = {}
        self._rescue_built = False
        self.rescue_scroller: ScrollableFrame | None = None
        self._build()
        bus.subscribe("state_changed", lambda t: self._refresh_rescue_status() if t == "rescue" else None, owner=self)
        bus.subscribe("pro_mode_changed", lambda _: self._render_errors(), owner=self)

    def _build(self) -> None:
        sub_bar = tk.Frame(self, bg=COLORS["sidebar"], highlightbackground=COLORS["border"], highlightthickness=1)
        sub_bar.pack(fill="x", side="top")
        s_flow = FlowRow(sub_bar, bg=COLORS["sidebar"])
        s_flow.pack(fill="x", padx=px(12), pady=px(6))
        s_flow.add(ObsidianButton(s_flow, "Repair & Errors", lambda: self._switch("repair"), self.ctx.images, variant="cyan", size="md"))
        s_flow.add(ObsidianButton(s_flow, "Emergency Rescue Kit", lambda: self._switch("rescue"), self.ctx.images, variant="primary", size="md"))

        self.host = tk.Frame(self, bg=COLORS["bg"])
        self.host.pack(fill="both", expand=True)

        self.repair_scroller = ScrollableFrame(self.host)
        self._build_repair_view(self.repair_scroller.inner)

        self._switch("repair")

    def _switch(self, mode: str) -> None:
        if mode == "repair":
            if self.rescue_scroller is not None:
                self.rescue_scroller.pack_forget()
            self.repair_scroller.pack(fill="both", expand=True)
            self.ctx.set_status("Viewing: Deep Repair Suite & Plain-English Error Translator")
        else:
            self.repair_scroller.pack_forget()
            if not self._rescue_built:
                self.rescue_scroller = ScrollableFrame(self.host)
                self._build_rescue_view(self.rescue_scroller.inner)
                self._rescue_built = True
            assert self.rescue_scroller is not None
            self.rescue_scroller.pack(fill="both", expand=True)
            self._refresh_rescue_status()
            self._scan_usbs()
            self.ctx.set_status("Viewing: 4-Layer Emergency Rescue Kit (USB, Boot Menu & Watchdog)")

    def _build_repair_view(self, inner: tk.Frame) -> None:
        make_section_banner(
            inner, self.ctx, "repair",
            "Section 8 — Deep Repair Suite & Plain-English Error Translator",
            "1-Click Streamed DISM, SFC, Store/WinGet, Icon Cache & Disk Repairs + 40+ Offline Error & BSOD Solutions",
        )

        c1 = make_card(inner, "1-Click Deep System Repairs (Live Output)", "All repairs run safely in the background with live progress — zero frozen windows.")
        r_flow = FlowRow(c1)
        r_flow.pack(fill="x", pady=(0, px(8)))
        r_flow.add(ObsidianButton(r_flow, "DISM /RestoreHealth", self._dism, self.ctx.images, variant="primary", size="md"))
        r_flow.add(ObsidianButton(r_flow, "SFC /scannow", self._sfc, self.ctx.images, variant="primary", size="md"))
        r_flow.add(ObsidianButton(r_flow, "Component Cleanup", self._cleanup, self.ctx.images, variant="cyan", size="md"))
        r_flow.add(ObsidianButton(r_flow, "Check Disk (/scan)", self._chkdsk, self.ctx.images, variant="steel", size="md"))
        r_flow.add(ObsidianButton(r_flow, "Rebuild Icons", lambda: self._simple("Rebuild Icon Cache & Explorer", rebuild_icon_cache_and_explorer), self.ctx.images, variant="cyan", size="sm"))
        r_flow.add(ObsidianButton(r_flow, "Repair Store & WinGet", lambda: self._simple("Repair Store & WinGet", repair_store_and_winget), self.ctx.images, variant="cyan", size="sm"))
        r_flow.add(ObsidianButton(r_flow, "Reset Spooler", lambda: self._simple("Reset Print Spooler", lambda on_line=None: reset_spooler_audio_search("spooler", on_line)), self.ctx.images, variant="steel", size="sm"))
        r_flow.add(ObsidianButton(r_flow, "Reset Audio", lambda: self._simple("Reset Windows Audio", lambda on_line=None: reset_spooler_audio_search("audio", on_line)), self.ctx.images, variant="steel", size="sm"))
        r_flow.add(ObsidianButton(r_flow, "Reset Search", lambda: self._simple("Reset Search Service", lambda on_line=None: reset_spooler_audio_search("search", on_line)), self.ctx.images, variant="steel", size="sm"))
        r_flow.add(ObsidianButton(r_flow, "Battery Report", self._battery, self.ctx.images, variant="steel", size="sm"))

        self.rep_pbar = ttk.Progressbar(c1, style="Obsidian.Horizontal.TProgressbar", maximum=100)
        self.rep_pbar.pack(fill="x", pady=(0, px(6)))
        self.rep_log = tk.Text(c1, bg=COLORS["input_bg"], fg=COLORS["text"], font=FONTS["mono"], height=9, bd=0, highlightthickness=1, highlightbackground=COLORS["border"], wrap="word")
        self.rep_log.pack(fill="x")
        self._append("Repair console ready. Click any repair button above.")

        c2 = make_card(inner, "Plain-English Windows Error & BSOD Code Translator (Offline)", "Type any error code (like 0x80070002, 0xC000007B, VIDEO_TDR_FAILURE, or WHEA) for an instant plain-English fix.")
        sbar = tk.Frame(c2, bg=COLORS["card"])
        sbar.pack(fill="x", pady=(0, px(8)))
        tk.Label(sbar, text="Error / BSOD Code:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, px(8)))
        ent = tk.Entry(sbar, textvariable=self._err_query, bg=COLORS["input_bg"], fg=COLORS["cyan"], insertbackground=COLORS["cyan"], font=FONTS["body_b"], width=32, bd=0, highlightthickness=1, highlightbackground=COLORS["border"])
        ent.pack(side="left", ipady=px(5), padx=(0, px(10)))
        self._err_query.trace_add("write", self._on_err_search)
        self.err_count = tk.Label(sbar, text="", font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"])
        self.err_count.pack(side="left")

        self.err_list = tk.Frame(c2, bg=COLORS["card"])
        self.err_list.pack(fill="x")
        self._render_errors()

    def _on_err_search(self, *_args: Any) -> None:
        if self._err_job is not None:
            self.after_cancel(self._err_job)
        self._err_job = self.after(150, self._render_errors)

    def _build_rescue_view(self, inner: tk.Frame) -> None:
        make_section_banner(
            inner, self.ctx, "repair",
            "4-Layer 'Zero-Brick' Emergency Rescue Kit",
            "Rescue Your PC Even If Windows Won't Boot: Offline Rescue USB, Boot Menu Safe Boot & Auto-Healing Crash Watchdog",
        )

        uctx = get_active_user_context()
        u_msg = (
            f"Win11 Administrator Protection Aware: Targeting real user '{uctx.username}' ({uctx.profile_dir})"
            if uctx.is_shadow_admin
            else f"Active User Profile: '{uctx.username}' ({uctx.profile_dir}) — Direct HKCU & Downloads routing active."
        )
        c_stat = make_card(inner, "Live 4-Layer Safety Readiness", u_msg)
        prow = FlowRow(c_stat)
        prow.pack(fill="x", pady=(0, px(6)))
        self.p_watch = tk.Label(prow, text="LAYER 1 WATCHDOG: ...", font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["muted"], padx=px(8), pady=px(4))
        prow.add(self.p_watch)
        self.p_boot = tk.Label(prow, text="LAYER 2 BOOT MENU: ...", font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["muted"], padx=px(8), pady=px(4))
        prow.add(self.p_boot)
        self.p_local = tk.Label(prow, text="LAYER 3 LOCAL RESCUE: ...", font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["muted"], padx=px(8), pady=px(4))
        prow.add(self.p_local)
        self.p_build = tk.Label(prow, text="BUILD SHIELD: ...", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card_alt"], padx=px(8), pady=px(4))
        prow.add(self.p_build)

        self.conflict_banner = AutoWrapLabel(c_stat, text="", font=FONTS["small_b"], fg=COLORS["ok"], bg=COLORS["card"])
        self.conflict_banner.pack(fill="x")

        c_usb = make_card(inner, "Layer 3 — Create Offline Emergency Rescue USB (Works Even If Windows Won't Boot!)", "Writes WinForgeX-Rescue.cmd + RESCUE_INSTRUCTIONS.txt + your latest Backups onto any USB stick (and a local copy at C:\\WinForgeX_Rescue.cmd). Run from WinRE or any Windows Install USB Command Prompt to rescue your PC in 15 seconds!")
        u_pick = tk.Frame(c_usb, bg=COLORS["card"])
        u_pick.pack(fill="x", pady=(0, px(8)))
        tk.Label(u_pick, text="USB Drive:", font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["card"]).pack(side="left", padx=(0, px(8)))
        self.usb_combo = ttk.Combobox(u_pick, textvariable=self._usb_var, state="readonly", width=40)
        self.usb_combo.pack(side="left", padx=(0, px(8)))

        u_btns = FlowRow(c_usb)
        u_btns.pack(fill="x")
        u_btns.add(ObsidianButton(u_btns, "Create Rescue USB", self._make_usb, self.ctx.images, variant="primary", size="md"))
        u_btns.add(ObsidianButton(u_btns, "Refresh USBs", self._scan_usbs, self.ctx.images, variant="steel", size="sm"))
        u_btns.add(ObsidianButton(u_btns, "Pick Folder Manually", self._pick_usb_folder, self.ctx.images, variant="cyan", size="md"))
        u_btns.add(ObsidianButton(u_btns, "Save Local Rescue Script", self._write_local_rescue, self.ctx.images, variant="steel", size="md"))

        c_boot = make_card(inner, "Layer 2 — Built-In Startup Safe Boot Menu & WinRE Health (No USB Needed)", "Adds a 'Rabbit's WinForge X - Safe Boot Recovery' option directly to your Windows Boot Menu so you can jump straight into Safe Mode on startup.")
        brow = FlowRow(c_boot)
        brow.pack(fill="x", pady=(0, px(8)))
        brow.add(ObsidianButton(brow, "Add Safe Boot Menu", self._add_boot, self.ctx.images, variant="cyan", size="md"))
        brow.add(ObsidianButton(brow, "Remove Boot Entry", self._rm_boot, self.ctx.images, variant="steel", size="md"))
        brow.add(ObsidianButton(brow, "Check WinRE", self._check_winre, self.ctx.images, variant="steel", size="sm"))
        brow.add(ObsidianButton(brow, "Enable WinRE", self._enable_winre, self.ctx.images, variant="steel", size="sm"))
        self.winre_lbl = AutoWrapLabel(c_boot, text="Click 'Check WinRE' to confirm Windows Recovery Environment is enabled.", font=FONTS["mono"], fg=COLORS["muted"], bg=COLORS["card"])
        self.winre_lbl.pack(fill="x")

        c_wd = make_card(inner, "Layer 1 — Live Explorer Crash Watchdog & Patch-Tuesday Build-Fingerprint Shield", "Automatically pauses desktop UI hooks if Explorer crashes twice within 30s at login OR if Windows Update changes your OS build number.")
        wrow = FlowRow(c_wd)
        wrow.pack(fill="x")
        wrow.add(ObsidianButton(wrow, "Arm Watchdog Shield", self._arm_wd, self.ctx.images, variant="primary", size="md"))
        wrow.add(ObsidianButton(wrow, "Disarm Watchdog", self._disarm_wd, self.ctx.images, variant="steel", size="md"))
        wrow.add(ObsidianButton(wrow, "Stamp Build Safe", self._stamp_build, self.ctx.images, variant="cyan", size="md"))

    def _refresh_rescue_status(self) -> None:
        if not self._rescue_built:
            return
        rd = get_rescue_readiness()
        self.p_watch.configure(text="LAYER 1 WATCHDOG: ARMED" if rd["watchdog_armed"] else "LAYER 1 WATCHDOG: OFF", bg=COLORS["ok"] if rd["watchdog_armed"] else COLORS["warn"], fg="#06120B")
        self.p_boot.configure(text="LAYER 2 BOOT MENU: READY" if rd["boot_menu_added"] else "LAYER 2 BOOT MENU: NOT SET", bg=COLORS["ok"] if rd["boot_menu_added"] else COLORS["border"], fg="#06120B" if rd["boot_menu_added"] else COLORS["muted"])
        self.p_local.configure(text="LAYER 3 LOCAL RESCUE: READY" if rd["local_rescue_ready"] else "LAYER 3 LOCAL RESCUE: NOT SAVED", bg=COLORS["ok"] if rd["local_rescue_ready"] else COLORS["warn"], fg="#06120B")
        self.p_build.configure(text=f"BUILD SHIELD: {rd['known_good_build']}")
        self.conflict_banner.configure(text=rd["conflict_msg"], fg=COLORS["err"] if rd["has_conflict"] else COLORS["ok"])

    def _scan_usbs(self) -> None:
        def _done(drives: list[tuple[str, str]]) -> None:
            if not self._rescue_built or not self.usb_combo.winfo_exists():
                return
            self._usb_map = {desc: root for root, desc in drives}
            vals = list(self._usb_map.keys())
            self.usb_combo["values"] = vals
            if vals:
                self._usb_var.set(vals[0])
            else:
                self._usb_var.set("No removable USB stick detected (plug one in or pick folder)")

        self.ctx.run_bg("Scan USB Drives", list_removable_usb_drives, on_done=_done)

    def _make_usb(self) -> None:
        label = self._usb_var.get()
        root = self._usb_map.get(label)
        if not root:
            self.ctx.warn("No USB Selected", "Plug in a USB flash drive and click 'Refresh USBs', or click 'Pick Folder Manually'.")
            return
        if not self.ctx.confirm("Create Emergency Rescue USB", f"Write WinForgeX-Rescue.cmd, RESCUE_INSTRUCTIONS.txt, and a copy of your backups onto:\n{label}\n\n(No existing files on your USB will be deleted.)"):
            return
        self.ctx.run_bg("Create Rescue USB", lambda: create_emergency_rescue_usb(Path(root)), on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Emergency Rescue USB", res[1]) if res[0] else self.ctx.warn("Rescue USB Error", res[1])))

    def _pick_usb_folder(self) -> None:
        chosen = filedialog.askdirectory(title="Select USB Drive or Folder for WinForge X Rescue Kit")
        if chosen:
            self.ctx.run_bg("Create Rescue Kit", lambda: create_emergency_rescue_usb(Path(chosen)), on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Emergency Rescue Kit", res[1])))

    def _write_local_rescue(self) -> None:
        self.ctx.run_bg("Write Local Rescue Script", write_local_rescue_kit, on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Local Rescue Script Ready", f"Saved offline rescue script cleanly to:\n{res[1]}")))

    def _add_boot(self) -> None:
        if not self.ctx.confirm("Add Boot Menu Recovery", "Add 'Rabbit's WinForge X - Safe Boot Recovery' to your Windows Startup Boot Menu (6-second choice at startup)?"):
            return
        self.ctx.run_bg("Add Safe Boot Entry", add_boot_menu_rescue_entry, on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Boot Menu Recovery", res[1]) if res[0] else self.ctx.warn("Boot Menu Notice", res[1])))

    def _rm_boot(self) -> None:
        if not self.ctx.confirm("Remove Boot Menu Entry", "Remove the WinForge X Safe Boot Recovery entry from your Windows Boot Menu?"):
            return
        self.ctx.run_bg("Remove Safe Boot Entry", remove_boot_menu_rescue_entry, on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Boot Menu Recovery", res[1])))

    def _check_winre(self) -> None:
        self.ctx.run_bg("Check WinRE Status", check_winre_status, on_done=lambda res: self.winre_lbl.configure(text=res[1], fg=COLORS["ok"] if res[0] else COLORS["warn"]))

    def _enable_winre(self) -> None:
        self.ctx.run_bg("Enable WinRE", enable_winre, on_done=lambda res: (self._check_winre(), self.ctx.info("WinRE", res[1])))

    def _arm_wd(self) -> None:
        self.ctx.run_bg("Arm Crash Watchdog", lambda: set_crash_watchdog(True, self.ctx.profile), on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Crash Watchdog", res[1])))

    def _disarm_wd(self) -> None:
        self.ctx.run_bg("Disarm Crash Watchdog", lambda: set_crash_watchdog(False), on_done=lambda res: (self._refresh_rescue_status(), self.ctx.info("Crash Watchdog", res[1])))

    def _stamp_build(self) -> None:
        self.ctx.run_bg("Stamp Build Fingerprint", lambda: stamp_known_good_build(self.ctx.profile), on_done=lambda fp: (self._refresh_rescue_status(), self.ctx.info("Build-Fingerprint Shield", f"Stamped current build ({fp}) as known-good!")))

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
        if not self.ctx.confirm("Check Disk", "Run online Check Disk (chkdsk /scan) now?"):
            return
        self._append("=== Starting chkdsk /scan ===")
        self.ctx.run_bg("chkdsk /scan", lambda: run_chkdsk_scan(on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self._append(t))), on_done=lambda res: self.ctx.info("Check Disk", res[1]))

    def _simple(self, title: str, fn) -> None:
        if not self.ctx.confirm("Confirm Repair", f"Run '{title}' now?"):
            return
        self._append(f"=== Starting {title} ===")
        self.ctx.run_bg(title, lambda: fn(on_line=lambda ln: self.ctx.root.after(0, lambda t=ln: self._append(t))), on_done=lambda res: (self._append(res[1]), self.ctx.info(title, res[1])))

    def _battery(self) -> None:
        self.ctx.run_bg("Battery Health Report", generate_battery_report, on_done=lambda res: self.ctx.info("Battery Health Report", res[1]))

    def _render_errors(self) -> None:
        self._err_job = None
        self._err_token += 1
        token = self._err_token
        for w in self.err_list.winfo_children():
            w.destroy()
        matches = search_errors(self._err_query.get())[:25]
        self.err_count.configure(text=f"{len(matches)} matching error(s)")
        self._render_error_chunk(matches, 0, token, self.ctx.pro_mode.get())

    def _render_error_chunk(self, matches: list[dict[str, Any]], start: int, token: int, show_tech: bool) -> None:
        if token != self._err_token or not self.err_list.winfo_exists():
            return
        end = min(start + 8, len(matches))
        for idx in range(start, end):
            item = matches[idx]
            card = tk.Frame(self.err_list, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
            card.pack(fill="x", pady=4)
            top = tk.Frame(card, bg=COLORS["card_alt"])
            top.pack(fill="x", padx=px(10), pady=(px(7), 2))
            tk.Label(top, text=item["code"], font=FONTS["mono"], fg=COLORS["bg"], bg=COLORS["crimson"], padx=6, pady=1).pack(side="left", padx=(0, 8))
            tk.Label(top, text=f"[{item['category']}]", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["card_alt"]).pack(side="right")
            AutoWrapLabel(top, text=item["name"], font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(side="left", fill="x", expand=True)
            AutoWrapLabel(card, text="What it means: " + item["plain"], font=FONTS["small"], fg=COLORS["text"], bg=COLORS["card_alt"], padx=px(10)).pack(fill="x", pady=1)
            AutoWrapLabel(card, text="How to fix it: " + item["fix"], font=FONTS["small_b"], fg=COLORS["ok"], bg=COLORS["card_alt"], padx=px(10)).pack(fill="x", pady=(1, px(6) if not show_tech else 2))
            if show_tech:
                AutoWrapLabel(card, text="Pro / Tech: " + item["tech"], font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], padx=px(10)).pack(fill="x", pady=(0, px(6)))
        if end < len(matches):
            self.after(8, lambda: self._render_error_chunk(matches, end, token, show_tech))

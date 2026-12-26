"""2-Step Guided Setup Screen with untouched 16:9 HD Studio Artwork & Responsive Wings."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from src import APP_EDITION, APP_VERSION
from src.core.backup_manager import create_safety_backup, install_to_pc, mark_setup_completed
from src.core.paths import INSTALL_DIR
from src.ui.theme import AppContext, AutoWrapLabel, COLORS, FONTS, ObsidianButton, px


class SetupView(tk.Frame):
    def __init__(self, parent: tk.Misc, ctx: AppContext, on_enter_main: Callable[[], None]) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self.on_enter_main = on_enter_main
        self._build()

    def _build(self) -> None:
        # Full-bleed untouched 16:9 HD hero artwork centered cleanly with ZERO dark overlay or wash
        hero_img = self.ctx.images.get_cached("hero_setup.png")
        if hero_img is not None:
            hero_lbl = tk.Label(self, image=hero_img, bg=COLORS["bg"], bd=0)
            hero_lbl.place(relx=0.5, rely=0.5, anchor="center")

        wing_w = px(332)

        # LEFT DARK WING — Responsive height (relheight=0.90) so Step 1, Step 2 & Portable NEVER clip!
        left_wing = tk.Frame(self, bg=COLORS["bg"], highlightbackground=COLORS["border"], highlightthickness=1)
        left_wing.place(x=px(20), rely=0.5, anchor="w", width=wing_w, relheight=0.90)

        tk.Label(left_wing, text=f"{APP_EDITION.upper()}  •  v{APP_VERSION}", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w", padx=px(16), pady=(px(14), 2))
        tk.Label(
            left_wing,
            text="Rabbit's WinForge X\n(Obsidian Edition)",
            font=FONTS["hero"],
            fg=COLORS["text"],
            bg=COLORS["bg"],
            justify="left",
        ).pack(anchor="w", padx=px(16), pady=(0, px(6)))
        AutoWrapLabel(
            left_wing,
            text="Follow these 2 quick steps to protect your PC and install cleanly to Program Files.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["bg"],
        ).pack(fill="x", padx=px(16), pady=(0, px(12)))

        # Step 1 Card
        s1 = tk.Frame(left_wing, bg=COLORS["card"], highlightbackground=COLORS["crimson"], highlightthickness=1)
        s1.pack(fill="x", padx=px(14), pady=(0, px(10)))
        tk.Label(s1, text="STEP 1 — CREATE SAFETY BACKUP", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["card"]).pack(anchor="w", padx=px(12), pady=(px(10), 2))
        AutoWrapLabel(
            s1,
            text="Creates a Windows System Restore Point (turns on C: protection if off) + saves a local JSON undo snapshot.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
        ).pack(fill="x", padx=px(12), pady=(0, px(8)))
        self.btn_step1 = ObsidianButton(s1, "1. Create Safety Backup", self._run_step1, self.ctx.images, variant="primary", size="md", min_width_px=258)
        self.btn_step1.pack(padx=px(10), pady=(0, px(10)))

        # Step 2 Card
        s2 = tk.Frame(left_wing, bg=COLORS["card"], highlightbackground=COLORS["cyan"], highlightthickness=1)
        s2.pack(fill="x", padx=px(14), pady=(0, px(10)))
        tk.Label(s2, text="STEP 2 — INSTALL TO PC & OPEN", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card"]).pack(anchor="w", padx=px(12), pady=(px(10), 2))
        AutoWrapLabel(
            s2,
            text=f"Copies utility + custom icon to {INSTALL_DIR}, adds Desktop, Start Menu & Send To shortcuts, then opens Main App.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
        ).pack(fill="x", padx=px(12), pady=(0, px(8)))
        self.btn_step2 = ObsidianButton(s2, "2. Install & Open WinForge X", self._run_step2, self.ctx.images, variant="cyan", size="md", min_width_px=258)
        self.btn_step2.pack(padx=px(10), pady=(0, px(10)))

        # Portable quick-open button pinned neatly at bottom of left wing
        skip_btn = ObsidianButton(left_wing, "Open Portable Mode", self._skip_to_main, self.ctx.images, variant="steel", size="md", min_width_px=258)
        skip_btn.pack(side="bottom", pady=(px(4), px(14)))

        # RIGHT DARK WING — Plain-English Highlights + Live Setup Status Log
        right_wing = tk.Frame(self, bg=COLORS["bg"], highlightbackground=COLORS["border"], highlightthickness=1)
        right_wing.place(relx=1.0, x=-px(20), rely=0.5, anchor="e", width=wing_w, relheight=0.90)

        tk.Label(right_wing, text="WHAT'S INSIDE (WIN 10 / 11 / 12)", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["bg"]).pack(anchor="w", padx=px(14), pady=(px(14), px(6)))
        highlights = [
            "• 20-Point PC Health & Update Control Center",
            "• License Diagnostics + Modular Script Launcher",
            "• 1-Click Bloatware, Copilot & Recall Remover",
            "• Extreme Speed, SSD TRIM & Fast Encrypted DNS",
            "• Gaming Center, Launchers & Console/PC Mod Hub",
            "• Privacy Vault, Defender & Hosts Blocker",
            "• Windows 7 Mode, Safe Gadgets & 60+ App Store",
            "• DISM/SFC Repair + 4-Layer Rescue USB Kit",
        ]
        for h in highlights:
            AutoWrapLabel(right_wing, text=h, font=FONTS["small"], fg=COLORS["text"], bg=COLORS["bg"]).pack(fill="x", padx=px(14), pady=2)

        tk.Label(right_wing, text="LIVE SETUP STATUS", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w", padx=px(14), pady=(px(14), px(4)))
        self.log_box = tk.Text(
            right_wing,
            bg=COLORS["input_bg"],
            fg=COLORS["text"],
            font=FONTS["mono"],
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            wrap="word",
        )
        self.log_box.pack(fill="both", expand=True, padx=px(14), pady=(0, px(14)))
        self._append_log("Ready. Detected: " + self.ctx.profile.summary_line)
        self._append_log("Recommended: Click Step 1 to create a Safety Backup first.")

    def _append_log(self, line: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"> {line}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _run_step1(self) -> None:
        self.btn_step1.set_enabled(False)
        self._append_log("Starting Step 1: Safety Backup...")

        def _task() -> tuple[bool, str]:
            return create_safety_backup(on_status=lambda m: self.ctx.root.after(0, lambda msg=m: self._append_log(msg)))

        def _done(res: tuple[bool, str]) -> None:
            ok, msg = res
            self.btn_step1.set_enabled(True)
            self._append_log("DONE: " + msg.replace("\n", " "))
            if ok:
                self.ctx.info("Safety Backup Created", msg)
            else:
                self.ctx.warn("Safety Backup Notice", msg)

        self.ctx.run_bg("Create Safety Backup", _task, on_done=_done)

    def _run_step2(self) -> None:
        self.btn_step2.set_enabled(False)
        self._append_log("Starting Step 2: Installing to Program Files & creating shortcuts...")

        def _task() -> tuple[bool, str]:
            return install_to_pc(on_status=lambda m: self.ctx.root.after(0, lambda msg=m: self._append_log(msg)))

        def _done(res: tuple[bool, str]) -> None:
            ok, msg = res
            self.btn_step2.set_enabled(True)
            self._append_log("DONE: " + msg)
            if ok:
                self.on_enter_main()
            else:
                self.ctx.warn("Install Notice", msg)

        self.ctx.run_bg("Install to PC", _task, on_done=_done)

    def _skip_to_main(self) -> None:
        mark_setup_completed()
        self.on_enter_main()

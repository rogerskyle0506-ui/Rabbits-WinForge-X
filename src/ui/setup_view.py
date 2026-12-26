"""2-Step Guided Setup Screen with full-bleed untouched 16:9 HD Studio Artwork."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from src.core.backup_manager import create_safety_backup, install_to_pc, mark_setup_completed
from src.core.paths import INSTALL_DIR
from src.ui.theme import AppContext, COLORS, FONTS, ObsidianButton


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

        # LEFT DARK WING — 2-Step Guided Setup Controls (flanks left edge cleanly, center stage 100% open)
        left_wing = tk.Frame(self, bg=COLORS["bg"], highlightbackground=COLORS["border"], highlightthickness=1, width=340)
        left_wing.place(x=24, rely=0.5, anchor="w", width=340, height=580)
        left_wing.pack_propagate(False)

        tk.Label(left_wing, text="OBSIDIAN EDITION  •  v1.0", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w", padx=18, pady=(18, 2))
        tk.Label(
            left_wing,
            text="Rabbit's WinForge X\n(Obsidian Edition)",
            font=FONTS["hero"],
            fg=COLORS["text"],
            bg=COLORS["bg"],
            justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 8))
        tk.Label(
            left_wing,
            text="Follow these 2 quick steps to protect your PC and install cleanly to Program Files.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["bg"],
            wraplength=300,
            justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 18))

        # Step 1 Card
        s1 = tk.Frame(left_wing, bg=COLORS["card"], highlightbackground=COLORS["crimson"], highlightthickness=1)
        s1.pack(fill="x", padx=16, pady=(0, 14))
        tk.Label(s1, text="STEP 1 — CREATE SAFETY BACKUP", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["card"]).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(
            s1,
            text="Creates a Windows System Restore Point (turns on C: protection if off) + saves a local JSON undo snapshot.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            wraplength=280,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 10))
        self.btn_step1 = ObsidianButton(s1, "1. Create Safety Backup", self._run_step1, self.ctx.images, variant="primary", size="lg")
        self.btn_step1.pack(padx=10, pady=(0, 12))

        # Step 2 Card
        s2 = tk.Frame(left_wing, bg=COLORS["card"], highlightbackground=COLORS["cyan"], highlightthickness=1)
        s2.pack(fill="x", padx=16, pady=(0, 14))
        tk.Label(s2, text="STEP 2 — INSTALL TO PC & OPEN", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["card"]).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(
            s2,
            text=f"Copies utility + custom icon to {INSTALL_DIR}, adds Desktop, Start Menu & Send To shortcuts, then opens Main App.",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            wraplength=280,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 10))
        self.btn_step2 = ObsidianButton(s2, "2. Install & Open WinForge X", self._run_step2, self.ctx.images, variant="cyan", size="lg")
        self.btn_step2.pack(padx=10, pady=(0, 12))

        # Quick skip link for portable runs
        skip_btn = ObsidianButton(left_wing, "Open WinForge X Now (Portable)", self._skip_to_main, self.ctx.images, variant="steel", size="md")
        skip_btn.pack(pady=(6, 12))

        # RIGHT DARK WING — Plain-English Highlights + Live Setup Status Log
        right_wing = tk.Frame(self, bg=COLORS["bg"], highlightbackground=COLORS["border"], highlightthickness=1, width=340)
        right_wing.place(relx=1.0, x=-24, rely=0.5, anchor="e", width=340, height=580)
        right_wing.pack_propagate(False)

        tk.Label(right_wing, text="WHAT'S INSIDE (WIN 10 / 11 / 12)", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["bg"]).pack(anchor="w", padx=16, pady=(18, 8))
        highlights = [
            "• 20-Point PC Health & Update Control Center",
            "• License Diagnostics + Modular Script Launcher",
            "• 1-Click Bloatware, Copilot & Recall Remover",
            "• Extreme Speed, SSD TRIM & Fast Encrypted DNS",
            "• Gaming Command Center + All Game Launchers",
            "• Privacy Vault, Defender & Hosts Blocker",
            "• 16 Built-In Tweaks + 60+ WinGet App Store",
            "• DISM/SFC Repair Suite + Error Code Translator",
        ]
        for h in highlights:
            tk.Label(right_wing, text=h, font=FONTS["small"], fg=COLORS["text"], bg=COLORS["bg"], anchor="w", wraplength=305, justify="left").pack(fill="x", padx=16, pady=2)

        tk.Label(right_wing, text="LIVE SETUP STATUS", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w", padx=16, pady=(18, 6))
        self.log_box = tk.Text(
            right_wing,
            bg=COLORS["input_bg"],
            fg=COLORS["text"],
            font=FONTS["mono"],
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            wrap="word",
            height=13,
        )
        self.log_box.pack(fill="both", expand=True, padx=16, pady=(0, 16))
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

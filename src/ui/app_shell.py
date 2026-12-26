"""Rabbit's WinForge X (Obsidian Edition) Main Shell — Instant Launch, Async Profile & Snappy Navigation."""

from __future__ import annotations

import threading
import tkinter as tk
from typing import Any

from src import APP_EDITION, APP_VERSION
from src.core.backup_manager import is_setup_completed
from src.core.event_bus import bus
from src.core.menu_music import music_player
from src.core.os_detect import SystemProfile, detect_system_profile, detect_system_profile_fast
from src.ui.setup_view import SetupView
from src.ui.tab_debloat import DebloatTab
from src.ui.tab_gaming import GamingTab
from src.ui.tab_health import HealthTab
from src.ui.tab_license import LicenseTab
from src.ui.tab_mods import ModsTab
from src.ui.tab_repair import RepairTab
from src.ui.tab_security import SecurityTab
from src.ui.tab_speed import SpeedTab
from src.ui.theme import (
    AppContext,
    COLORS,
    FONTS,
    ImageBank,
    ObsidianButton,
    configure_ttk_styles,
    enable_windows_dpi_awareness,
    init_dpi_scaling,
    px,
)

SECTIONS = [
    ("health", "1. Health & Updates", HealthTab),
    ("license", "2. License & Scripts", LicenseTab),
    ("debloat", "3. Debloat & AI", DebloatTab),
    ("speed", "4. Speed & Network", SpeedTab),
    ("gaming", "5. Gaming Center", GamingTab),
    ("security", "6. Privacy & Vault", SecurityTab),
    ("mods", "7. Tweaks & Win7 Mode", ModsTab),
    ("repair", "8. Repair & Rescue", RepairTab),
]


class MainShell(tk.Frame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._tabs: dict[str, tk.Misc] = {}
        self._nav_frames: dict[str, tuple[tk.Frame, tk.Frame, tk.Label, tk.Label | None]] = {}
        self._active_key = ""
        self._build()
        bus.subscribe("profile_ready", self._on_profile_ready, owner=self)
        self.select_tab("health")

    def _on_profile_ready(self, prof: SystemProfile) -> None:
        if self.winfo_exists():
            self.os_lbl.configure(text=prof.summary_line)

    def _build(self) -> None:
        hdr_h = px(124)
        header = tk.Frame(self, bg=COLORS["bg"], height=hdr_h)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        hdr_bar = self.ctx.images.get_cached("header_bar.png")
        if hdr_bar is not None:
            tk.Label(header, image=hdr_bar, bg=COLORS["bg"], bd=0).place(x=0, y=0, relwidth=1, relheight=1)

        hero_center = self.ctx.images.get_cached("hero_header_center.png")
        if hero_center is not None:
            tk.Label(header, image=hero_center, bg=COLORS["bg"], bd=0).place(relx=0.5, rely=0.5, anchor="center")

        left_hdr = tk.Frame(header, bg=COLORS["bg"], padx=px(16), pady=px(10))
        left_hdr.place(x=px(8), rely=0.5, anchor="w")
        tk.Label(left_hdr, text=f"{APP_EDITION.upper()}  •  v{APP_VERSION}", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w")
        tk.Label(left_hdr, text="Rabbit's WinForge X", font=FONTS["hero"], fg=COLORS["text"], bg=COLORS["bg"]).pack(anchor="w")
        tk.Label(left_hdr, text="Windows 10 / 11 / 12 Control Center", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["bg"]).pack(anchor="w")

        right_hdr = tk.Frame(header, bg=COLORS["bg"], padx=px(12), pady=px(8))
        right_hdr.place(relx=1.0, x=-px(10), rely=0.5, anchor="e")
        admin_txt = "ADMINISTRATOR READY" if self.ctx.profile.is_admin else "STANDARD USER MODE"
        admin_col = COLORS["ok"] if self.ctx.profile.is_admin else COLORS["warn"]
        tk.Label(right_hdr, text=admin_txt, font=FONTS["small_b"], fg=COLORS["bg"], bg=admin_col, padx=px(10), pady=px(3)).pack(anchor="e", pady=(0, px(6)))
        ObsidianButton(right_hdr, "Backup & Setup", self.ctx.open_setup, self.ctx.images, variant="primary", size="md").pack(anchor="e")

        tk.Frame(self, bg=COLORS["crimson"], height=2).pack(fill="x", side="top")

        footer = tk.Frame(self, bg=COLORS["sidebar"], height=px(30), highlightbackground=COLORS["border"], highlightthickness=1)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=0)
        footer.columnconfigure(2, weight=0)

        self.op_lbl = tk.Label(footer, text="Ready — Select any tool to begin.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.op_lbl.grid(row=0, column=0, sticky="ew", padx=(px(10), px(8)), pady=px(4))

        self.os_lbl = tk.Label(footer, text=self.ctx.profile.summary_line, font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["sidebar"], anchor="e")
        self.os_lbl.grid(row=0, column=1, sticky="e", padx=px(10), pady=px(4))

        self.audio_lbl = tk.Label(footer, text=music_player.status_label, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["sidebar"], anchor="e")
        self.audio_lbl.grid(row=0, column=2, sticky="e", padx=(px(4), px(10)), pady=px(4))

        self.ctx.set_status_callback(lambda txt: self.op_lbl.configure(text=txt[:95]) if self.winfo_exists() else None)

        body = tk.Frame(self, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=COLORS["sidebar"], width=px(236), highlightbackground=COLORS["border"], highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        sidebar.rowconfigure(0, weight=0)
        sidebar.rowconfigure(1, weight=1)
        sidebar.rowconfigure(2, weight=0)
        sidebar.columnconfigure(0, weight=1)

        top_rail = tk.Frame(sidebar, bg=COLORS["sidebar"])
        top_rail.grid(row=0, column=0, sticky="ew", pady=(px(10), px(6)))
        mascot = self.ctx.images.get_emblem("mascot", 56)
        if mascot is not None:
            tk.Label(top_rail, image=mascot, bg=COLORS["sidebar"], bd=0).pack()
        tk.Label(top_rail, text="CONTROL RAIL", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["sidebar"]).pack(pady=(3, 0))

        nav_wrap = tk.Frame(sidebar, bg=COLORS["sidebar"])
        nav_wrap.grid(row=1, column=0, sticky="nsew", padx=px(8))
        for key, label, _cls in SECTIONS:
            row = tk.Frame(nav_wrap, bg=COLORS["card_alt"], cursor="hand2")
            row.pack(fill="x", pady=px(2))
            indicator = tk.Frame(row, bg=COLORS["card_alt"], width=px(4), cursor="hand2")
            indicator.pack(side="left", fill="y")
            icon = self.ctx.images.get_emblem(key, 24)
            ic_lbl: tk.Label | None = None
            if icon is not None:
                ic_lbl = tk.Label(row, image=icon, bg=COLORS["card_alt"], bd=0, cursor="hand2")
                ic_lbl.pack(side="left", padx=(px(6), px(4)), pady=px(4))
            lbl = tk.Label(row, text=label, font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", padx=px(4), pady=px(7), cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True)

            # Bind EVERY widget inside the nav item (including indicator!) for 100% responsive clicks + hover glow
            click_targets: list[tk.Widget] = [row, indicator, lbl] + ([ic_lbl] if ic_lbl is not None else [])
            for wgt in click_targets:
                wgt.bind("<Button-1>", lambda _e, k=key: self.select_tab(k))
                wgt.bind("<Enter>", lambda _e, k=key: self._set_nav_hover(k, True))
                wgt.bind("<Leave>", lambda _e, k=key: self._set_nav_hover(k, False))
            self._nav_frames[key] = (row, indicator, lbl, ic_lbl)

        pro_box = tk.Frame(sidebar, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        pro_box.grid(row=2, column=0, sticky="ew", padx=px(8), pady=px(8))
        tk.Checkbutton(
            pro_box,
            text="Show Pro / Tech Details",
            variable=self.ctx.pro_mode,
            command=lambda: bus.publish("pro_mode_changed", self.ctx.pro_mode.get()),
            bg=COLORS["card"],
            fg=COLORS["cyan"],
            selectcolor=COLORS["input_bg"],
            activebackground=COLORS["card"],
            activeforeground=COLORS["text"],
            font=FONTS["small_b"],
            cursor="hand2",
        ).pack(anchor="w", padx=px(8), pady=px(7))

        self.content = tk.Frame(body, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

    def _set_nav_hover(self, key: str, hovered: bool) -> None:
        if key == self._active_key or key not in self._nav_frames:
            return
        row, ind, lbl, ic_lbl = self._nav_frames[key]
        bg = COLORS["sidebar_hover"] if hovered else COLORS["card_alt"]
        fg = COLORS["text"] if hovered else COLORS["muted"]
        row.configure(bg=bg)
        ind.configure(bg=COLORS["cyan"] if hovered else bg)
        lbl.configure(bg=bg, fg=fg)
        if ic_lbl is not None:
            ic_lbl.configure(bg=bg)

    def select_tab(self, key: str) -> None:
        if key == self._active_key:
            return
        # Update highlight immediately so the click feels 100% instant!
        for k, (row, ind, lbl, ic_lbl) in self._nav_frames.items():
            if k == key:
                row.configure(bg=COLORS["card"])
                ind.configure(bg=COLORS["crimson"])
                lbl.configure(bg=COLORS["card"], fg=COLORS["text"])
                if ic_lbl is not None:
                    ic_lbl.configure(bg=COLORS["card"])
            else:
                row.configure(bg=COLORS["card_alt"])
                ind.configure(bg=COLORS["card_alt"])
                lbl.configure(bg=COLORS["card_alt"], fg=COLORS["muted"])
                if ic_lbl is not None:
                    ic_lbl.configure(bg=COLORS["card_alt"])

        if key not in self._tabs:
            tab_cls = dict((k, cls) for k, _, cls in SECTIONS)[key]
            self._tabs[key] = tab_cls(self.content, self.ctx)

        for k, frame in self._tabs.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

        self._active_key = key
        sec_label = dict((k, lbl) for k, lbl, _ in SECTIONS).get(key, key)
        self.ctx.set_status(f"Viewing: {sec_label}")


def launch_app() -> None:
    enable_windows_dpi_awareness()
    root = tk.Tk()
    init_dpi_scaling(root)

    root.title(f"Rabbit's WinForge X ({APP_EDITION}) v{APP_VERSION} — Windows 10 / 11 / 12")
    sw = max(1024, root.winfo_screenwidth())
    sh = max(680, root.winfo_screenheight())
    init_w = min(px(1280), sw - 40)
    init_h = min(px(800), sh - 70)
    min_w = min(px(1080), sw - 40)
    min_h = min(px(660), sh - 70)
    pos_x = max(0, (sw - init_w) // 2)
    pos_y = max(0, (sh - init_h) // 2 - 12)
    root.geometry(f"{init_w}x{init_h}+{pos_x}+{pos_y}")
    root.minsize(min_w, min_h)
    root.configure(bg=COLORS["bg"])

    configure_ttk_styles(root)
    bus.bind_root(root)

    images = ImageBank()
    badge = images.get_emblem("mascot", 64)
    if badge is not None:
        try:
            root.iconphoto(True, badge)
        except Exception:
            pass

    # Instant (<2ms) OS detection so the window appears immediately with ZERO startup freeze!
    profile = detect_system_profile_fast()
    ctx = AppContext(root, profile, images)

    container = tk.Frame(root, bg=COLORS["bg"])
    container.pack(fill="both", expand=True)

    active_view: dict[str, Any] = {"widget": None}

    def _clear_active_view() -> None:
        old = active_view["widget"]
        if old is not None:
            bus.clear()
            old.destroy()
            active_view["widget"] = None

    def _show_main() -> None:
        _clear_active_view()
        shell = MainShell(container, ctx)
        shell.pack(fill="both", expand=True)
        active_view["widget"] = shell

    def _show_setup() -> None:
        _clear_active_view()
        setup = SetupView(container, ctx, on_enter_main=_show_main)
        setup.pack(fill="both", expand=True)
        active_view["widget"] = setup

    ctx.set_open_setup_callback(_show_setup)

    if is_setup_completed():
        _show_main()
    else:
        _show_setup()

    # Run full hardware/TPM/Secure Boot/BitLocker/Battery enrichment quietly in the background
    def _enrich_profile() -> None:
        full_prof = detect_system_profile()
        ctx.profile = full_prof
        bus.publish("profile_ready", full_prof)

    threading.Thread(target=_enrich_profile, daemon=True).start()

    root.protocol("WM_DELETE_WINDOW", lambda: (music_player.stop(), root.destroy()))
    root.mainloop()

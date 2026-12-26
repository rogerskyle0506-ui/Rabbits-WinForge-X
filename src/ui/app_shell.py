"""Rabbit's WinForge X (Obsidian Edition) Main Shell (128px Seamless Hero Header + Sidebar Rail + Telemetry Bar)."""

from __future__ import annotations

import tkinter as tk
from typing import Any

from src.core.backup_manager import is_setup_completed
from src.core.event_bus import bus
from src.core.menu_music import music_player
from src.core.os_detect import detect_system_profile
from src.ui.setup_view import SetupView
from src.ui.tab_debloat import DebloatTab
from src.ui.tab_gaming import GamingTab
from src.ui.tab_health import HealthTab
from src.ui.tab_license import LicenseTab
from src.ui.tab_mods import ModsTab
from src.ui.tab_repair import RepairTab
from src.ui.tab_security import SecurityTab
from src.ui.tab_speed import SpeedTab
from src.ui.theme import AppContext, COLORS, FONTS, ImageBank, ObsidianButton, configure_ttk_styles

SECTIONS = [
    ("health", "1. Health & Updates", HealthTab),
    ("license", "2. License & Scripts", LicenseTab),
    ("debloat", "3. Debloat & AI", DebloatTab),
    ("speed", "4. Speed & Network", SpeedTab),
    ("gaming", "5. Gaming Center", GamingTab),
    ("security", "6. Privacy & Vault", SecurityTab),
    ("mods", "7. Tweaks & Store", ModsTab),
    ("repair", "8. Repair & Errors", RepairTab),
]


class MainShell(tk.Frame):
    def __init__(self, parent: tk.Misc, ctx: AppContext) -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.ctx = ctx
        self._tabs: dict[str, tk.Misc] = {}
        self._nav_frames: dict[str, tuple[tk.Frame, tk.Frame, tk.Label]] = {}
        self._active_key = ""
        self._build()
        self.select_tab("health")

    def _build(self) -> None:
        # 1. SEAMLESS 128px FULL-COLOR HERO HEADER (Zero dark wash over centered Skull-Rabbit artwork)
        header = tk.Frame(self, bg=COLORS["bg"], height=128)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        # Riveted obsidian console bar backdrop
        hdr_bar = self.ctx.images.get_cached("header_bar.png")
        if hdr_bar is not None:
            tk.Label(header, image=hdr_bar, bg=COLORS["bg"], bd=0).place(x=0, y=0, relwidth=1, relheight=1)

        # Centered full-color Skull-Rabbit artwork (ZERO dark wash)
        hero_center = self.ctx.images.get_cached("hero_header_center.png")
        if hero_center is not None:
            tk.Label(header, image=hero_center, bg=COLORS["bg"], bd=0).place(relx=0.5, rely=0.5, anchor="center")

        # Left Dark Wing: App Title & Edition
        left_hdr = tk.Frame(header, bg=COLORS["bg"], padx=18, pady=12)
        left_hdr.place(x=10, rely=0.5, anchor="w")
        tk.Label(left_hdr, text="OBSIDIAN EDITION  •  v1.0", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["bg"]).pack(anchor="w")
        tk.Label(left_hdr, text="Rabbit's WinForge X", font=FONTS["hero"], fg=COLORS["text"], bg=COLORS["bg"]).pack(anchor="w")
        tk.Label(left_hdr, text="Windows 10 / 11 / 12 Control Center", font=FONTS["h2"], fg=COLORS["cyan"], bg=COLORS["bg"]).pack(anchor="w")

        # Right Dark Wing: Admin Status + Backup & Setup Button
        right_hdr = tk.Frame(header, bg=COLORS["bg"], padx=14, pady=10)
        right_hdr.place(relx=1.0, x=-14, rely=0.5, anchor="e")
        admin_txt = "ADMINISTRATOR READY" if self.ctx.profile.is_admin else "STANDARD USER MODE"
        admin_col = COLORS["ok"] if self.ctx.profile.is_admin else COLORS["warn"]
        tk.Label(right_hdr, text=admin_txt, font=FONTS["small_b"], fg=COLORS["bg"], bg=admin_col, padx=10, pady=3).pack(anchor="e", pady=(0, 8))
        ObsidianButton(right_hdr, "Backup & Setup", self.ctx.open_setup, self.ctx.images, variant="primary", size="md").pack(anchor="e")

        # Subtle glowing divider under header
        tk.Frame(self, bg=COLORS["crimson"], height=2).pack(fill="x", side="top")

        # 2. LIVE BOTTOM TELEMETRY STATUS BAR (Operation | OS/Build/Edition | Audio Status — NO mute/slider)
        footer = tk.Frame(self, bg=COLORS["sidebar"], height=30, highlightbackground=COLORS["border"], highlightthickness=1)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.op_lbl = tk.Label(footer, text="Ready — Select any tool to begin.", font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        self.op_lbl.pack(side="left", padx=12)
        self.audio_lbl = tk.Label(footer, text=music_player.status_label, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["sidebar"])
        self.audio_lbl.pack(side="right", padx=12)
        self.os_lbl = tk.Label(footer, text=self.ctx.profile.summary_line, font=FONTS["small_b"], fg=COLORS["text"], bg=COLORS["sidebar"])
        self.os_lbl.pack(side="right", padx=18)
        self.ctx.set_status_callback(lambda txt: self.op_lbl.configure(text=txt))

        # 3. BODY AREA (Left Control Rail Sidebar + Active Section View)
        body = tk.Frame(self, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=COLORS["sidebar"], width=238, highlightbackground=COLORS["border"], highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Mascot Medallion at top of sidebar
        mascot = self.ctx.images.get_emblem("mascot", 64)
        top_rail = tk.Frame(sidebar, bg=COLORS["sidebar"])
        top_rail.pack(fill="x", pady=(12, 10))
        if mascot is not None:
            tk.Label(top_rail, image=mascot, bg=COLORS["sidebar"], bd=0).pack()
        tk.Label(top_rail, text="CONTROL RAIL", font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["sidebar"]).pack(pady=(4, 0))

        # Navigation Buttons with Active Crimson Accent Indicator
        nav_wrap = tk.Frame(sidebar, bg=COLORS["sidebar"])
        nav_wrap.pack(fill="x", padx=8)
        for key, label, _cls in SECTIONS:
            row = tk.Frame(nav_wrap, bg=COLORS["card_alt"], cursor="hand2")
            row.pack(fill="x", pady=3)
            indicator = tk.Frame(row, bg=COLORS["card_alt"], width=5)
            indicator.pack(side="left", fill="y")
            icon = self.ctx.images.get_emblem(key, 28)
            if icon is not None:
                ic_lbl = tk.Label(row, image=icon, bg=COLORS["card_alt"], bd=0, cursor="hand2")
                ic_lbl.pack(side="left", padx=(6, 4), pady=5)
                ic_lbl.bind("<Button-1>", lambda _e, k=key: self.select_tab(k))
            lbl = tk.Label(row, text=label, font=FONTS["small_b"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", padx=4, pady=9, cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True)
            row.bind("<Button-1>", lambda _e, k=key: self.select_tab(k))
            lbl.bind("<Button-1>", lambda _e, k=key: self.select_tab(k))
            self._nav_frames[key] = (row, indicator, lbl)

        # Bottom Sidebar Toggle: Show Pro / Tech Details
        pro_box = tk.Frame(sidebar, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        pro_box.pack(side="bottom", fill="x", padx=10, pady=12)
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
        ).pack(anchor="w", padx=8, pady=8)

        # Content Stack
        self.content = tk.Frame(body, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

    def select_tab(self, key: str) -> None:
        if key == self._active_key:
            return
        if key not in self._tabs:
            tab_cls = dict((k, cls) for k, _, cls in SECTIONS)[key]
            self._tabs[key] = tab_cls(self.content, self.ctx)

        for k, frame in self._tabs.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

        for k, (row, ind, lbl) in self._nav_frames.items():
            if k == key:
                row.configure(bg=COLORS["card"])
                ind.configure(bg=COLORS["crimson"])
                lbl.configure(bg=COLORS["card"], fg=COLORS["text"])
            else:
                row.configure(bg=COLORS["card_alt"])
                ind.configure(bg=COLORS["card_alt"])
                lbl.configure(bg=COLORS["card_alt"], fg=COLORS["muted"])
        self._active_key = key


def launch_app() -> None:
    root = tk.Tk()
    root.title("Rabbit's WinForge X (Obsidian Edition) v1.0 — Windows 10 / 11 / 12")
    root.geometry("1280x780")
    root.minsize(1120, 680)
    root.configure(bg=COLORS["bg"])

    configure_ttk_styles(root)
    bus.bind_root(root)

    images = ImageBank()
    # Safe Tk window icon via iconphoto(True, badge_png)
    badge = images.get_emblem("mascot", 64)
    if badge is not None:
        try:
            root.iconphoto(True, badge)
        except Exception:
            pass

    profile = detect_system_profile()
    ctx = AppContext(root, profile, images)

    container = tk.Frame(root, bg=COLORS["bg"])
    container.pack(fill="both", expand=True)

    active_view: dict[str, Any] = {"widget": None}

    def _show_main() -> None:
        if active_view["widget"] is not None:
            active_view["widget"].destroy()
        shell = MainShell(container, ctx)
        shell.pack(fill="both", expand=True)
        active_view["widget"] = shell

    def _show_setup() -> None:
        if active_view["widget"] is not None:
            active_view["widget"].destroy()
        setup = SetupView(container, ctx, on_enter_main=_show_main)
        setup.pack(fill="both", expand=True)
        active_view["widget"] = setup

    ctx.set_open_setup_callback(_show_setup)

    if is_setup_completed():
        _show_main()
    else:
        _show_setup()

    root.protocol("WM_DELETE_WINDOW", lambda: (music_player.stop(), root.destroy()))
    root.mainloop()

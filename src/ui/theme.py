"""Rabbit's WinForge X (Obsidian Edition) Theme, Hardware Widgets & Leak-Free ScrollableFrame."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from PIL import Image, ImageOps, ImageTk

from src.core.logger import log, log_exception
from src.core.os_detect import SystemProfile
from src.core.paths import asset_path, ui_cache_path

COLORS = {
    "bg": "#0B0D11",
    "sidebar": "#0E1117",
    "card": "#181E2A",
    "card_alt": "#131823",
    "border": "#273142",
    "crimson": "#FF2A3C",
    "crimson_dark": "#B81C2B",
    "cyan": "#00E5FF",
    "cyan_dark": "#009BB0",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "ok": "#22C55E",
    "warn": "#F59E0B",
    "err": "#EF4444",
    "input_bg": "#0F141E",
}

FONTS = {
    "hero": ("Segoe UI", 16, "bold"),
    "h1": ("Segoe UI", 14, "bold"),
    "h2": ("Segoe UI", 11, "bold"),
    "body": ("Segoe UI", 10),
    "body_b": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "small_b": ("Segoe UI", 9, "bold"),
    "mono": ("Consolas", 9),
}


class ImageBank:
    """Loads pre-baked PNG plates from assets/ui_cache/ (with safe live fallback from assets/*.jpg)."""

    def __init__(self) -> None:
        self._cache: dict[str, ImageTk.PhotoImage] = {}

    def get_cached(self, filename: str, fallback_size: tuple[int, int] | None = None) -> ImageTk.PhotoImage | None:
        if filename in self._cache:
            return self._cache[filename]
        p = ui_cache_path(filename)
        if p.exists():
            try:
                img = Image.open(p)
                if fallback_size and img.size != fallback_size:
                    img = ImageOps.fit(img, fallback_size, method=Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                self._cache[filename] = tk_img
                return tk_img
            except Exception:
                pass
        return None

    def get_emblem(self, key: str, px: int = 48) -> ImageTk.PhotoImage | None:
        name = f"emblem_{key}_{px}.png"
        cached = self.get_cached(name)
        if cached:
            return cached
        raw = asset_path(f"emblem_{key}.jpg")
        if raw.exists():
            try:
                img = ImageOps.fit(Image.open(raw), (px, px), method=Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                self._cache[name] = tk_img
                return tk_img
            except Exception:
                pass
        return None

    def get_button_pair(self, style: str, size_key: str) -> tuple[ImageTk.PhotoImage | None, ImageTk.PhotoImage | None]:
        n = self.get_cached(f"{style}_{size_key}.png")
        h = self.get_cached(f"{style}_{size_key}_hover.png")
        return n, h


class AppContext:
    """Shared controller passed to every tab for background threads, status bar, and Pro/Tech toggle."""

    def __init__(self, root: tk.Tk, profile: SystemProfile, images: ImageBank) -> None:
        self.root = root
        self.profile = profile
        self.images = images
        self.pro_mode = tk.BooleanVar(value=False)
        self._status_cb: Callable[[str], None] | None = None
        self._open_setup_cb: Callable[[], None] | None = None

    def set_status_callback(self, cb: Callable[[str], None]) -> None:
        self._status_cb = cb

    def set_open_setup_callback(self, cb: Callable[[], None]) -> None:
        self._open_setup_cb = cb

    def open_setup(self) -> None:
        if self._open_setup_cb:
            self._open_setup_cb()

    def set_status(self, text: str) -> None:
        if self._status_cb:
            self.root.after(0, lambda t=text: self._status_cb(t))  # type: ignore[misc]

    def confirm(self, title: str, message: str) -> bool:
        return bool(messagebox.askyesno(title, message, parent=self.root))

    def info(self, title: str, message: str) -> None:
        self.root.after(0, lambda: messagebox.showinfo(title, message, parent=self.root))

    def warn(self, title: str, message: str) -> None:
        self.root.after(0, lambda: messagebox.showwarning(title, message, parent=self.root))

    def run_bg(
        self,
        label: str,
        fn: Callable[[], Any],
        on_done: Callable[[Any], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Run any system work on a daemon thread and safely marshal UI updates back to root.after(0, ...)."""
        self.set_status(f"Working: {label}...")

        def _worker() -> None:
            try:
                res = fn()
                self.set_status(f"Ready — Finished: {label}")
                if on_done:
                    self.root.after(0, lambda r=res: on_done(r))
            except Exception as exc:
                log_exception(f"Background task '{label}' failed", exc)
                self.set_status(f"Error in: {label}")
                if on_error:
                    self.root.after(0, lambda e=exc: on_error(e))
                else:
                    self.warn("Action Notice", f"Could not complete '{label}':\n\n{exc}")

        threading.Thread(target=_worker, daemon=True).start()


def configure_ttk_styles(root: tk.Tk) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(
        "Obsidian.Horizontal.TProgressbar",
        troughcolor=COLORS["card_alt"],
        background=COLORS["crimson"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["crimson"],
        darkcolor=COLORS["crimson_dark"],
        thickness=12,
    )
    style.configure(
        "Cyan.Horizontal.TProgressbar",
        troughcolor=COLORS["card_alt"],
        background=COLORS["cyan"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["cyan"],
        darkcolor=COLORS["cyan_dark"],
        thickness=12,
    )
    style.configure(
        "Obsidian.Vertical.TScrollbar",
        background=COLORS["border"],
        troughcolor=COLORS["bg"],
        bordercolor=COLORS["bg"],
        arrowcolor=COLORS["muted"],
    )


class ObsidianButton(tk.Label):
    """Image-backed machined hardware button with crimson, cyan, or steel hover glow."""

    SIZES = {"sm": (132, 36), "md": (210, 42), "lg": (290, 50), "nav": (214, 42)}

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        images: ImageBank,
        variant: str = "primary",  # primary | cyan | steel
        size: str = "md",          # sm | md | lg | nav
        width_override: int | None = None,
    ) -> None:
        style_map = {"primary": "btn_primary", "cyan": "btn_cyan", "steel": "btn_steel"}
        accent_map = {"primary": COLORS["crimson"], "cyan": COLORS["cyan"], "steel": COLORS["border"]}
        plate_key = style_map.get(variant, "btn_steel")
        self._normal_img, self._hover_img = images.get_button_pair(plate_key, size)
        self._command = command
        self._enabled = True
        self._variant = variant
        self._accent = accent_map.get(variant, COLORS["border"])
        w, h = self.SIZES.get(size, (210, 42))

        if self._normal_img is not None and width_override is None:
            super().__init__(
                parent,
                text=text,
                image=self._normal_img,
                compound="center",
                fg=COLORS["text"],
                font=FONTS["body_b"] if size != "sm" else FONTS["small_b"],
                bg=COLORS["card"],
                bd=0,
                highlightthickness=0,
                cursor="hand2",
            )
        else:
            super().__init__(
                parent,
                text=text,
                fg=COLORS["text"],
                bg=COLORS["card_alt"],
                font=FONTS["body_b"] if size != "sm" else FONTS["small_b"],
                padx=12,
                pady=7,
                bd=0,
                highlightthickness=1,
                highlightbackground=self._accent,
                cursor="hand2",
                width=width_override or 0,
            )

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.configure(
            cursor="hand2" if enabled else "arrow",
            fg=COLORS["text"] if enabled else COLORS["muted"],
        )

    def _on_enter(self, _evt: Any) -> None:
        if not self._enabled:
            return
        if self._hover_img is not None:
            self.configure(image=self._hover_img)
        else:
            self.configure(bg=COLORS["border"])

    def _on_leave(self, _evt: Any) -> None:
        if self._normal_img is not None:
            self.configure(image=self._normal_img)
        else:
            self.configure(bg=COLORS["card_alt"])

    def _on_click(self, _evt: Any) -> None:
        if self._enabled and self._command:
            self._command()


class ScrollableFrame(tk.Frame):
    """Leak-free scrollable container with hover-scoped <Enter>/<Leave> mousewheel binding."""

    def __init__(self, parent: tk.Misc, bg: str = COLORS["bg"]) -> None:
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Obsidian.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=bg)

        self._win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)
        self.inner.bind("<Enter>", self._bind_wheel)
        self.inner.bind("<Leave>", self._unbind_wheel)

    def _on_frame_configure(self, _evt: Any) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, evt: Any) -> None:
        self.canvas.itemconfigure(self._win_id, width=evt.width)

    def _on_mousewheel(self, evt: Any) -> None:
        if getattr(evt, "delta", 0):
            self.canvas.yview_scroll(int(-1 * (evt.delta / 120)), "units")
        elif getattr(evt, "num", 0) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(evt, "num", 0) == 5:
            self.canvas.yview_scroll(3, "units")

    def _bind_wheel(self, _evt: Any) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_wheel(self, _evt: Any) -> None:
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")


def make_card(parent: tk.Misc, title: str = "", subtitle: str = "") -> tk.Frame:
    outer = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
    outer.pack(fill="x", padx=16, pady=(0, 12))
    body = tk.Frame(outer, bg=COLORS["card"])
    body.pack(fill="x", padx=14, pady=12)
    if title:
        tk.Label(body, text=title, font=FONTS["h2"], fg=COLORS["text"], bg=COLORS["card"], anchor="w").pack(fill="x")
    if subtitle:
        tk.Label(body, text=subtitle, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w", wraplength=880, justify="left").pack(fill="x", pady=(2, 8))
    return body


def make_section_banner(parent: tk.Misc, ctx: AppContext, emblem_key: str, title: str, subtitle: str) -> tk.Frame:
    wrap = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1, height=84)
    wrap.pack(fill="x", padx=16, pady=(14, 12))
    wrap.pack_propagate(False)

    bg_plate = ctx.images.get_cached("banner_section.png")
    if bg_plate is not None:
        bg_lbl = tk.Label(wrap, image=bg_plate, bd=0)
        bg_lbl.place(x=0, y=0, relwidth=1, relheight=1)

    emblem = ctx.images.get_emblem(emblem_key, 64)
    if emblem is not None:
        tk.Label(wrap, image=emblem, bg=COLORS["bg"], bd=0).place(x=14, y=10)
        text_x = 92
    else:
        text_x = 18

    tk.Label(wrap, text=title, font=FONTS["h1"], fg=COLORS["text"], bg=COLORS["bg"], padx=6).place(x=text_x, y=14)
    tk.Label(wrap, text=subtitle, font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["bg"], padx=6).place(x=text_x, y=46)
    return wrap


class TweakRow(tk.Frame):
    """Standard reversible tweak row with live ACTIVE/OFF pill, optional Pro Tech details, and 1-click Undo."""

    def __init__(
        self,
        parent: tk.Misc,
        ctx: AppContext,
        title: str,
        plain_desc: str,
        tech_desc: str,
        on_enable: Callable[[], None],
        on_undo: Callable[[], None],
        active_label: str = "ACTIVE",
        off_label: str = "OFF",
    ) -> None:
        super().__init__(parent, bg=COLORS["card_alt"], highlightbackground=COLORS["border"], highlightthickness=1)
        self.pack(fill="x", pady=4)
        self._ctx = ctx
        self._active_label = active_label
        self._off_label = off_label
        self._tech_desc = tech_desc

        left = tk.Frame(self, bg=COLORS["card_alt"])
        left.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        top = tk.Frame(left, bg=COLORS["card_alt"])
        top.pack(fill="x")
        self.pill = tk.Label(top, text=off_label, font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["muted"], padx=7, pady=1)
        self.pill.pack(side="left", padx=(0, 8))
        tk.Label(top, text=title, font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(side="left")

        tk.Label(left, text=plain_desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"], anchor="w", justify="left", wraplength=540).pack(fill="x", pady=(3, 0))
        self.tech_lbl = tk.Label(left, text=f"Tech: {tech_desc}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"], anchor="w", justify="left", wraplength=540)

        right = tk.Frame(self, bg=COLORS["card_alt"])
        right.pack(side="right", padx=10, pady=8)
        ObsidianButton(right, "Enable", on_enable, ctx.images, variant="cyan", size="sm").pack(side="left", padx=(0, 6))
        ObsidianButton(right, "Undo / Default", on_undo, ctx.images, variant="steel", size="sm").pack(side="left")

        self.update_pro_visibility()

    def set_state(self, is_active: bool) -> None:
        if is_active:
            self.pill.configure(text=self._active_label, bg=COLORS["ok"], fg="#06120B")
        else:
            self.pill.configure(text=self._off_label, bg=COLORS["border"], fg=COLORS["muted"])

    def update_pro_visibility(self) -> None:
        if self._ctx.pro_mode.get():
            self.tech_lbl.pack(fill="x", pady=(3, 0))
        else:
            self.tech_lbl.pack_forget()

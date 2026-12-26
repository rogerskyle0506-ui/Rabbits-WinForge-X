"""Rabbit's WinForge X (Obsidian Edition) Theme — Zero-Lag 3-Slice Buttons, Smart Scroll & DPI Scaling."""

from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk
from typing import Any, Callable

from PIL import Image, ImageEnhance, ImageOps, ImageTk

from src.core.logger import log_exception
from src.core.os_detect import SystemProfile
from src.core.paths import asset_path, ui_cache_path

COLORS = {
    "bg": "#0B0D11",
    "sidebar": "#0E1117",
    "sidebar_hover": "#1A2232",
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

BASE_TK_SCALING = 96.0 / 72.0
UI_SCALE = 1.0

FONTS: dict[str, tuple[Any, ...]] = {
    "hero": ("Segoe UI", -20, "bold"),
    "h1": ("Segoe UI", -16, "bold"),
    "h2": ("Segoe UI", -14, "bold"),
    "body": ("Segoe UI", -13),
    "body_b": ("Segoe UI", -13, "bold"),
    "small": ("Segoe UI", -12),
    "small_b": ("Segoe UI", -12, "bold"),
    "mono": ("Consolas", -12),
}

_FONT_OBJ_CACHE: dict[tuple[Any, ...], tkfont.Font] = {}
_WHEEL_INSTALLED_ROOTS: set[int] = set()


def px(n: float) -> int:
    return max(1, int(round(n * UI_SCALE)))


def enable_windows_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()  # type: ignore[attr-defined]
        except Exception:
            pass


def init_dpi_scaling(root: tk.Tk) -> float:
    global UI_SCALE
    _FONT_OBJ_CACHE.clear()
    override = os.environ.get("WINFORGEX_UI_SCALE", "").strip()
    if override:
        try:
            UI_SCALE = max(0.85, min(2.0, float(override)))
        except Exception:
            UI_SCALE = 1.0
    else:
        try:
            reported = float(root.tk.call("tk", "scaling"))
            UI_SCALE = max(1.0, min(1.5, reported / BASE_TK_SCALING))
        except Exception:
            UI_SCALE = 1.0

    try:
        root.tk.call("tk", "scaling", BASE_TK_SCALING)
    except Exception:
        pass

    FONTS["hero"] = ("Segoe UI", -px(20), "bold")
    FONTS["h1"] = ("Segoe UI", -px(16), "bold")
    FONTS["h2"] = ("Segoe UI", -px(14), "bold")
    FONTS["body"] = ("Segoe UI", -px(13))
    FONTS["body_b"] = ("Segoe UI", -px(13), "bold")
    FONTS["small"] = ("Segoe UI", -px(12))
    FONTS["small_b"] = ("Segoe UI", -px(12), "bold")
    FONTS["mono"] = ("Consolas", -px(12))
    return UI_SCALE


def measure_text_px(widget: tk.Misc, text: str, font_tuple: tuple[Any, ...]) -> int:
    """Fast cached font pixel measurement (2 cached Font objects total instead of 100+ allocations)."""
    try:
        f_obj = _FONT_OBJ_CACHE.get(font_tuple)
        if f_obj is None:
            f_obj = tkfont.Font(root=widget.winfo_toplevel(), font=font_tuple)
            _FONT_OBJ_CACHE[font_tuple] = f_obj
        return int(f_obj.measure(text))
    except Exception:
        return int(len(text) * px(7.8))


def render_3slice_plate(src_rgba: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Horizontal 3-slice hardware plate scaler keeping beveled titanium corners razor-sharp at any width."""
    target_w = max(48, int(target_w))
    target_h = max(24, int(target_h))
    sw, sh = src_rgba.size

    scaled_w = max(target_h * 2, int(round(sw * (target_h / max(1, sh)))))
    strip = src_rgba.resize((scaled_w, target_h), Image.Resampling.LANCZOS)

    cap_w = min(max(14, int(round(target_h * 0.62))), target_w // 3, scaled_w // 3)
    mid_src_w = scaled_w - (cap_w * 2)
    mid_dst_w = target_w - (cap_w * 2)

    if mid_src_w <= 2 or mid_dst_w <= 0:
        return ImageOps.fit(src_rgba, (target_w, target_h), method=Image.Resampling.LANCZOS)

    left_cap = strip.crop((0, 0, cap_w, target_h))
    center_slice = strip.crop((cap_w, 0, scaled_w - cap_w, target_h)).resize((mid_dst_w, target_h), Image.Resampling.LANCZOS)
    right_cap = strip.crop((scaled_w - cap_w, 0, scaled_w, target_h))

    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    out.paste(left_cap, (0, 0))
    out.paste(center_slice, (cap_w, 0))
    out.paste(right_cap, (cap_w + mid_dst_w, 0))
    return out


class ImageBank:
    """Loads pre-baked PNGs and caches 3-slice normal / hover / pressed button plates."""

    def __init__(self) -> None:
        self._cache: dict[str, ImageTk.PhotoImage] = {}
        self._pil_buttons: dict[str, Image.Image] = {}
        self._plate_cache: dict[tuple[str, int, int], tuple[ImageTk.PhotoImage, ImageTk.PhotoImage, ImageTk.PhotoImage]] = {}

    def _get_button_source(self, style: str) -> Image.Image | None:
        if style in self._pil_buttons:
            return self._pil_buttons[style]
        for candidate in (ui_cache_path(f"{style}_src.png"), asset_path(f"{style}.jpg"), ui_cache_path(f"{style}_lg.png")):
            if candidate.exists():
                try:
                    im = Image.open(candidate).convert("RGBA")
                    self._pil_buttons[style] = im
                    return im
                except Exception:
                    pass
        return None

    def get_dynamic_button_trio(
        self, style: str, width: int, height: int
    ) -> tuple[ImageTk.PhotoImage | None, ImageTk.PhotoImage | None, ImageTk.PhotoImage | None]:
        # Quantize width to 8px buckets for higher cache reuse & faster tab creation
        qw = ((max(64, int(width)) + 7) // 8) * 8
        qh = max(28, int(height))
        key = (style, qw, qh)
        if key in self._plate_cache:
            return self._plate_cache[key]
        src = self._get_button_source(style)
        if src is None:
            return None, None, None
        try:
            normal_pil = render_3slice_plate(src, qw, qh)
            hover_pil = ImageEnhance.Contrast(ImageEnhance.Brightness(normal_pil).enhance(1.22)).enhance(1.08)
            press_pil = ImageEnhance.Brightness(normal_pil).enhance(0.80)
            trio = (
                ImageTk.PhotoImage(normal_pil),
                ImageTk.PhotoImage(hover_pil),
                ImageTk.PhotoImage(press_pil),
            )
            self._plate_cache[key] = trio
            return trio
        except Exception:
            return None, None, None

    def get_dynamic_button_pair(
        self, style: str, width: int, height: int
    ) -> tuple[ImageTk.PhotoImage | None, ImageTk.PhotoImage | None]:
        n, h, _ = self.get_dynamic_button_trio(style, width, height)
        return n, h

    def get_cached(self, filename: str, fallback_size: tuple[int, int] | None = None) -> ImageTk.PhotoImage | None:
        cache_key = f"{filename}:{fallback_size}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        p = ui_cache_path(filename)
        if p.exists():
            try:
                img = Image.open(p)
                if fallback_size and img.size != fallback_size:
                    img = ImageOps.fit(img, fallback_size, method=Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                self._cache[cache_key] = tk_img
                return tk_img
            except Exception:
                pass
        return None

    def get_emblem(self, key: str, size_px: int = 48) -> ImageTk.PhotoImage | None:
        target = px(size_px)
        cache_key = f"emblem_{key}_{target}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        for cand in (ui_cache_path(f"emblem_{key}_{target}.png"), ui_cache_path(f"emblem_{key}_96.png"), asset_path(f"emblem_{key}.jpg")):
            if cand.exists():
                try:
                    img = ImageOps.fit(Image.open(cand), (target, target), method=Image.Resampling.LANCZOS)
                    tk_img = ImageTk.PhotoImage(img)
                    self._cache[cache_key] = tk_img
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
        thickness=px(12),
    )
    style.configure(
        "Cyan.Horizontal.TProgressbar",
        troughcolor=COLORS["card_alt"],
        background=COLORS["cyan"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["cyan"],
        darkcolor=COLORS["cyan_dark"],
        thickness=px(12),
    )
    style.configure(
        "Obsidian.Vertical.TScrollbar",
        background=COLORS["border"],
        troughcolor=COLORS["bg"],
        bordercolor=COLORS["bg"],
        arrowcolor=COLORS["muted"],
    )


def _parent_bg(widget: tk.Misc) -> str:
    try:
        bg = str(widget.cget("bg"))  # type: ignore[call-arg]
        if bg:
            return bg
    except Exception:
        pass
    return COLORS["card"]


class AutoWrapLabel(tk.Label):
    """Coalesced auto-wrapping label — eliminates O(N^2) <Configure> storms while preventing clipped text."""

    def __init__(self, parent: tk.Misc, **kwargs: Any) -> None:
        kwargs.setdefault("anchor", "w")
        kwargs.setdefault("justify", "left")
        kwargs.pop("wraplength", None)
        super().__init__(parent, **kwargs)
        self._last_w = 0
        self._pending_w = 0
        self._job: str | None = None
        self.bind("<Configure>", self._on_cfg)

    def _on_cfg(self, evt: Any) -> None:
        w = max(140, int(evt.width) - 10)
        if abs(w - self._last_w) < 12:
            return
        self._pending_w = w
        if self._job is None:
            self._job = self.after_idle(self._apply_wrap)

    def _apply_wrap(self) -> None:
        self._job = None
        if not self.winfo_exists():
            return
        if self._pending_w > 0 and abs(self._pending_w - self._last_w) >= 12:
            self._last_w = self._pending_w
            self.configure(wraplength=self._last_w)


class FlowRow(tk.Frame):
    """Responsive button/chip bar that sets immediate initial height and reflows smoothly on <Map>/<Configure>."""

    def __init__(self, parent: tk.Misc, gap_x: int = 8, gap_y: int = 6, bg: str | None = None) -> None:
        super().__init__(parent, bg=bg or _parent_bg(parent))
        self._gap_x = px(gap_x)
        self._gap_y = px(gap_y)
        self._items: list[tk.Widget] = []
        self._last_width = 0
        self._job: str | None = None
        self.bind("<Configure>", self._on_resize)
        self.bind("<Map>", lambda _e: self._schedule_reflow())

    def add(self, widget: tk.Widget) -> tk.Widget:
        self._items.append(widget)
        # Immediately reserve at least one row height so widgets are NEVER 1px tall before first map!
        req_h = max(px(34), widget.winfo_reqheight())
        if int(self.cget("height") or 0) < req_h:
            self.configure(height=req_h)
        self._schedule_reflow()
        return widget

    def clear(self) -> None:
        for w in self._items:
            w.destroy()
        self._items.clear()
        self.configure(height=1)

    def _on_resize(self, evt: Any) -> None:
        w = int(evt.width)
        if w > 40 and abs(w - self._last_width) >= 10:
            self._last_width = w
            self._schedule_reflow()

    def _schedule_reflow(self) -> None:
        if self._job is None:
            self._job = self.after_idle(self.reflow)

    def reflow(self, avail_w: int | None = None) -> None:
        self._job = None
        if not self.winfo_exists():
            return
        if not self._items:
            self.configure(height=1)
            return
        max_w = avail_w or self.winfo_width()
        if max_w < 80:
            max_w = px(780)

        x = 0
        y = 0
        row_h = 0
        for wgt in self._items:
            if not wgt.winfo_exists():
                continue
            ww = wgt.winfo_reqwidth()
            wh = wgt.winfo_reqheight()
            if x > 0 and (x + ww) > max_w:
                x = 0
                y += row_h + self._gap_y
                row_h = 0
            wgt.place(x=x, y=y)
            x += ww + self._gap_x
            if wh > row_h:
                row_h = wh
        total_h = max(1, y + row_h)
        if int(self.cget("height") or 0) != total_h:
            self.configure(height=total_h)


class ObsidianButton(tk.Label):
    """Auto-fit 3-slice hardware button with hover + pressed animation and crash-safe click dispatch."""

    SPECS = {
        "sm": (92, 34, 34),
        "md": (148, 38, 42),
        "lg": (220, 44, 48),
        "nav": (214, 38, 36),
    }

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], Any],
        images: ImageBank,
        variant: str = "primary",
        size: str = "md",
        width_override: int | None = None,
        min_width_px: int | None = None,
    ) -> None:
        style_map = {"primary": "btn_primary", "cyan": "btn_cyan", "steel": "btn_steel"}
        accent_map = {"primary": COLORS["crimson"], "cyan": COLORS["cyan"], "steel": COLORS["border"]}
        plate_key = style_map.get(variant, "btn_steel")
        self._command = command
        self._label_text = text
        self._enabled = True
        self._pressed = False
        self._hovered = False
        self._accent = accent_map.get(variant, COLORS["border"])
        self._bg = _parent_bg(parent)

        btn_font = FONTS["small_b"] if size == "sm" else FONTS["body_b"]
        min_w_base, h_base, pad_base = self.SPECS.get(size, (148, 38, 42))
        target_h = px(h_base)
        text_w = measure_text_px(parent, text, btn_font)

        if width_override is not None:
            target_w = max(px(width_override), text_w + px(pad_base))
        else:
            floor_w = px(min_width_px) if min_width_px is not None else px(min_w_base)
            target_w = max(floor_w, text_w + px(pad_base))

        self._normal_img, self._hover_img, self._press_img = images.get_dynamic_button_trio(plate_key, target_w, target_h)

        if self._normal_img is not None:
            super().__init__(
                parent,
                text=text,
                image=self._normal_img,
                compound="center",
                fg=COLORS["text"],
                font=btn_font,
                bg=self._bg,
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
                font=btn_font,
                padx=px(14),
                pady=px(7),
                bd=0,
                highlightthickness=1,
                highlightbackground=self._accent,
                cursor="hand2",
            )

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._pressed = False
        self.configure(
            cursor="hand2" if enabled else "arrow",
            fg=COLORS["text"] if enabled else COLORS["muted"],
        )
        if not enabled and self._normal_img is not None:
            self.configure(image=self._normal_img)

    def _on_enter(self, _evt: Any) -> None:
        self._hovered = True
        if not self._enabled:
            return
        if self._hover_img is not None:
            self.configure(image=self._hover_img)
        else:
            self.configure(bg=COLORS["border"])

    def _on_leave(self, _evt: Any) -> None:
        self._hovered = False
        self._pressed = False
        if self._normal_img is not None:
            self.configure(image=self._normal_img)
        else:
            self.configure(bg=COLORS["card_alt"])

    def _on_press(self, _evt: Any) -> None:
        if not self._enabled:
            return
        self._pressed = True
        if self._press_img is not None:
            self.configure(image=self._press_img)
        else:
            self.configure(bg=COLORS["bg"])

    def _on_release(self, evt: Any) -> None:
        if not self._enabled or not self._pressed:
            return
        self._pressed = False
        # Restore plate state immediately
        if self._hovered and self._hover_img is not None:
            self.configure(image=self._hover_img)
        elif self._normal_img is not None:
            self.configure(image=self._normal_img)
        else:
            self.configure(bg=COLORS["card_alt"])

        # Only fire if mouse released within the button's bounds (standard native Windows button feel)
        if 0 <= evt.x <= self.winfo_width() and 0 <= evt.y <= self.winfo_height():
            if self._command:
                try:
                    self._command()
                except Exception as exc:
                    log_exception(f"Button '{self._label_text}' click error", exc)
                    try:
                        messagebox.showwarning(
                            "Action Notice",
                            f"Could not run '{self._label_text}':\n\n{exc}",
                            parent=self.winfo_toplevel(),
                        )
                    except Exception:
                        pass


def _install_global_mousewheel(root: tk.Misc) -> None:
    """Single clean root-level mousewheel handler: ALWAYS scrolls the visible ScrollableFrame under cursor,
    never gets stuck on hidden tabs, and lets tk.Text / Comboboxes scroll normally!"""
    top = root.winfo_toplevel()
    tid = id(top)
    if tid in _WHEEL_INSTALLED_ROOTS:
        return
    _WHEEL_INSTALLED_ROOTS.add(tid)

    def _handle_wheel(evt: Any) -> None:
        try:
            target = top.winfo_containing(evt.x_root, evt.y_root)
        except Exception:
            target = getattr(evt, "widget", None)
        cur = target
        while cur is not None:
            # Let scrollable text logs & listboxes handle their own wheel scrolling
            if isinstance(cur, (tk.Text, tk.Listbox)):
                return
            if isinstance(cur, ScrollableFrame) and cur.winfo_ismapped():
                cur.scroll_by_event(evt)
                return
            cur = getattr(cur, "master", None)

    top.bind_all("<MouseWheel>", _handle_wheel, add="+")
    top.bind_all("<Button-4>", _handle_wheel, add="+")
    top.bind_all("<Button-5>", _handle_wheel, add="+")


class ScrollableFrame(tk.Frame):
    """High-speed, zero-lag scrollable container with coalesced scrollregion updates & smart wheel routing."""

    def __init__(self, parent: tk.Misc, bg: str = COLORS["bg"]) -> None:
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=px(20))
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Obsidian.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=bg)

        self._win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")

        self._sr_job: str | None = None
        self._last_cw = 0
        self.inner.bind("<Configure>", self._schedule_scrollregion)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        _install_global_mousewheel(self)

    def _schedule_scrollregion(self, _evt: Any = None) -> None:
        if self._sr_job is None:
            self._sr_job = self.after_idle(self._update_scrollregion)

    def _update_scrollregion(self) -> None:
        self._sr_job = None
        if not self.winfo_exists():
            return
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)

    def _on_canvas_configure(self, evt: Any) -> None:
        w = int(evt.width)
        if w > 20 and abs(w - self._last_cw) >= 2:
            self._last_cw = w
            self.canvas.itemconfigure(self._win_id, width=w)
            self._schedule_scrollregion()

    def scroll_to_top(self) -> None:
        try:
            self.canvas.yview_moveto(0.0)
        except Exception:
            pass

    def scroll_by_event(self, evt: Any) -> None:
        bbox = self.canvas.bbox("all")
        if not bbox or (bbox[3] - bbox[1]) <= self.canvas.winfo_height():
            return
        if getattr(evt, "delta", 0):
            # Smooth native 3-step (60px) scroll per notch
            steps = int(-1 * (evt.delta / 120)) * 3
            if steps == 0:
                steps = -3 if evt.delta > 0 else 3
            self.canvas.yview_scroll(steps, "units")
        elif getattr(evt, "num", 0) == 4:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(evt, "num", 0) == 5:
            self.canvas.yview_scroll(3, "units")


def make_card(parent: tk.Misc, title: str = "", subtitle: str = "") -> tk.Frame:
    outer = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
    outer.pack(fill="x", padx=px(14), pady=(0, px(12)))
    body = tk.Frame(outer, bg=COLORS["card"])
    body.pack(fill="x", padx=px(14), pady=px(12))
    if title:
        AutoWrapLabel(body, text=title, font=FONTS["h2"], fg=COLORS["text"], bg=COLORS["card"]).pack(fill="x")
    if subtitle:
        AutoWrapLabel(body, text=subtitle, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"]).pack(fill="x", pady=(2, px(8)))
    return body


def make_section_banner(parent: tk.Misc, ctx: AppContext, emblem_key: str, title: str, subtitle: str) -> tk.Frame:
    wrap = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
    wrap.pack(fill="x", padx=px(14), pady=(px(12), px(12)))

    bg_plate = ctx.images.get_cached("banner_section.png")
    if bg_plate is not None:
        bg_lbl = tk.Label(wrap, image=bg_plate, bg=COLORS["card"], bd=0)
        bg_lbl.place(x=0, y=0, relwidth=1, relheight=1)

    content = tk.Frame(wrap, bg=COLORS["bg"])
    content.pack(fill="x", padx=px(10), pady=px(10))

    emblem = ctx.images.get_emblem(emblem_key, 56)
    if emblem is not None:
        tk.Label(content, image=emblem, bg=COLORS["bg"], bd=0).pack(side="left", padx=(px(4), px(12)), pady=px(2))

    text_col = tk.Frame(content, bg=COLORS["bg"])
    text_col.pack(side="left", fill="both", expand=True, padx=(0, px(8)), pady=px(2))
    AutoWrapLabel(text_col, text=title, font=FONTS["h1"], fg=COLORS["text"], bg=COLORS["bg"]).pack(fill="x")
    AutoWrapLabel(text_col, text=subtitle, font=FONTS["small"], fg=COLORS["cyan"], bg=COLORS["bg"]).pack(fill="x", pady=(2, 0))
    return wrap


class TweakRow(tk.Frame):
    """Standard reversible tweak row with live ACTIVE/OFF pill, auto-wrapping text, and exact-fit 1-click Undo."""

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

        right = tk.Frame(self, bg=COLORS["card_alt"])
        right.pack(side="right", padx=px(10), pady=px(8))
        ObsidianButton(right, "Enable", on_enable, ctx.images, variant="cyan", size="sm").pack(side="left", padx=(0, 6))
        ObsidianButton(right, "Undo", on_undo, ctx.images, variant="steel", size="sm").pack(side="left")

        left = tk.Frame(self, bg=COLORS["card_alt"])
        left.pack(side="left", fill="both", expand=True, padx=(px(10), px(6)), pady=px(8))

        top = tk.Frame(left, bg=COLORS["card_alt"])
        top.pack(fill="x")
        self.pill = tk.Label(top, text=off_label, font=FONTS["small_b"], fg=COLORS["bg"], bg=COLORS["muted"], padx=7, pady=1)
        self.pill.pack(side="left", padx=(0, 8))
        AutoWrapLabel(top, text=title, font=FONTS["body_b"], fg=COLORS["text"], bg=COLORS["card_alt"]).pack(side="left", fill="x", expand=True)

        AutoWrapLabel(left, text=plain_desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card_alt"]).pack(fill="x", pady=(3, 0))
        self.tech_lbl = AutoWrapLabel(left, text=f"Tech: {tech_desc}", font=FONTS["mono"], fg=COLORS["cyan"], bg=COLORS["card_alt"])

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

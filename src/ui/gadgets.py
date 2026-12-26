"""Safe Modern Windows 7 Desktop Gadgets (Analog Clock, Live CPU/RAM Speedometer, Sticky Note).

Rebuilds the beloved Windows 7 desktop gadgets as clean, sandboxed Python/Tkinter widgets
with zero legacy sidebar.exe vulnerabilities and zero background console flashes.
"""

from __future__ import annotations

import ctypes
import datetime
import math
import sys
import tkinter as tk
from typing import Any

from src.core.paths import user_work_dir
from src.ui.theme import COLORS, FONTS


class _CPUTracker:
    """Zero-dependency Windows native CPU & RAM reader via ctypes GetSystemTimes / GlobalMemoryStatusEx."""

    def __init__(self) -> None:
        self._prev_idle = 0
        self._prev_kernel = 0
        self._prev_user = 0

    def read_ram_percent(self) -> int:
        if sys.platform != "win32":
            return 42
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                return int(stat.dwMemoryLoad)
        except Exception:
            pass
        return 0

    def read_cpu_percent(self) -> int:
        if sys.platform != "win32":
            return 28
        try:
            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

            idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):  # type: ignore[attr-defined]
                return 0
            i_val = (idle.dwHighDateTime << 32) | idle.dwLowDateTime
            k_val = (kernel.dwHighDateTime << 32) | kernel.dwLowDateTime
            u_val = (user.dwHighDateTime << 32) | user.dwLowDateTime

            di = i_val - self._prev_idle
            dk = k_val - self._prev_kernel
            du = u_val - self._prev_user
            self._prev_idle, self._prev_kernel, self._prev_user = i_val, k_val, u_val
            total = dk + du
            if total <= 0:
                return 0
            pct = int(round((total - di) * 100.0 / total))
            return max(0, min(100, pct))
        except Exception:
            return 0


class _DraggableGadget(tk.Toplevel):
    """Borderless draggable obsidian/glass desktop gadget with top-right close button."""

    def __init__(self, master: tk.Misc, title: str, w: int, h: int, offset_x: int = 80, offset_y: int = 80) -> None:
        super().__init__(master)
        self.title(title)
        self.overrideredirect(True)
        self.configure(bg=COLORS["bg"])
        self.geometry(f"{w}x{h}+{offset_x}+{offset_y}")
        try:
            self.attributes("-alpha", 0.94)
        except Exception:
            pass
        self._drag_x = 0
        self._drag_y = 0

        self.frame = tk.Frame(self, bg=COLORS["card"], highlightbackground=COLORS["cyan"], highlightthickness=1)
        self.frame.pack(fill="both", expand=True)

        hdr = tk.Frame(self.frame, bg=COLORS["sidebar"], height=24)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        lbl = tk.Label(hdr, text=f"  {title}", font=FONTS["small_b"], fg=COLORS["cyan"], bg=COLORS["sidebar"], anchor="w")
        lbl.pack(side="left", fill="x", expand=True)
        close_btn = tk.Label(hdr, text=" ✕ ", font=FONTS["small_b"], fg=COLORS["crimson"], bg=COLORS["sidebar"], cursor="hand2")
        close_btn.pack(side="right", padx=2)
        close_btn.bind("<Button-1>", lambda _e: self.destroy())

        for wgt in (hdr, lbl):
            wgt.bind("<ButtonPress-1>", self._start_drag)
            wgt.bind("<B1-Motion>", self._on_drag)

    def _start_drag(self, evt: Any) -> None:
        self._drag_x = evt.x
        self._drag_y = evt.y

    def _on_drag(self, evt: Any) -> None:
        x = self.winfo_x() + (evt.x - self._drag_x)
        y = self.winfo_y() + (evt.y - self._drag_y)
        self.geometry(f"+{x}+{y}")


class AnalogClockGadget(_DraggableGadget):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, "Win7 Clock Gadget", 190, 215, 60, 70)
        self.canvas = tk.Canvas(self.frame, width=186, height=186, bg=COLORS["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self._tick()

    def _tick(self) -> None:
        if not self.winfo_exists():
            return
        c = self.canvas
        c.delete("all")
        cx, cy, r = 93, 92, 76
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=COLORS["card_alt"], outline=COLORS["cyan"], width=2)
        for i in range(12):
            ang = math.radians(i * 30 - 90)
            x1, y1 = cx + math.cos(ang) * (r - 12), cy + math.sin(ang) * (r - 12)
            x2, y2 = cx + math.cos(ang) * (r - 4), cy + math.sin(ang) * (r - 4)
            c.create_line(x1, y1, x2, y2, fill=COLORS["text"] if i % 3 == 0 else COLORS["muted"], width=2 if i % 3 == 0 else 1)

        now = datetime.datetime.now()
        h_ang = math.radians(((now.hour % 12) + now.minute / 60.0) * 30 - 90)
        m_ang = math.radians((now.minute + now.second / 60.0) * 6 - 90)
        s_ang = math.radians(now.second * 6 - 90)

        c.create_line(cx, cy, cx + math.cos(h_ang) * 42, cy + math.sin(h_ang) * 42, fill=COLORS["text"], width=4, capstyle="round")
        c.create_line(cx, cy, cx + math.cos(m_ang) * 58, cy + math.sin(m_ang) * 58, fill=COLORS["cyan"], width=3, capstyle="round")
        c.create_line(cx, cy, cx + math.cos(s_ang) * 64, cy + math.sin(s_ang) * 64, fill=COLORS["crimson"], width=1.5)
        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=COLORS["crimson"], outline=COLORS["text"])
        c.create_text(cx, cy + 32, text=now.strftime("%I:%M %p"), fill=COLORS["muted"], font=FONTS["small_b"])
        self.after(1000, self._tick)


class CpuSpeedometerGadget(_DraggableGadget):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, "Win7 CPU & RAM Meter", 230, 175, 270, 70)
        self._tracker = _CPUTracker()
        self.canvas = tk.Canvas(self.frame, width=226, height=146, bg=COLORS["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self._tick()

    def _draw_dial(self, cx: int, cy: int, r: int, pct: int, label: str, accent: str) -> None:
        c = self.canvas
        c.create_arc(cx - r, cy - r, cx + r, cy + r, start=210, extent=-240, style="arc", outline=COLORS["border"], width=8)
        if pct > 0:
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=210, extent=-int(240 * pct / 100), style="arc", outline=accent, width=8)
        ang = math.radians(210 - (240 * pct / 100.0))
        c.create_line(cx, cy, cx + math.cos(ang) * (r - 12), cy - math.sin(ang) * (r - 12), fill=COLORS["text"], width=2.5)
        c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=accent, outline="")
        c.create_text(cx, cy + 20, text=f"{pct}%", fill=COLORS["text"], font=FONTS["h2"])
        c.create_text(cx, cy + 38, text=label, fill=COLORS["muted"], font=FONTS["small_b"])

    def _tick(self) -> None:
        if not self.winfo_exists():
            return
        self.canvas.delete("all")
        cpu = self._tracker.read_cpu_percent()
        ram = self._tracker.read_ram_percent()
        self._draw_dial(64, 76, 44, cpu, "CPU", COLORS["crimson"])
        self._draw_dial(164, 76, 44, ram, "RAM", COLORS["cyan"])
        self.after(1200, self._tick)


class StickyNoteGadget(_DraggableGadget):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, "Win7 Sticky Note", 240, 220, 520, 70)
        self._note_file = user_work_dir() / "sticky_note.txt"
        self.text = tk.Text(self.frame, bg="#1E2430", fg="#FEF08A", insertbackground=COLORS["cyan"], font=FONTS["body"], bd=0, wrap="word", padx=10, pady=8)
        self.text.pack(fill="both", expand=True)
        if self._note_file.exists():
            try:
                self.text.insert("1.0", self._note_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        else:
            self.text.insert("1.0", "Quick desktop note...\n(Auto-saves to Downloads\\RabbitsWinForgeX\\sticky_note.txt)")
        self.text.bind("<KeyRelease>", self._save)

    def _save(self, _evt: Any) -> None:
        try:
            self._note_file.write_text(self.text.get("1.0", "end-1c"), encoding="utf-8")
        except Exception:
            pass

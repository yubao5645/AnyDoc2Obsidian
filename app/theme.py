# -*- coding: utf-8 -*-
"""统一视觉主题：深色圆角风格（参考 Jithub 界面）。

只负责外观组件与配色，不改动任何业务逻辑。
"""
from __future__ import annotations

import ctypes
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import Toplevel

# ---------------------------------------------------------------- 配色
BG = "#111318"            # 窗口底色 / 最深层
BG_MAIN = "#161920"       # 内容区底色
SURFACE = "#1d212a"       # 卡片表面
SURFACE_2 = "#242936"     # 输入框 / 次级控件
SURFACE_HOVER = "#2c3343"
BORDER = "#2c323f"
BORDER_SOFT = "#252b36"

TEXT = "#edf1f8"
TEXT_MUTED = "#9aa4ba"
TEXT_DIM = "#6c768d"

ACCENT = "#4d7cfe"
ACCENT_HOVER = "#6290ff"
ACCENT_DARK = "#375fd0"
ACCENT_SOFT = "#283657"
ACCENT_SOFT_HOVER = "#32446d"
ACCENT_TEXT = "#a9c4ff"

WHITE_BTN = "#f4f7fd"
WHITE_BTN_HOVER = "#ffffff"
WHITE_BTN_TEXT = "#151b28"

SUCCESS = "#6bd6a8"
DANGER = "#ff7b89"
WARNING = "#ffbe6b"
LOG_BG = "#141820"

FONT_UI = "Microsoft YaHei UI"
FONT_MONO = "Consolas"


def font(size: int = 10, bold: bool = False, mono: bool = False) -> tuple:
    return (FONT_MONO if mono else FONT_UI, size,
            "bold" if bold else "normal")


def enable_dpi_awareness() -> None:
    """让高分屏下的字体与圆角更清晰。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def apply_dark_titlebar(window) -> None:
    """Windows 下使用深色原生标题栏，避免白色标题栏破坏整体风格。"""
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        user32.GetAncestor.restype = ctypes.c_void_p
        dwm = ctypes.windll.dwmapi
        dwm.DwmSetWindowAttribute.argtypes = [
            ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint
        ]
        dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        hwnd = user32.GetAncestor(ctypes.c_void_p(int(window.winfo_id())), 2)
        dark = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        # Win11 标题栏与边框配色（0x00BBGGRR）
        caption = ctypes.c_int(0x00181316)
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption))
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(caption), ctypes.sizeof(caption))
    except Exception:
        pass


# ---------------------------------------------------------------- 圆角绘制
def _fill_round(canvas: tk.Canvas, x0: int, y0: int, x1: int, y1: int,
                r: int, color: str) -> None:
    if x1 <= x0 or y1 <= y0:
        return
    if r <= 0:
        canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")
        return
    d = 2 * r
    canvas.create_rectangle(x0 + r, y0, x1 - r, y1, fill=color, outline="")
    canvas.create_rectangle(x0, y0 + r, x1, y1 - r, fill=color, outline="")
    canvas.create_oval(x0, y0, x0 + d, y0 + d, fill=color, outline="")
    canvas.create_oval(x1 - d, y0, x1, y0 + d, fill=color, outline="")
    canvas.create_oval(x0, y1 - d, x0 + d, y1, fill=color, outline="")
    canvas.create_oval(x1 - d, y1 - d, x1, y1, fill=color, outline="")


def round_rect(canvas: tk.Canvas, x0: int, y0: int, x1: int, y1: int,
               radius: int, fill: str, outline: str | None = None,
               width: int = 1) -> None:
    x0, y0, x1, y1 = (int(x0), int(y0), int(x1), int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    r = max(0, min(int(radius), (x1 - x0) // 2, (y1 - y0) // 2))
    if outline and width > 0:
        _fill_round(canvas, x0, y0, x1, y1, r, outline)
        w = int(width)
        _fill_round(canvas, x0 + w, y0 + w, x1 - w, y1 - w,
                    max(0, r - w), fill)
    else:
        _fill_round(canvas, x0, y0, x1, y1, r, fill)


def round_border(canvas: tk.Canvas, x0: int, y0: int, x1: int, y1: int,
                 radius: int, color: str, width: int = 1) -> None:
    """只画圆角描边，不填充内部。"""
    x0, y0, x1, y1 = (int(x0), int(y0), int(x1), int(y1))
    r = max(0, min(int(radius), (x1 - x0) // 2, (y1 - y0) // 2))
    kw = dict(fill=color, width=width)
    canvas.create_line(x0 + r, y0, x1 - r, y0, **kw)
    canvas.create_line(x0 + r, y1, x1 - r, y1, **kw)
    canvas.create_line(x0, y0 + r, x0, y1 - r, **kw)
    canvas.create_line(x1, y0 + r, x1, y1 - r, **kw)
    if r > 0:
        canvas.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r,
                          start=90, extent=90, style="arc", **kw)
        canvas.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r,
                          start=0, extent=90, style="arc", **kw)
        canvas.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1,
                          start=270, extent=90, style="arc", **kw)
        canvas.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1,
                          start=180, extent=90, style="arc", **kw)


def _parent_bg(master) -> str:
    try:
        return master.cget("bg")
    except Exception:
        return BG_MAIN


class Card(tk.Frame):
    """带圆角、细边框的容器；子控件放在 .body 中。"""

    def __init__(self, master, fill: str = SURFACE, border: str = BORDER,
                 radius: int = 12, pad: int | None = None, **kw):
        transparent = _parent_bg(master)
        super().__init__(master, bg=transparent, **kw)
        self._fill = fill
        self._border = border
        self._radius = radius
        self._pad = radius if pad is None else pad

        self.canvas = tk.Canvas(self, bg=transparent, highlightthickness=0,
                                bd=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.canvas.bind("<Configure>", self._redraw)

        self.body = tk.Frame(self, bg=fill, highlightthickness=0)
        self.body.place(x=self._pad, y=self._pad, relwidth=1, relheight=1,
                        width=-2 * self._pad, height=-2 * self._pad)
        self.canvas.lower(self.body)

    def _redraw(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.canvas.delete("all")
        round_rect(self.canvas, 0, 0, w - 1, h - 1, self._radius,
                   self._fill, self._border, 1)

    def set_highlight(self, active: bool) -> None:
        self._border = ACCENT if active else BORDER
        self._redraw()


class RoundedButton(tk.Canvas):
    """可圆角、悬停/禁用态的按钮，接口与 ttk.Button 基本一致。"""

    STYLES = {
        # (普通填充, 悬停填充, 文字色, 边框)
        "primary":  (WHITE_BTN, WHITE_BTN_HOVER, WHITE_BTN_TEXT, WHITE_BTN),
        "accent":   (ACCENT, ACCENT_HOVER, "#ffffff", ACCENT),
        "secondary": (ACCENT_SOFT, ACCENT_SOFT_HOVER, ACCENT_TEXT, "#33466f"),
        "ghost":    (SURFACE_2, SURFACE_HOVER, TEXT, BORDER),
        "disabled": (SURFACE_2, SURFACE_2, TEXT_DIM, BORDER_SOFT),
    }

    def __init__(self, master, text: str = "", command=None,
                 style: str = "ghost", width: int | None = None,
                 height: int = 34, padx: int = 15, radius: int = 8,
                 font_tuple: tuple | None = None, state: str = "normal",
                 **kw):
        self._text = text
        self._command = command
        self._style = style
        self._state = state
        self._hover = False
        self._pressed = False
        self._height = int(height)
        self._padx = int(padx)
        self._radius = int(radius)
        self._font = font_tuple or font(10, bold=True)

        measured = tkfont.Font(font=self._font).measure(text) + 2 * self._padx
        w = int(width) if width else max(measured, 58)
        super().__init__(master, width=w, height=self._height,
                         bg=_parent_bg(master), highlightthickness=0,
                         bd=0, takefocus=1, **kw)
        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<KeyPress-space>", self._on_key)
        self.bind("<KeyPress-Return>", self._on_key)
        self._redraw()

    def _palette(self) -> tuple[str, str, str, str]:
        if self._state == "disabled":
            return self.STYLES["disabled"]
        return self.STYLES.get(self._style, self.STYLES["ghost"])

    def _redraw(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        fill, hover_fill, fg, border = self._palette()
        bg = hover_fill if (self._hover and self._state == "normal") else fill
        if self._pressed and self._state == "normal" and self._style in ("primary", "accent"):
            bg = ACCENT_DARK if self._style == "accent" else "#dfe6f4"
        self.delete("all")
        round_rect(self, 0, 0, w - 1, h - 1, self._radius, bg, border, 1)
        self.create_text(w // 2, h // 2, text=self._text, font=self._font,
                         fill=fg, anchor="center")

    def _on_enter(self, _event=None) -> None:
        self._hover = True
        self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hover = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event=None) -> None:
        if self._state == "normal":
            self._pressed = True
            self._redraw()

    def _on_release(self, event=None) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self._redraw()
        if (self._state == "normal" and was_pressed and self._command
                and event is not None
                and 0 <= event.x < self.winfo_width()
                and 0 <= event.y < self.winfo_height()):
            self._command()

    def _on_key(self, _event=None) -> None:
        if self._state == "normal" and self._command:
            self._command()
        return "break"

    def configure(self, **kw) -> None:
        changed = False
        if "text" in kw:
            self._text = kw.pop("text")
            measured = tkfont.Font(font=self._font).measure(self._text) + 2 * self._padx
            self["width"] = max(measured, 58)
            changed = True
        if "state" in kw:
            self._state = kw.pop("state")
            self.configure(cursor="hand2" if self._state == "normal" else "arrow")
            changed = True
        if "command" in kw:
            self._command = kw.pop("command")
        if "style" in kw:
            self._style = kw.pop("style")
            changed = True
        if kw:
            super().configure(**kw)
        if changed:
            self._redraw()

    config = configure


class EntryCard(tk.Frame):
    """深色圆角输入框。"""

    def __init__(self, master, textvariable=None, height: int = 38,
                 radius: int = 9, **kw):
        super().__init__(master, bg=_parent_bg(master), height=height, **kw)
        self._radius = radius
        self._focused = False
        self.canvas = tk.Canvas(self, bg=_parent_bg(master),
                                highlightthickness=0, bd=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.canvas.bind("<Configure>", self._redraw)
        self.entry = tk.Entry(
            self, textvariable=textvariable, bg=SURFACE_2, fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=0, font=font(10),
            selectbackground=ACCENT_SOFT, selectforeground="#ffffff",
        )
        self.entry.place(x=12, y=6, relwidth=1, relheight=1,
                         width=-24, height=-12)
        self.entry.bind("<FocusIn>", self._on_focus)
        self.entry.bind("<FocusOut>", self._on_blur)
        self.canvas.lower(self.entry)
        self._redraw()

    def _redraw(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.canvas.delete("all")
        round_rect(self.canvas, 0, 0, w - 1, h - 1, self._radius,
                   SURFACE_2, ACCENT if self._focused else BORDER, 1)

    def _on_focus(self, _event=None) -> None:
        self._focused = True
        self._redraw()

    def _on_blur(self, _event=None) -> None:
        self._focused = False
        self._redraw()

    def configure(self, **kw) -> None:
        if "state" in kw:
            self.entry.configure(state=kw.pop("state"))
        if kw:
            super().configure(**kw)

    config = configure


class CheckPill(tk.Canvas):
    """与 BooleanVar 绑定的圆角复选框。"""

    def __init__(self, master, text: str, variable: tk.BooleanVar,
                 command=None, font_tuple: tuple | None = None,
                 height: int = 28, **kw):
        self._text = text
        self._var = variable
        self._command = command
        self._font = font_tuple or font(10)
        self._hover = False
        self._state = "normal"
        width = 20 + tkfont.Font(font=self._font).measure(text) + 12
        super().__init__(master, width=width, height=height,
                         bg=_parent_bg(master), highlightthickness=0, bd=0,
                         cursor="hand2", **kw)
        self._trace = variable.trace_add("write", lambda *_: self._redraw())
        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", self._on_click)
        self._redraw()

    def _set_hover(self, value: bool) -> None:
        self._hover = value
        self._redraw()

    def configure(self, **kw) -> None:
        if "state" in kw:
            self._state = kw.pop("state")
            self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        if kw:
            super().configure(**kw)
        self._redraw()

    config = configure

    def _redraw(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.delete("all")
        box = 16
        y = (h - box) // 2
        checked = bool(self._var.get())
        disabled = self._state == "disabled"
        if checked:
            round_rect(self, 0, y, box, y + box, 4,
                       ACCENT if not disabled else "#3a4d78",
                       ACCENT if not disabled else "#44567e", 1)
            self.create_line(4, y + 8, 7, y + 11, 12, y + 4,
                             fill="#ffffff" if not disabled else "#8a97b2",
                             width=2, capstyle="round", joinstyle="round")
        else:
            round_rect(self, 0, y, box, y + box, 4,
                       SURFACE_HOVER if (self._hover and not disabled) else SURFACE_2,
                       BORDER, 1)
        label_color = TEXT_DIM if disabled else (TEXT if checked else TEXT_MUTED)
        self.create_text(box + 8, h // 2, text=self._text, anchor="w",
                         font=self._font, fill=label_color)

    def _on_click(self, _event=None) -> None:
        if self._state == "disabled":
            return
        self._var.set(not self._var.get())
        if self._command:
            self._command()


class RoundedProgress(tk.Canvas):
    """深色圆角进度条，兼容 ttk.Progressbar 的 value/maximum 用法。"""

    def __init__(self, master, height: int = 8, **kw):
        super().__init__(master, height=height, bg=_parent_bg(master),
                         highlightthickness=0, bd=0, **kw)
        self._value = 0.0
        self._maximum = 100.0
        self.bind("<Configure>", self._redraw)

    def configure(self, **kw) -> None:
        if "value" in kw:
            self._value = float(kw.pop("value"))
        if "maximum" in kw:
            self._maximum = max(float(kw.pop("maximum")), 0.001)
        if kw:
            super().configure(**kw)
        self._redraw()

    config = configure

    def __getitem__(self, key: str):
        if key == "value":
            return self._value
        if key == "maximum":
            return self._maximum
        return super().__getitem__(key)

    def _redraw(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.delete("all")
        round_rect(self, 0, 0, w - 1, h - 1, h // 2, "#252b37")
        ratio = max(0.0, min(1.0, self._value / self._maximum))
        if ratio > 0:
            end = max(h, int((w - 1) * ratio))
            round_rect(self, 0, 0, end, h - 1, h // 2, ACCENT)


def scrollbar(master, orient: str = "vertical") -> tk.Scrollbar:
    return tk.Scrollbar(
        master, orient=orient, command=lambda *_: None,
        bg="#2c3343", activebackground="#3c465c", troughcolor=BG_MAIN,
        highlightthickness=0, borderwidth=0, relief="flat", width=8,
    )


# ---------------------------------------------------------------- 图片生成
def make_app_icon():
    """生成蓝色圆角应用图标，与参考图左侧 Logo 风格一致。"""
    try:
        from PIL import Image, ImageDraw, ImageTk

        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        for y in range(4, 60):
            t = (y - 4) / 56.0
            r = int(0x5b * (1 - t) + 0x35 * t)
            g = int(0x8a * (1 - t) + 0x5c * t)
            b = int(0xff * (1 - t) + 0xd8 * t)
            draw.line((4, y, 60, y), fill=(r, g, b, 255))
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle((4, 4, 60, 60), radius=14, fill=255)
        img.putalpha(mask)
        d = ImageDraw.Draw(img)
        # 文档折角 + 转换箭头
        d.rounded_rectangle((18, 15, 42, 49), radius=4, outline=(255, 255, 255, 235), width=3)
        d.line((23, 25, 37, 25), fill=(255, 255, 255, 235), width=3)
        d.line((23, 32, 33, 32), fill=(255, 255, 255, 235), width=3)
        d.line((30, 45, 46, 29), fill=(255, 255, 255, 255), width=3)
        d.line((40, 29, 46, 29, 46, 35), fill=(255, 255, 255, 255), width=3)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None


def make_hero_pil(width: int = 900, height: int = 172):
    """生成深色黄昏山景横幅（纯代码绘制，无需外部素材）。"""
    try:
        from PIL import Image, ImageDraw

        w, h = max(width, 320), max(height, 120)
        img = Image.new("RGB", (w, h))
        px = img.load()
        # 天空渐变：顶部深蓝 -> 右侧暖霞
        for y in range(h):
            ty = y / h
            for x in range(w):
                tx = x / w
                warm = max(0.0, min(1.0, (tx - 0.28) * 1.35)) * max(0.0, 1 - abs(ty - 0.45) * 1.7)
                r = int(13 + 20 * ty + 196 * warm)
                g = int(23 + 36 * ty + 122 * warm)
                b = int(52 + 58 * ty + 48 * warm)
                px[x, y] = (min(r, 255), min(g, 255), min(b, 255))
        d = ImageDraw.Draw(img, "RGBA")

        # 落日与光晕
        sx, sy, sr = int(w * 0.72), int(h * 0.47), int(h * 0.11)
        for k in range(5, 0, -1):
            rad = sr + k * int(h * 0.065)
            alpha = int(11 + (5 - k) * 5)
            d.ellipse((sx - rad, sy - rad, sx + rad, sy + rad),
                      fill=(255, 214, 160, alpha))
        d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr),
                  fill=(255, 238, 205, 215))

        # 远山、中景山、近景山脊
        def ridge(base_y, amplitude, phase, color, seed=1.0):
            pts = [(0, h)]
            for x in range(0, w + 8, 8):
                t = x / w
                y = (base_y
                     - amplitude * abs((t * 3.1 * seed + phase) % 2 - 1)
                     - amplitude * 0.35 * abs((t * 7.3 * seed + phase) % 2 - 1)
                     + amplitude * 0.18)
                pts.append((x, int(y)))
            pts.append((w, h))
            d.polygon(pts, fill=color)

        ridge(h * 0.67, h * 0.30, 0.35, (92, 96, 148, 165), 1.0)
        ridge(h * 0.76, h * 0.28, 0.90, (48, 60, 105, 225), 1.3)
        ridge(h * 0.88, h * 0.22, 0.20, (17, 28, 54, 250), 1.7)

        # 湖面与微光
        lake_y = int(h * 0.83)
        d.rectangle((0, lake_y, w, h), fill=(14, 26, 50, 175))
        for i in range(18):
            yy = lake_y + 3 + i * max(1, (h - lake_y) // 18)
            half = max(8, int((28 - i) * h / 120))
            d.line((sx - half, yy, sx + half, yy),
                   fill=(255, 214, 165, max(8, 55 - i * 3)), width=1)

        # 左侧压暗，保证文字可读
        for x in range(int(w * 0.68)):
            alpha = int(150 * (1 - x / (w * 0.68)) ** 1.4)
            d.line((x, 0, x, h), fill=(10, 15, 30, alpha))

        # 圆角裁切
        img = img.convert("RGBA")
        mask = Image.new("L", (w, h), 0)
        try:
            r = int(h * 0.095)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1),
                                                   radius=r, fill=255)
        except Exception:
            ImageDraw.Draw(mask).rectangle((0, 0, w - 1, h - 1), fill=255)
        img.putalpha(mask)
        return img
    except Exception:
        return None


# ---------------------------------------------------------------- 对话框
def show_message(title: str, message: str, kind: str = "info", master=None) -> None:
    """深色提示弹窗，替代系统白色 messagebox。"""
    parent = master
    win = Toplevel(parent)
    win.title(title)
    win.configure(bg=BG_MAIN)
    win.resizable(False, False)
    if parent is not None:
        win.transient(parent)
    win.update_idletasks()
    apply_dark_titlebar(win)

    card = Card(win, fill=SURFACE, border=BORDER, radius=14, pad=14)
    card.pack(fill="both", expand=True, padx=14, pady=14)
    body = card.body

    colors = {"info": ACCENT, "warning": WARNING, "error": DANGER}
    dot = colors.get(kind, ACCENT)
    head = tk.Frame(body, bg=SURFACE)
    head.pack(fill="x", pady=(2, 10))
    dot_c = tk.Canvas(head, width=10, height=10, bg=SURFACE,
                      highlightthickness=0, bd=0)
    dot_c.pack(side="left")
    dot_c.create_oval(0, 0, 10, 10, fill=dot, outline="")
    tk.Label(head, text=title, bg=SURFACE, fg=TEXT,
             font=font(12, bold=True)).pack(side="left", padx=(8, 0))
    tk.Label(body, text=message, bg=SURFACE, fg=TEXT_MUTED,
             font=font(10), justify="left", wraplength=400,
             anchor="w").pack(fill="x", pady=(0, 16))

    btns = tk.Frame(body, bg=SURFACE)
    btns.pack(fill="x")
    btn = RoundedButton(btns, text="确定", style="primary", height=34,
                        padx=22, command=win.destroy)
    btn.pack(side="right")
    win.bind("<Escape>", lambda _e: win.destroy())
    btn.focus_set()

    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    if parent is not None:
        try:
            x = parent.winfo_rootx() + max((parent.winfo_width() - w) // 2, 0)
            y = parent.winfo_rooty() + max((parent.winfo_height() - h) // 2, 0)
        except Exception:
            x = (win.winfo_screenwidth() - w) // 2
            y = (win.winfo_screenheight() - h) // 2
    else:
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
    win.geometry(f"+{x}+{y}")
    win.grab_set()
    win.wait_window(win)


def show_info(title: str, message: str, master=None) -> None:
    show_message(title, message, "info", master)


def show_warning(title: str, message: str, master=None) -> None:
    show_message(title, message, "warning", master)


def show_error(title: str, message: str, master=None) -> None:
    show_message(title, message, "error", master)

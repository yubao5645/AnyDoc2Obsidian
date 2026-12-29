# -*- coding: utf-8 -*-
"""悬浮球 + 悬浮版应用入口。

悬浮版 = 原转换窗口 + 一个常驻桌面的可拖动悬浮球：
  - 点主窗口的 X 或「收起到悬浮球」→ 主窗口隐藏，只剩悬浮球
  - 点悬浮球 → 主窗口回来
  - 右键悬浮球 → 打开窗口 / 选择文件夹 / 退出

视觉风格与 app/theme.py 保持统一。
"""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog

from . import theme as T


class FloatBall:
    """桌面悬浮球（蓝色圆角方块，可拖动、置顶）。"""

    SIZE = 64

    def __init__(self, root: tk.Tk, app):
        self.root = root
        self.app = app

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        try:
            self.win.attributes("-alpha", 0.96)
        except tk.TclError:
            pass

        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(
            f"{self.SIZE}x{self.SIZE}+{sw - self.SIZE - 36}+{sh - self.SIZE - 140}"
        )

        # Windows 下把圆角四角做成透明
        self.trans: str | None = "#00FF00"
        try:
            self.win.attributes("-transparentcolor", self.trans)
        except tk.TclError:
            self.trans = None

        self.canvas = tk.Canvas(
            self.win, width=self.SIZE, height=self.SIZE,
            highlightthickness=0, background=self.trans,
        )
        self.canvas.pack()
        self._draw()

        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<Button-3>", self._menu)

        self._press_root: tuple[int, int] | None = None
        self._moved = False

    def _draw(self) -> None:
        import math

        s = self.SIZE
        c = self.canvas
        c.delete("all")
        # 蓝色渐变圆角方块（与界面 Logo 一致），逐行裁切出圆角
        top, bottom, rad = 4, s - 4, 14
        for y in range(top, bottom):
            t = (y - top) / (bottom - top)
            r = int(0x5b * (1 - t) + 0x35 * t)
            g = int(0x8a * (1 - t) + 0x5c * t)
            b = int(0xff * (1 - t) + 0xd8 * t)
            dy = 0.0
            if y < top + rad:
                dy = (top + rad) - y
            elif y > bottom - rad:
                dy = y - (bottom - rad)
            inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy)) if dy else 0.0
            c.create_line(top + inset, y, bottom - inset, y,
                          fill=f"#{r:02x}{g:02x}{b:02x}")
        T.round_border(c, top, top, bottom - 1, bottom - 1, rad, "#7ea2ff", 1)
        c.create_text(s // 2, s // 2 - 3, text="转", fill="#FFFFFF",
                      font=T.font(22, bold=True), anchor="center")
        # 底部小箭头，提示可以点开
        c.create_polygon(s // 2 - 7, s - 16, s // 2 + 7, s - 16, s // 2, s - 8,
                         fill="#FFFFFF", outline="")

    # ----------------------------------------------------------- 拖动 / 点击
    def _press(self, event) -> None:
        self._press_root = (event.x_root, event.y_root)
        self._moved = False

    def _drag(self, event) -> None:
        if self._press_root is None:
            return
        dx = event.x_root - self._press_root[0]
        dy = event.y_root - self._press_root[1]
        if abs(dx) > 4 or abs(dy) > 4:
            self._moved = True
        if self._moved:
            x = self.win.winfo_x() + dx
            y = self.win.winfo_y() + dy
            self.win.geometry(f"+{x}+{y}")
            self._press_root = (event.x_root, event.y_root)

    def _release(self, event) -> None:
        if not self._moved:
            self.toggle()

    def _menu(self, event) -> None:
        menu = tk.Menu(self.win, tearoff=0, bg=T.SURFACE, fg=T.TEXT,
                       activebackground=T.ACCENT_SOFT, activeforeground=T.TEXT,
                       borderwidth=0, relief="flat", font=T.font(9))
        menu.add_command(label="打开转换窗口", command=self.app.show_from_ball)
        menu.add_command(label="选择文件夹…", command=self._pick_folder)
        menu.add_separator()
        menu.add_command(label="退出", command=self._quit)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _pick_folder(self) -> None:
        p = filedialog.askdirectory(title="选择要转换的文件夹")
        if not p:
            return
        from pathlib import Path

        self.app.var_in.set(p)
        self.app.var_out.set(str(Path(p).parent / (Path(p).name + "_obsidian")))
        self.app.show_from_ball()

    def _quit(self) -> None:
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        self.root.destroy()

    # ----------------------------------------------------------- 对外
    def toggle(self) -> None:
        if self.app.is_shown():
            self.app.hide_to_ball()
        else:
            self.app.show_from_ball()

    def show(self) -> None:
        try:
            self.win.deiconify()
            self.win.lift()
        except tk.TclError:
            pass


def run_float_app(initial_path: str | None = None,
                  start_minimized: bool = False) -> None:
    from .gui import ConverterApp, hide_console_window

    T.enable_dpi_awareness()
    hide_console_window()
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    app = ConverterApp(root, initial_path, float_mode=True)
    ball = FloatBall(root, app)
    app.float_ball = ball
    if start_minimized:
        app.hide_to_ball()
    root.mainloop()

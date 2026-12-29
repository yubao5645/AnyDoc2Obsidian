# -*- coding: utf-8 -*-
"""图形界面（tkinter），打包后双击 exe 就是这个窗口。

视觉风格与 app/theme.py 统一管理；功能、页面结构与交互逻辑保持不变。
"""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import filedialog

from . import settings, theme as T
from .converter import SUPPORTED_EXTS, convert_tree

APP_TITLE = "AnyDoc → Obsidian 转换器"
APP_VERSION = "1.0"


class ConverterApp:
    def __init__(self, root: tk.Tk, initial_path: str | None = None,
                 float_mode: bool = False):
        self.root = root
        self.queue: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None
        self.last_out: Path | None = None
        self.float_mode = float_mode
        self.float_ball = None          # 悬浮版时由外部注入 FloatBall
        self.compact = False
        self._geometry_full: str | None = None
        self.run_value_name = "AnyDoc2Obsidian-Float" if float_mode else "AnyDoc2Obsidian"
        self.settings = settings.load()

        root.title(f"{APP_TITLE}  v{APP_VERSION}")
        root.configure(bg=T.BG_MAIN)
        root.geometry("900x680")
        root.minsize(760, 580)
        root.update_idletasks()
        T.apply_dark_titlebar(root)
        root.after(60, lambda: T.apply_dark_titlebar(root))
        self._app_icon = T.make_app_icon()
        if self._app_icon is not None:
            try:
                root.iconphoto(True, self._app_icon)
            except Exception:
                pass

        self._build_ui()
        if initial_path:
            self._apply_initial(initial_path)

        if float_mode:
            # 悬浮版：点关闭(X)不退出，收起到悬浮球
            root.protocol("WM_DELETE_WINDOW", self.hide_to_ball)

        self._poll_queue()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        self.root.option_add("*Font", T.font(10))

        outer = tk.Frame(self.root, bg=T.BG_MAIN, padx=20, pady=(14, 18))
        outer.pack(fill="both", expand=True)

        # 顶部横幅：品牌标识 + 标题 + 说明
        self.header = tk.Frame(outer, bg=T.BG_MAIN, height=174)
        self.header.pack(fill="x", pady=(0, 14))
        self.hero_canvas = tk.Canvas(self.header, bg=T.BG_MAIN,
                                     highlightthickness=0, bd=0)
        self.hero_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._hero_pil = T.make_hero_pil(900, 174)
        self.hero_canvas.bind("<Configure>", self._draw_hero)

        # 输入
        self.row1 = T.Card(outer, fill=T.SURFACE, border=T.BORDER, radius=12)
        self.row1.pack(fill="x", pady=(0, 10))
        tk.Label(self.row1.body, text="输入（文件或文件夹）", bg=T.SURFACE,
                 fg=T.TEXT_MUTED, font=T.font(10), width=18,
                 anchor="w").pack(side="left")
        self.var_in = tk.StringVar()
        self.in_entry = T.EntryCard(self.row1.body, textvariable=self.var_in)
        self.in_entry.pack(side="left", fill="x", expand=True, padx=(8, 10))
        T.RoundedButton(self.row1.body, text="选文件夹",
                        command=self.pick_in_dir, style="secondary").pack(
            side="left", padx=(0, 8))
        T.RoundedButton(self.row1.body, text="选文件",
                        command=self.pick_in_file, style="ghost").pack(side="left")

        # 输出
        self.row2 = T.Card(outer, fill=T.SURFACE, border=T.BORDER, radius=12)
        self.row2.pack(fill="x", pady=(0, 10))
        tk.Label(self.row2.body, text="输出文件夹", bg=T.SURFACE,
                 fg=T.TEXT_MUTED, font=T.font(10), width=18,
                 anchor="w").pack(side="left")
        self.var_out = tk.StringVar()
        self.out_entry = T.EntryCard(self.row2.body, textvariable=self.var_out)
        self.out_entry.pack(side="left", fill="x", expand=True, padx=(8, 10))
        T.RoundedButton(self.row2.body, text="浏览",
                        command=self.pick_out_dir, style="ghost").pack(side="left")

        # 选项
        self.opts = T.Card(outer, fill=T.SURFACE, border=T.BORDER, radius=12)
        self.opts.pack(fill="x", pady=(0, 12))
        self.var_recursive = tk.BooleanVar(value=self.settings.get("recursive", True))
        self.var_overwrite = tk.BooleanVar(value=self.settings.get("overwrite", True))
        T.CheckPill(self.opts.body, "包含子文件夹（按原目录结构输出）",
                    variable=self.var_recursive).pack(side="left", padx=(0, 18))
        T.CheckPill(self.opts.body, "覆盖同名文件",
                    variable=self.var_overwrite).pack(side="left")
        T.RoundedButton(self.opts.body, text="打开输出目录",
                        command=self.open_out_dir, style="ghost").pack(side="right")
        T.RoundedButton(self.opts.body, text="设置",
                        command=self.open_settings, style="ghost").pack(
            side="right", padx=(0, 8))

        # 按钮 + 进度
        self.act = tk.Frame(outer, bg=T.BG_MAIN)
        self.act.pack(fill="x", pady=(0, 10))
        self.btn_run = T.RoundedButton(
            self.act, text="开始转换", command=self.start,
            style="primary", height=38, padx=26, radius=9
        )
        self.btn_run.pack(side="left")
        self.lbl_status = tk.Label(self.act, text="就绪", bg=T.BG_MAIN,
                                   fg=T.TEXT_MUTED, font=T.font(10))
        self.lbl_status.pack(side="left", padx=(14, 0))

        self.btn_compact = T.RoundedButton(
            self.act, text="紧凑窗口", command=self.toggle_compact, style="ghost"
        )
        self.btn_compact.pack(side="right")
        if self.float_mode:
            self.btn_hide = T.RoundedButton(
                self.act, text="收起到悬浮球", command=self.hide_to_ball,
                style="ghost"
            )
            self.btn_hide.pack(side="right", padx=(0, 8))

        self.progress = T.RoundedProgress(outer, height=8)
        self.progress.pack(fill="x", pady=(0, 14))

        # 日志
        self.log_frame = T.Card(outer, fill=T.SURFACE, border=T.BORDER,
                                radius=12, pad=12)
        self.log_frame.pack(fill="both", expand=True)
        head = tk.Frame(self.log_frame.body, bg=T.SURFACE)
        head.pack(fill="x", pady=(0, 8))
        head_child = tk.Canvas(head, width=8, height=8, bg=T.SURFACE,
                               highlightthickness=0, bd=0)
        head_child.pack(side="left", pady=(2, 0))
        head_child.create_oval(0, 0, 8, 8, fill=T.ACCENT, outline="")
        tk.Label(head, text="转换日志", bg=T.SURFACE, fg=T.TEXT,
                 font=T.font(11, bold=True)).pack(side="left", padx=(8, 0))

        self.txt = tk.Text(
            self.log_frame.body, height=14, wrap="none",
            font=T.font(9, mono=True), bg=T.LOG_BG, fg="#cbd4e6",
            insertbackground=T.ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=T.BORDER_SOFT,
            selectbackground=T.ACCENT_SOFT, selectforeground="#ffffff",
            padx=10, pady=8,
        )
        self.txt.tag_configure("fail", foreground=T.DANGER)
        self.txt.tag_configure("ok", foreground=T.SUCCESS)
        self.txt.tag_configure("info", foreground=T.ACCENT_TEXT)
        yscroll = T.scrollbar(self.log_frame.body, "vertical")
        xscroll = T.scrollbar(self.log_frame.body, "horizontal")
        yscroll.configure(command=self.txt.yview)
        xscroll.configure(command=self.txt.xview)
        self.txt.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.txt.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.log_frame.body.rowconfigure(0, weight=1)
        self.log_frame.body.columnconfigure(0, weight=1)

    def _draw_hero(self, _event=None) -> None:
        c = self.hero_canvas
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10 or h < 10:
            return
        c.delete("all")
        if self._hero_pil is not None:
            from PIL import Image, ImageTk
            resample = getattr(Image, "Resampling", Image).LANCZOS
            resized = self._hero_pil.resize((w, h), resample)
            photo = ImageTk.PhotoImage(resized)
            c._hero_photo = photo  # 保持引用，防止被 GC 回收
            c.create_image(0, 0, anchor="nw", image=photo)
        else:
            T.round_rect(c, 0, 0, w - 1, h - 1, 16, "#1b2744", T.BORDER, 1)

        # 品牌标识
        T.round_rect(c, 28, 20, 54, 46, 8, T.ACCENT, "#6e98ff", 1)
        c.create_text(41, 32, text="转", fill="#ffffff",
                      font=T.font(14, bold=True), anchor="center")
        brand_font = T.font(12, bold=True)
        c.create_text(64, 22, text="AnyDoc2Obsidian", fill="#f1f5ff",
                      font=brand_font, anchor="nw")
        brand_w = tkfont.Font(font=brand_font).measure("AnyDoc2Obsidian")
        T.round_rect(c, 64 + brand_w + 10, 22, 64 + brand_w + 48, 44,
                     7, "#223354", "#345080", 1)
        c.create_text(64 + brand_w + 29, 33, text="v1.0", fill=T.ACCENT_TEXT,
                      font=T.font(9, bold=True), anchor="center")

        # 右上角装饰信息
        if w > 680:
            badge = "保持目录结构 · 图片自动抽出"
            bw = tkfont.Font(font=T.font(9)).measure(badge) + 26
            T.round_rect(c, w - 28 - bw, 22, w - 28, 44, 8,
                         "#1b2a47", "#345080", 1)
            c.create_text(w - 28 - bw // 2, 33, text=badge,
                          fill="#c3d4f7", font=T.font(9), anchor="center")

        # 主标题与说明
        c.create_text(28, 68, text="把任意文档转成 Obsidian 笔记",
                      fill="#ffffff", font=T.font(21, bold=True), anchor="nw")
        c.create_text(
            28, 106,
            text="支持 PDF / Word / Excel / PPT / HTML / EPUB / TXT / Markdown / CSV / RTF / ODT，"
                 "保持原有文件夹结构，图片自动抽出。",
            fill="#c9d4ea", font=T.font(10), anchor="nw",
            width=max(240, w - 56),
        )

    def _append_log(self, line: str) -> None:
        tag = None
        if "[失败]" in line or "[错误]" in line:
            tag = "fail"
        elif "[完成]" in line or "成功" in line:
            tag = "ok"
        elif line.startswith("[") or line.startswith(" "):
            tag = "info"
        tags = (tag,) if tag else ()
        self.txt.insert("end", line + "\n", *tags)
        self.txt.see("end")

    def _set_status(self, text: str) -> None:
        self.lbl_status.configure(text=text)
        if "出错了" in text or "失败" in text:
            self.lbl_status.configure(fg=T.DANGER)
        elif "完成" in text:
            self.lbl_status.configure(fg=T.SUCCESS)
        else:
            self.lbl_status.configure(fg=T.TEXT_MUTED)

    # ------------------------------------------------------------- 选择器
    def _apply_initial(self, path: str) -> None:
        p = Path(path)
        self.var_in.set(str(p))
        if p.is_dir():
            self.var_out.set(str(p.parent / (p.name + "_obsidian")))
        else:
            self.var_out.set(str(p.parent / "obsidian_output"))

    def pick_in_dir(self) -> None:
        p = filedialog.askdirectory(title="选择要转换的文件夹")
        if p:
            self.var_in.set(p)
            if not self.var_out.get():
                self.var_out.set(str(Path(p).parent / (Path(p).name + "_obsidian")))

    def pick_in_file(self) -> None:
        exts = " ".join(f"*{e}" for e in sorted(SUPPORTED_EXTS))
        p = filedialog.askopenfilename(
            title="选择要转换的文件",
            filetypes=[("支持的文档", exts), ("所有文件", "*.*")],
        )
        if p:
            self.var_in.set(p)
            if not self.var_out.get():
                self.var_out.set(str(Path(p).parent / "obsidian_output"))

    def pick_out_dir(self) -> None:
        p = filedialog.askdirectory(title="选择输出文件夹")
        if p:
            self.var_out.set(p)

    def open_out_dir(self) -> None:
        target = self.last_out or (
            Path(self.var_out.get()) if self.var_out.get() else None
        )
        if not target or not Path(target).is_dir():
            T.show_info("提示", "还没有输出目录，先转换一次吧。", self.root)
            return
        if sys.platform == "win32":
            os.startfile(str(target))  # noqa: S606
        else:
            subprocess.Popen(["xdg-open", str(target)])

    # ------------------------------------------------- 悬浮球 / 紧凑模式
    def is_shown(self) -> bool:
        try:
            return self.root.state() != "withdrawn"
        except tk.TclError:
            return False

    def hide_to_ball(self) -> None:
        self.root.withdraw()
        if self.float_ball is not None:
            self.float_ball.show()

    def show_from_ball(self) -> None:
        self.root.deiconify()
        self.root.lift()
        try:
            self.root.attributes("-topmost", True)
            self.root.attributes("-topmost", False)
        except tk.TclError:
            pass
        self.root.focus_force()

    def toggle_compact(self) -> None:
        """在完整窗口和紧凑小窗口之间切换。"""
        if not self.compact:
            self._geometry_full = self.root.geometry()
            self.header.pack_forget()
            self.opts.pack_forget()
            self.log_frame.pack_forget()
            self.root.geometry("660x240")
            self.root.minsize(540, 200)
            self.compact = True
            self.btn_compact.configure(text="展开窗口")
        else:
            self.header.pack(fill="x", pady=(0, 14), before=self.row1)
            self.opts.pack(fill="x", pady=(0, 12), before=self.act)
            self.log_frame.pack(fill="both", expand=True, after=self.progress)
            if self._geometry_full:
                self.root.geometry(self._geometry_full)
            self.root.minsize(760, 580)
            self.compact = False
            self.btn_compact.configure(text="紧凑窗口")

    # ------------------------------------------------- 设置
    def open_settings(self) -> None:
        SettingsDialog(self.root, self)

    def apply_settings(self) -> None:
        """设置保存后，把默认值同步到当前界面。"""
        cfg = settings.load()
        self.var_recursive.set(cfg.get("recursive", True))
        self.var_overwrite.set(cfg.get("overwrite", True))

    # ------------------------------------------------------------- 转换
    def start(self) -> None:
        if self.worker and self.worker.is_alive():
            T.show_info("提示", "正在转换中，请稍候。", self.root)
            return

        src = self.var_in.get().strip().strip('"')
        out = self.var_out.get().strip().strip('"')
        if not src:
            T.show_warning("缺少输入", "请先选择要转换的文件或文件夹。", self.root)
            return
        if not Path(src).exists():
            T.show_error("路径不存在", f"找不到：\n{src}", self.root)
            return
        if not out:
            T.show_warning("缺少输出", "请选择输出文件夹。", self.root)
            return

        self.txt.delete("1.0", "end")
        self.progress.configure(value=0, maximum=100)
        self.btn_run.configure(state="disabled")
        self._set_status("正在转换…")

        self.worker = threading.Thread(
            target=self._run_job,
            args=(Path(src), Path(out), self.var_recursive.get(),
                  self.var_overwrite.get()),
            daemon=True,
        )
        self.worker.start()

    def _run_job(self, src: Path, out: Path,
                 recursive: bool, overwrite: bool) -> None:
        def log(msg: str) -> None:
            self.queue.put(("log", msg))

        def progress(done: int, total: int, current: str) -> None:
            self.queue.put(("progress", done, total, current))

        try:
            report = convert_tree(
                src, out,
                recursive=recursive,
                overwrite=overwrite,
                progress=progress,
                log=log,
            )
            self.queue.put(("done", report))
        except Exception as exc:  # noqa: BLE001
            self.queue.put(("error", str(exc)))

    def _poll_queue(self) -> None:
        try:
            while True:
                item = self.queue.get_nowait()
                kind = item[0]
                if kind == "log":
                    self._append_log(item[1])
                elif kind == "progress":
                    _, done, total, current = item
                    if total:
                        self.progress.configure(maximum=total, value=done)
                    self._set_status(f"进度 {done}/{total}  {current}")
                elif kind == "done":
                    report = item[1]
                    self.last_out = Path(report.out_dir)
                    self.progress.configure(value=self.progress["maximum"])
                    self._set_status(
                        f"完成：成功 {report.ok} / 失败 {report.failed} / "
                        f"跳过 {report.skipped}，耗时 {report.elapsed:.1f}s"
                    )
                    self._append_log("\n" + report.summary())
                    self.btn_run.configure(state="normal")
                elif kind == "error":
                    self._set_status("出错了")
                    self._append_log(f"\n[错误] {item[1]}")
                    T.show_error("转换失败", item[1], self.root)
                    self.btn_run.configure(state="normal")
        except queue.Empty:
            pass
        self.root.after(120, self._poll_queue)


class SettingsDialog:
    """设置对话框：开机自启动、启动形态、转换默认值。"""

    def __init__(self, master: tk.Tk, app: "ConverterApp"):
        self.app = app
        self.cfg = settings.load()
        self.run_value_name = app.run_value_name

        self.win = tk.Toplevel(master)
        self.win.title("设置")
        self.win.configure(bg=T.BG_MAIN)
        self.win.resizable(False, False)
        self.win.transient(master)
        self.win.update_idletasks()
        T.apply_dark_titlebar(self.win)

        card = T.Card(self.win, fill=T.SURFACE, border=T.BORDER,
                      radius=14, pad=18)
        card.pack(fill="both", expand=True, padx=14, pady=14)
        body = card.body

        def section(title: str, first: bool = False):
            row = tk.Frame(body, bg=T.SURFACE)
            row.pack(fill="x", pady=(0 if first else 16, 10))
            bar = tk.Canvas(row, width=3, height=16, bg=T.SURFACE,
                            highlightthickness=0, bd=0)
            bar.pack(side="left")
            bar.create_rectangle(0, 0, 3, 16, fill=T.ACCENT, outline="")
            tk.Label(row, text=title, bg=T.SURFACE, fg=T.TEXT,
                     font=T.font(11, bold=True)).pack(side="left", padx=(8, 0))

        # 启动
        section("启动", first=True)
        self.var_autostart = tk.BooleanVar(
            value=settings.is_autostart_enabled(self.run_value_name)
        )
        cb_auto = T.CheckPill(body, "开机自动启动", variable=self.var_autostart)
        cb_auto.pack(anchor="w")
        if not settings.is_frozen():
            cb_auto.configure(state="disabled")
            tk.Label(body, text="（打包成 exe 后才可用）", bg=T.SURFACE,
                     fg=T.TEXT_DIM, font=T.font(9)).pack(anchor="w", padx=(28, 0))

        self.var_minimized = tk.BooleanVar(value=self.cfg.get("start_minimized", False))
        if app.float_mode:
            T.CheckPill(body, "自启动后直接收起到悬浮球",
                        variable=self.var_minimized).pack(anchor="w", padx=(22, 0))

        # 转换默认值
        section("转换默认值")
        self.var_recursive = tk.BooleanVar(value=self.cfg.get("recursive", True))
        self.var_overwrite = tk.BooleanVar(value=self.cfg.get("overwrite", True))
        T.CheckPill(body, "默认包含子文件夹",
                    variable=self.var_recursive).pack(anchor="w")
        T.CheckPill(body, "默认覆盖同名文件",
                    variable=self.var_overwrite).pack(anchor="w", pady=(6, 0))

        # 按钮
        btns = tk.Frame(body, bg=T.SURFACE)
        btns.pack(fill="x", pady=(20, 0))
        T.RoundedButton(btns, text="保存", command=self._save,
                        style="primary", padx=24).pack(side="right")
        T.RoundedButton(btns, text="取消", command=self.win.destroy,
                        style="ghost", padx=20).pack(side="right", padx=(0, 8))

        self.win.update_idletasks()
        w = self.win.winfo_width()
        h = self.win.winfo_height()
        x = master.winfo_rootx() + max((master.winfo_width() - w) // 2, 0)
        y = master.winfo_rooty() + max((master.winfo_height() - h) // 2, 0)
        self.win.geometry(f"+{x}+{y}")
        self.win.grab_set()

    def _save(self) -> None:
        self.cfg["recursive"] = self.var_recursive.get()
        self.cfg["overwrite"] = self.var_overwrite.get()
        self.cfg["start_minimized"] = self.var_minimized.get()
        settings.save(self.cfg)

        if settings.is_frozen():
            ok = settings.set_autostart(
                self.var_autostart.get(),
                self.run_value_name,
                self.var_minimized.get(),
            )
            if not ok:
                T.show_warning(
                    "提示", "写入开机自启动失败，可能被杀毒软件拦截。", self.win
                )
        # 开发环境（python 直接运行）不写注册表

        self.app.apply_settings()
        self.win.destroy()


def hide_console_window() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def run_gui(initial_path: str | None = None, float_mode: bool = False) -> None:
    T.enable_dpi_awareness()
    hide_console_window()
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    app = ConverterApp(root, initial_path, float_mode=float_mode)
    if float_mode:
        from .float_ball import FloatBall

        app.float_ball = FloatBall(root, app)
    root.mainloop()

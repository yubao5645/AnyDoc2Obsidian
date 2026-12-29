# -*- coding: utf-8 -*-
"""命令行模式，方便批处理或写脚本调用。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import SUPPORTED_EXTS, convert_tree


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="AnyDoc2Obsidian",
        description="把任意文档转换成 Obsidian 可用的 Markdown，并保持原文件夹结构。",
        epilog="不带参数运行会打开图形界面。",
    )
    p.add_argument("-i", "--in", dest="src", required=False,
                   help="输入文件或文件夹")
    p.add_argument("-o", "--out", dest="out", required=False,
                   help="输出文件夹")
    p.add_argument("--no-recursive", action="store_true",
                   help="不处理子文件夹")
    p.add_argument("--no-overwrite", action="store_true",
                   help="遇到同名文件时保留旧文件，不覆盖")
    p.add_argument("--quiet", action="store_true", help="只输出最后汇总")
    p.add_argument("--list-formats", action="store_true",
                   help="列出支持的格式后退出")
    p.add_argument("--version", action="version", version="AnyDoc2Obsidian 1.0")
    return p


def _init_console() -> None:
    """让 Windows 控制台能正常显示中文。"""
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def run_cli(argv: list[str]) -> int:
    _init_console()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_formats:
        print("支持的格式：")
        for ext in sorted(SUPPORTED_EXTS):
            print("  " + ext)
        return 0

    if not args.src or not args.out:
        parser.print_help()
        return 2

    src = Path(args.src)
    out = Path(args.out)
    if not src.exists():
        print(f"[错误] 找不到：{src}", file=sys.stderr)
        return 2

    def log(msg: str) -> None:
        if not args.quiet:
            print(msg, flush=True)

    try:
        report = convert_tree(
            src, out,
            recursive=not args.no_recursive,
            overwrite=not args.no_overwrite,
            progress=None,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[错误] {exc}", file=sys.stderr)
        return 1

    print()
    print(report.summary())
    return 0 if report.failed == 0 else 1

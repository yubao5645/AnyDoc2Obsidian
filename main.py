# -*- coding: utf-8 -*-
"""
AnyDoc2Obsidian 入口。

  - 双击 exe / 不带参数        →  图形界面
  - 把文件夹拖到 exe 图标上    →  图形界面，并自动填好路径
  - 带 --in/--out 等参数       →  命令行批量转换
"""
from __future__ import annotations

import sys
from pathlib import Path


def _is_dropped_path(argv: list[str]) -> bool:
    """判断是不是「拖一个文件夹到 exe 上」这种调用。"""
    return (
        len(argv) == 1
        and not argv[0].startswith("-")
        and Path(argv[0]).exists()
    )


def main() -> int:
    argv = sys.argv[1:]

    if argv and not _is_dropped_path(argv):
        from app.cli import run_cli

        return run_cli(argv)

    from app.gui import run_gui

    run_gui(argv[0] if argv else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())

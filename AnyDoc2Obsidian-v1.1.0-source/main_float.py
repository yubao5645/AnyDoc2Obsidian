# -*- coding: utf-8 -*-
"""
AnyDoc2Obsidian 悬浮版入口。

  - 双击 exe / 不带参数          →  转换窗口 + 桌面悬浮球
  - 把文件夹拖到 exe 图标上      →  同上，并自动填好路径
  - --minimized                 →  启动后直接收起到悬浮球（用于开机自启动）
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    argv = sys.argv[1:]
    start_minimized = "--minimized" in argv
    initial: str | None = None
    for a in argv:
        if a == "--minimized":
            continue
        if not a.startswith("-") and Path(a).exists():
            initial = a
            break

    from app.float_ball import run_float_app

    run_float_app(initial, start_minimized=start_minimized)
    return 0


if __name__ == "__main__":
    sys.exit(main())

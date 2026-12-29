# -*- coding: utf-8 -*-
"""应用设置：JSON 配置文件 + Windows 开机自启动（注册表 Run 键）。"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP_DIR = "AnyDoc2Obsidian"
CONFIG_NAME = "config.json"

DEFAULTS = {
    "recursive": True,        # 默认包含子文件夹
    "overwrite": True,        # 默认覆盖同名文件
    "start_minimized": False,  # 自启动后直接收起到悬浮球（仅悬浮版）
}

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def config_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    d = Path(base) / APP_DIR
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return d / CONFIG_NAME


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(config_path().read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def save(cfg: dict) -> bool:
    try:
        config_path().write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return True
    except Exception:
        return False


def is_frozen() -> bool:
    """打包成 exe 后为 True（此时自启动才能指向 exe 本身）。"""
    return bool(getattr(sys, "frozen", False))


def exe_path() -> str:
    """返回当前可执行文件路径（打包后是 exe 自身）。"""
    return sys.executable


def _autostart_command(exe: str, minimized: bool) -> str:
    cmd = f'"{exe}"'
    if minimized:
        cmd += " --minimized"
    return cmd


def is_autostart_enabled(value_name: str) -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, value_name)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart(enabled: bool, value_name: str, minimized: bool = False) -> bool:
    """开启/关闭开机自启动。返回是否操作成功。"""
    if sys.platform != "win32":
        return False
    if not is_frozen():
        return False
    import winreg

    try:
        if enabled:
            cmd = _autostart_command(exe_path(), minimized)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, cmd)
        else:
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
                ) as key:
                    winreg.DeleteValue(key, value_name)
            except FileNotFoundError:
                pass
        return True
    except OSError:
        return False

"""PyInstaller 入口：启动本地服务并自动打开浏览器。"""
from __future__ import annotations

import sys

from server import main


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _configure_stdio()
    main(sys.argv[1:] or ["--open"])

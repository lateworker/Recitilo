#!/usr/bin/env python3
"""打包 Recitilo Windows 便携版（PyInstaller onedir + zip）。

用法：
    python tools/build_release.py              # 构建、启动校验并打 zip
    python tools/build_release.py --skip-verify
    python tools/build_release.py --no-zip

产物：
    dist/Recitilo/                                  可直接运行的文件夹
    dist/Recitilo-<版本>-win64-portable.zip         便携发行包
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "Recitilo"
ADD_DATA = [
    ("web", "web"),
    ("content", "content"),
    ("data/corpus.json", "data"),
    ("data/english.json", "data"),
]
USAGE_TEXT = """Recitilo · 记诵（Windows 便携版）
================================

1. 双击 Recitilo.exe，稍等片刻会自动在浏览器中打开学习页面。
2. 学习记录保存在本文件夹的 data\\recitilo.db；整个文件夹可拷贝到 U 盘或其它电脑继续使用。
3. 关闭弹出的黑色命令行窗口即停止程序；下次打开会接着之前的进度。
4. 备份与恢复：在页面「数据与设置」中导出 / 导入 JSON 备份。
5. 程序不联网，所有数据只保存在本机。
"""


def app_version() -> str:
    text = (ROOT / "server.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', text, re.M)
    return match.group(1) if match else "0.0.0"


def arch_tag() -> str:
    bits = struct.calcsize("P") * 8
    return "win64" if bits == 64 else "win32"


def check_pyinstaller() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        raise SystemExit("缺少 PyInstaller，请先运行：python -m pip install pyinstaller")


def make_icon(dest: Path) -> Path | None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    font_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    font_path = next(
        (font_dir / name for name in ("msyhbd.ttc", "simhei.ttf", "simsun.ttc", "msyh.ttc") if (font_dir / name).is_file()),
        None,
    )
    if font_path is None:
        return None
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((8, 8, size - 8, size - 8), radius=52, fill=(178, 58, 43, 255))
    font = ImageFont.truetype(str(font_path), 168)
    bbox = draw.textbbox((0, 0), "诵", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1] - 4),
        "诵",
        font=font,
        fill=(255, 247, 235, 255),
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return dest


def build_portable(icon: Path | None) -> Path:
    out_dir = DIST_DIR / APP_NAME
    if out_dir.exists():
        shutil.rmtree(out_dir)
    work_dir = BUILD_DIR / "pyinstaller"
    if work_dir.exists():
        shutil.rmtree(work_dir)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onedir", "--console",
        "--name", APP_NAME,
        "--distpath", str(DIST_DIR),
        "--workpath", str(work_dir),
        "--specpath", str(BUILD_DIR),
        "--exclude-module", "tkinter",
        "--exclude-module", "unittest",
        "--exclude-module", "pydoc",
    ]
    if icon is not None:
        cmd += ["--icon", str(icon)]
    for src, dest in ADD_DATA:
        path = ROOT / src
        if not path.exists():
            raise SystemExit(f"缺少打包资源：{path}")
        cmd += ["--add-data", f"{path}{os.pathsep}{dest}"]
    cmd.append(str(ROOT / "launcher.py"))

    print("[构建] 运行 PyInstaller …")
    subprocess.run(cmd, cwd=ROOT, check=True)
    if not out_dir.is_dir():
        raise SystemExit(f"PyInstaller 未生成目录：{out_dir}")

    shutil.copy2(ROOT / "README.md", out_dir / "README.md")
    (out_dir / "使用说明.txt").write_text(USAGE_TEXT, encoding="utf-8-sig")
    return out_dir


def zip_release(folder: Path, version: str) -> Path:
    target = DIST_DIR / f"{APP_NAME}-{version}-{arch_tag()}-portable.zip"
    if target.exists():
        target.unlink()
    print("[打包] 生成 zip …")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(folder.rglob("*")):
            arc = path.relative_to(folder.parent).as_posix()
            if path.is_dir():
                zf.writestr(arc + "/", "")
            else:
                zf.write(path, arc)
    return target


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def verify_release(folder: Path) -> None:
    exe_name = f"{APP_NAME}.exe"
    if not (folder / exe_name).is_file():
        raise SystemExit(f"未找到可执行文件：{folder / exe_name}")
    print("[校验] 在临时目录启动打包结果 …")
    with tempfile.TemporaryDirectory(prefix="recitilo-verify-") as tmp:
        copy_dir = Path(tmp) / folder.name
        shutil.copytree(folder, copy_dir)
        port = free_port()
        proc = subprocess.Popen(
            [str(copy_dir / exe_name), "--no-open", "--port", str(port)],
            cwd=str(copy_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.time() + 45
            last_err: Exception | None = None
            data: dict | None = None
            html = ""
            while time.time() < deadline:
                if proc.poll() is not None:
                    out = proc.stdout.read().decode("utf-8", "replace") if proc.stdout else ""
                    raise SystemExit(f"程序提前退出（code {proc.returncode}）：\n{out}")
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/bootstrap", timeout=3) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as resp:
                        html = resp.read().decode("utf-8")
                    break
                except (urllib.error.URLError, OSError) as exc:
                    last_err = exc
                    time.sleep(0.5)
            else:
                raise SystemExit(f"启动超时：{last_err}")
            decks = [d.get("id") for d in (data or {}).get("decks", [])]
            if "poems" not in decks:
                raise SystemExit(f"/api/bootstrap 返回异常：{decks}")
            if "<html" not in html.lower():
                raise SystemExit("静态页面未正常返回")
            db_file = copy_dir / "data" / "recitilo.db"
            if not db_file.is_file():
                raise SystemExit("未在 exe 旁生成 data/recitilo.db")
            url = f"http://127.0.0.1:{port}/api/session?deck=poems&mode=hard&scope=all&count=3&shuffle=1"
            with urllib.request.urlopen(url, timeout=10) as resp:
                session = json.loads(resp.read().decode("utf-8"))
            if not session.get("questions"):
                raise SystemExit(f"出题接口返回空：{session}")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if proc.stdout:
                proc.stdout.close()
    print("[校验] 通过：页面访问、/api/bootstrap、便携数据库初始化均正常。")


def main() -> None:
    parser = argparse.ArgumentParser(description="打包 Recitilo Windows 便携版")
    parser.add_argument("--skip-verify", action="store_true", help="跳过启动校验")
    parser.add_argument("--no-zip", action="store_true", help="只生成文件夹，不压缩 zip")
    parser.add_argument("--keep-build", action="store_true", help="保留 PyInstaller 工作目录 build/pyinstaller")
    args = parser.parse_args()

    if sys.platform != "win32":
        print("[提示] 当前不是 Windows，PyInstaller 将生成当前平台的程序。", file=sys.stderr)
    check_pyinstaller()
    version = app_version()

    BUILD_DIR.mkdir(exist_ok=True)
    icon = make_icon(BUILD_DIR / "recitilo.ico")
    if icon is None:
        print("[提示] 未生成图标（缺少 Pillow 或中文字体），使用默认图标。")
    out_dir = build_portable(icon)

    zip_path = None
    if not args.no_zip:
        zip_path = zip_release(out_dir, version)

    if not args.skip_verify:
        verify_release(out_dir)
    if not args.keep_build:
        shutil.rmtree(BUILD_DIR / "pyinstaller", ignore_errors=True)

    print("\n打包完成：")
    print(f"  程序目录：{out_dir}")
    if zip_path:
        size_mb = zip_path.stat().st_size / (1024 * 1024)
        print(f"  便携压缩包：{zip_path}（{size_mb:.1f} MB）")


if __name__ == "__main__":
    main()

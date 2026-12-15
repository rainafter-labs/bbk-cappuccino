# SPDX-License-Identifier: GPL-3.0-or-later
"""使用固定版本的原生工具构建 Linux AppImage。"""

import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import urllib.request

from distribution import verify_checksum


TOOLS = {
    "appimagetool": ("AppImage/appimagetool", "1.9.1", {
        "x86_64": "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0",
        "aarch64": "f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158",
    }),
    "linuxdeploy": ("linuxdeploy/linuxdeploy", "1-alpha-20251107-1", {
        "x86_64": "c20cd71e3a4e3b80c3483cef793cda3f4e990aca14014d23c544ca3ce1270b4d",
        "aarch64": "620095110d693282b8ebeb244a95b5e911cf8f65f76c88b4b47d16ae6346fcff",
    }),
    "runtime": ("AppImage/type2-runtime", "20251108", {
        "x86_64": "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d",
        "aarch64": "00cbdfcf917cc6c0ff6d3347d59e0ca1f7f45a6df1a428a0d6d8a78664d87444",
    }),
}

FULL_APPRUN = """#!/bin/sh
set -eu
APPDIR=${APPDIR:-$(dirname "$(readlink -f "$0")")}
cd "$APPDIR"
export WEBKIT_INJECTED_BUNDLE_PATH="$APPDIR/usr/lib/webkit/injected-bundle"
export GST_PLUGIN_SYSTEM_PATH_1_0="$APPDIR/usr/lib/gstreamer-1.0"
export GST_PLUGIN_SCANNER_1_0="$APPDIR/usr/bin/gst-plugin-scanner"
export GSETTINGS_SCHEMA_DIR="$APPDIR/usr/share/glib-2.0/schemas"
exec "$APPDIR/usr/bin/bbk-cappuccino-desktop" "$@"
"""


def fetch(cache, name, url, digest):
    cache.mkdir(exist_ok=True, parents=True)
    path = cache / name
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            download = Path(tmp) / name
            with urllib.request.urlopen(url, timeout=120) as src, download.open("wb") as dest:
                shutil.copyfileobj(src, dest)
            verify_checksum(download, digest)
            download.replace(path)
    verify_checksum(path, digest)
    return path


def download_tools(cache, arch):
    paths = {}
    for tool, (repo, tag, hashes) in TOOLS.items():
        name = f"{tool}-{arch}" + ("" if tool == "runtime" else ".AppImage")
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        paths[tool] = fetch(cache, name, url, hashes[arch])
        paths[tool].chmod(0o755)
    return paths


def desktop_files(appdir, icons, conf, *, full=False):
    identifier = conf["identifier"]
    entry = appdir / "usr/share/applications" / f"{identifier}.desktop"
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(
        f"[Desktop Entry]\nType=Application\nName={conf['productName']}\n"
        f"Exec=bbk-cappuccino-desktop\nIcon={identifier}\nStartupWMClass={identifier}\n"
        "Categories=Utility;\nTerminal=false\n", encoding="utf-8",
    )
    for size, name in [(32, "32x32"), (128, "128x128"), (256, "128x128@2x"), (512, "icon")]:
        dest = appdir / f"usr/share/icons/hicolor/{size}x{size}/apps/{identifier}.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(icons / f"{name}.png", dest)
    for path in (entry, dest):
        (appdir / path.name).symlink_to(path.relative_to(appdir))
    (appdir / ".DirIcon").symlink_to(dest.name)
    launcher = appdir / "AppRun"
    script = FULL_APPRUN if full else Path(__file__).with_name("AppRun-standard.sh").read_text(encoding="utf-8")
    launcher.write_text(script, encoding="utf-8", newline="\n")
    launcher.chmod(0o755)
    return entry


def copy_notices(appdir, files):
    """补齐手工收集的插件和配置文件的上游许可，动态库许可由 linuxdeploy 收集。"""
    owners = subprocess.check_output(["dpkg-query", "-S", *files], text=True)
    for package in sorted({line.split(":")[0] for line in owners.splitlines()}):
        source = Path("/usr/share/doc") / package / "copyright"
        target = appdir / source.relative_to("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def deploy(appdir, binary, arch, linuxdeploy):
    lib = Path(f"/usr/lib/{arch}-linux-gnu")
    webkit = lib / "webkit2gtk-4.1"
    extra = []
    for name in ("WebKitWebProcess", "WebKitNetworkProcess", "WebKitGPUProcess",
                 "injected-bundle/libwebkit2gtkinjectedbundle.so"):
        if name == "WebKitGPUProcess" and not (webkit / name).exists():
            continue
        extra.append((webkit / name, "lib/webkit/" + name))
    extra.append((lib / "gstreamer1.0/gstreamer-1.0/gst-plugin-scanner", "bin/gst-plugin-scanner"))
    plugins = ("app audioconvert audiomixer audioparsers audioresample autodetect coreelements "
               "gio mpg123 playback pulseaudio typefindfunctions volume wavparse").split()
    for plugin in plugins:
        name = f"gstreamer-1.0/libgst{plugin}.so"
        extra.append((lib / name, "lib/" + name))
    cmd = [linuxdeploy, "--appimage-extract-and-run", "--appdir", appdir, "--executable", binary]
    for src, name in extra:
        dest = appdir / "usr" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        cmd.extend(["--deploy-deps-only", dest])
    subprocess.run(cmd, check=True, env={**os.environ, "NO_STRIP": "1"})
    # Why: 发行版 WebKitGTK 固化了子进程路径。只等长替换该目录，避免改写其他系统路径。
    so = appdir / "usr/lib/libwebkit2gtk-4.1.so.0"
    prefix = bytes(webkit)
    relative = b"./usr/lib/webkit".ljust(len(prefix), b"/")
    data = so.read_bytes()
    if prefix not in data:
        raise ValueError("无法定位 WebKitGTK 子进程目录")
    so.write_bytes(data.replace(prefix, relative))
    schemas = appdir / "usr/share/glib-2.0/schemas"
    schemas.mkdir(parents=True, exist_ok=True)
    # Why: 限定 GTK3 与桌面基础配置，避免把构建机上其他应用的设置打入镜像。
    packages = ["gsettings-desktop-schemas", "libgtk-3-common"]
    sources = [src for src, _ in extra]
    for name in subprocess.check_output(["dpkg-query", "-L", *packages], text=True).splitlines():
        schema = Path(name)
        if schema.parent == Path("/usr/share/glib-2.0/schemas") and schema.suffix == ".xml":
            shutil.copyfile(schema, schemas / schema.name)
            sources.append(schema)
    subprocess.run(["glib-compile-schemas", "--strict", schemas], check=True)
    copy_notices(appdir, sources)


def package_appimage(tmp, resources, binary, triple, tauri_dir, conf, out_name):
    arch = triple.split("-")[0]
    if platform.system() != "Linux" or platform.machine() != arch:
        raise ValueError(f"请在对应架构的 Linux 构建机上打包 {triple}")
    if not shutil.which("dpkg-query"):
        raise ValueError("请使用与发布工作流一致的 Ubuntu 24.04 构建环境")
    cache = tmp.parent / "appimage-tools"
    tools = download_tools(cache, arch)
    full = out_name.endswith("-full.AppImage")
    appdir = tmp / ("BBK-Full.AppDir" if full else "BBK.AppDir")
    if full:
        # 先收集桌面端依赖，再复制独立的 Sidecar，避免 linuxdeploy 改写已校验的 Python 环境。
        deploy(appdir, binary, arch, tools["linuxdeploy"])
    else:
        # Why: 使用 Cargo 的原始二进制，避开完整版对 RPATH 与 WebKit 路径的修补。
        (appdir / "usr/bin").mkdir(parents=True)
        shutil.copy2(binary, appdir / "usr/bin" / binary.name)
    shutil.copytree(resources, appdir / "usr/bin", symlinks=True, dirs_exist_ok=True)
    entry = desktop_files(appdir, tauri_dir / "icons", conf, full=full)
    subprocess.run(["desktop-file-validate", entry], check=True)
    license_path = fetch(cache, "runtime-LICENSE", "https://raw.githubusercontent.com/AppImage/type2-runtime/20251108/LICENSE",
                         "aa154fc9070614bbe7921f89db11efd1dba7a1f3a41685958110e2230f9c0ca1")
    shutil.copyfile(license_path, appdir / "usr/bin/LICENSES/AppImage-runtime.txt")
    artifact = tmp / out_name
    subprocess.run([tools["appimagetool"], "--appimage-extract-and-run", "--no-appstream",
                    "--runtime-file", tools["runtime"], appdir, artifact],
                   env={**os.environ, "ARCH": arch}, check=True)
    return artifact

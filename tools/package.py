# SPDX-License-Identifier: GPL-3.0-or-later
"""按白名单组装各平台发行包（macOS 为 .dmg，Windows 为 .zip，Linux 为 .AppImage）。"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

from distribution import check_sidecar, prepare_distribution, verify_checksum
from appimage import package_appimage

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "desktop"
TAURI_DIR = APP / "apps" / "desktop" / "src-tauri"
VENDOR = APP / "vendor"
OUTPUT = ROOT / ".build"
STAGE_OUT = OUTPUT / "release-stage"
PACKAGES_DIR = STAGE_OUT / "release-packages"
CHECKSUMS_DIR = STAGE_OUT / "release-checksums"

PACKAGE_SPECS = {
    "aarch64-apple-darwin": ("macos-arm64", "dmg"),
    "x86_64-apple-darwin": ("macos-x64", "dmg"),
    "x86_64-pc-windows-msvc": ("windows-x64", "zip"),
    "x86_64-unknown-linux-gnu": ("linux-x64", "AppImage"),
    "aarch64-unknown-linux-gnu": ("linux-arm64", "AppImage"),
}


def resolve_version_label(lock, tauri_conf):
    """解析面向用户的版本号前缀（例如 `v0.1.0`）。"""
    product = str(lock.get("product") or "").strip()
    if re.fullmatch(r"v\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", product):
        return product
    raw = str(tauri_conf.get("version") or "0.0.0").strip().lstrip("v")
    return f"v{raw}"


def artifact_filename(triple, version_label):
    if triple not in PACKAGE_SPECS:
        raise ValueError(f"不支持的目标三元组：{triple}")
    short_platform, ext = PACKAGE_SPECS[triple]
    return f"BBK-Cappuccino-{version_label}-{short_platform}.{ext}"


def artifact_filenames(triple, version_label):
    name = artifact_filename(triple, version_label)
    if triple.endswith("linux-gnu"):
        return (name, name.removesuffix(".AppImage") + "-full.AppImage")
    return (name,)


def verify_stage(stage, version_label):
    """逐个核对平台、版本、变体和摘要，防止重复或错名的制品占用名额。"""
    expected = {name for triple in PACKAGE_SPECS for name in artifact_filenames(triple, version_label)}
    packages = stage / "release-packages"
    checksums = stage / "release-checksums"
    for directory, names in [(packages, expected), (checksums, {name + ".sha256" for name in expected})]:
        actual = {file.name for file in directory.iterdir()}
        if actual != names:
            raise ValueError(f"{directory.name} 制品不匹配：缺少 {sorted(names-actual)}，多余 {sorted(actual-names)}")
    for name in sorted(expected):
        checksum = (checksums / f"{name}.sha256").read_text(encoding="ascii")
        match = re.fullmatch(r"([0-9a-f]{64})  " + re.escape(name) + r"\n?", checksum)
        if not match:
            raise ValueError(f"摘要文件内容与制品名不符：{name}")
        verify_checksum(packages / name, match[1])
        print(f"Verified: {name}")


def locate_binary(app_dir, profile, triple):
    exe = "bbk-cappuccino-desktop" + (".exe" if triple.endswith("windows-msvc") else "")
    cross_bin = app_dir / "target" / triple / profile / exe
    if cross_bin.is_file():
        return cross_bin
    native_bin = app_dir / "target" / profile / exe
    if native_bin.is_file():
        return native_bin
    raise FileNotFoundError(f"未找到编译产物：{cross_bin} 或 {native_bin}")


def build_info_plist(tauri_conf, version_label):
    short_version = version_label.lstrip("v")
    product_name = tauri_conf.get("productName", "BBK Cappuccino")
    identifier = tauri_conf.get("identifier", "io.github.rainafterlabs.bbk-cappuccino")
    return {
        "CFBundleDevelopmentRegion": "zh_CN",
        "CFBundleDisplayName": product_name,
        "CFBundleExecutable": "bbk-cappuccino-desktop",
        "CFBundleIconFile": "icon.icns",
        "CFBundleIdentifier": identifier,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": product_name,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": short_version,
        "CFBundleVersion": short_version,
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
        "NSCameraUsageDescription": "BBK Cappuccino 使用摄像头为模拟手机提供外接相机画面。",
        "NSMicrophoneUsageDescription": "BBK Cappuccino 使用音频设备以支持模拟器声音与外设交互。",
    }


def assemble_macos_app(app_root, binary_path, resources_src, tauri_conf, version_label, icon_path):
    """组装标准 macOS `.app` bundle（可执行文件在 Contents/MacOS，资源与 sidecar 在 Contents/Resources）。"""
    contents = app_root / "Contents"
    macos_dir = contents / "MacOS"
    resources_dir = contents / "Resources"
    macos_dir.mkdir(parents=True)
    shutil.copytree(resources_src, resources_dir, symlinks=True)

    target_bin = macos_dir / "bbk-cappuccino-desktop"
    shutil.copy2(binary_path, target_bin)
    target_bin.chmod(0o755)
    shutil.copy2(icon_path, resources_dir / "icon.icns")

    plist_bytes = plistlib.dumps(build_info_plist(tauri_conf, version_label), fmt=plistlib.FMT_XML)
    (contents / "Info.plist").write_bytes(plist_bytes)


def stage_resources(dest, profile, target_triple=None):
    env = os.environ.copy()
    if target_triple:
        env["BBK_TARGET_TRIPLE"] = target_triple
    info = json.loads(subprocess.check_output(["node", "tools/upstreams/src/cli.mjs", "info"], cwd=APP, env=env))
    manifest_root = Path(info.get("manifestRoot", VENDOR))
    resolved = json.loads((manifest_root / "upstreams.resolved.json").read_bytes())
    lock = json.loads((manifest_root / "release.lock.json").read_bytes())
    triple = resolved["targetTriple"]
    if target_triple and triple != target_triple:
        sys.exit(f"解析目标不匹配：期望 {target_triple}，实际 {triple}")

    for name in ("blender", "emulator"):
        source = resolved[name]
        if source["mode"] != "remote" or any(source[k] != lock[name][k] for k in ("repo", "version", "commit")):
            sys.exit(f"拒绝打包未锁定的组件 {name}")
    if profile == "release" and (lock["desktop"]["dirty"] or
        subprocess.check_output(["git", "status", "--porcelain"], cwd=APP)):
        sys.exit("正式打包需要干净的桌面仓库")

    subprocess.run(["node", "tools/upstreams/src/cli.mjs", "verify"], cwd=APP, env=env, check=True)
    binary_path = locate_binary(APP, profile, triple)

    for name in ("upstreams.toml", "LICENSE"):
        shutil.copy2(APP / name, dest)
    sidecar = Path("emulator/sidecar") / triple
    bundle = check_sidecar(VENDOR / sidecar, lock["emulator"], triple)
    staged = dest / "vendor" / sidecar / bundle.name
    shutil.copytree(bundle, staged, symlinks=True)
    for name in ("upstreams.resolved.json", "release.lock.json"):
        shutil.copy2(manifest_root / name, dest / "vendor")
    for name in ("LICENSE", "ATTRIBUTION.md"):
        shutil.copy2(VENDOR / "blender/i518" / name, dest / ("Blender-" + name))
    shutil.copytree(VENDOR / "blender/i518/LICENSES", dest / "LICENSES")
    prepare_distribution(ROOT, dest, lock, triple, staged)
    return triple, lock, binary_path


def run_hdiutil_create(volname, src_dir, dmg_path, attempts=5, backoff_seconds=2.0):
    """调用 `hdiutil create` 生成压缩 DMG，对 macOS CI 偶发的 Spotlight `Resource busy` 竞争自动退避重试。"""
    cmd = [
        "hdiutil", "create",
        "-volname", volname,
        "-srcfolder", str(src_dir),
        "-ov",
        "-format", "UDZO",
        str(dmg_path),
    ]
    for attempt in range(1, attempts + 1):
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            if res.stdout:
                sys.stdout.write(res.stdout)
            return
        detail = (res.stderr or "") + (res.stdout or "")
        if "Resource busy" in detail and attempt < attempts:
            dmg_path.unlink(missing_ok=True)
            wait = backoff_seconds * attempt
            print(f"[package] hdiutil Resource busy (attempt {attempt}/{attempts}), retrying in {wait:.1f}s...", flush=True)
            time.sleep(wait)
            continue
        if res.stdout:
            sys.stdout.write(res.stdout)
        if res.stderr:
            sys.stderr.write(res.stderr)
        raise subprocess.CalledProcessError(res.returncode, cmd, output=res.stdout, stderr=res.stderr)


def package_macos_dmg(tmp_dir, resources_dir, binary_path, tauri_conf, version_label, out_name):
    dmg_stage = tmp_dir / "dmg-stage"
    dmg_stage.mkdir()
    app_name = f"{tauri_conf.get('productName', 'BBK Cappuccino')}.app"
    app_bundle = dmg_stage / app_name
    icon_path = TAURI_DIR / "icons" / "icon.icns"
    if not icon_path.is_file():
        raise FileNotFoundError(f"缺少 macOS 图标文件：{icon_path}")

    assemble_macos_app(app_bundle, binary_path, resources_dir, tauri_conf, version_label, icon_path)
    # Why: Apple Silicon macOS 会直接终止完全未签名的可执行文件；按 Apple 推荐的由内向外顺序做 ad-hoc 签名
    # （sidecar 内部二进制在 emulator 打包阶段已由 PyInstaller 完成 ad-hoc 签名），避免 `--deep` 误扫源码归档。
    app_bin = app_bundle / "Contents" / "MacOS" / "bbk-cappuccino-desktop"
    subprocess.run(["codesign", "--force", "--sign", "-", str(app_bin)], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(app_bundle)], check=True)
    subprocess.run(["codesign", "--verify", "--verbose=2", str(app_bundle)], check=True)
    os.symlink("/Applications", dmg_stage / "Applications")
    # Why: 告知 macOS Spotlight 不要索引临时挂载卷，降低 `hdiutil create` 在 CI 上遇到 `Resource busy` 的概率。
    (dmg_stage / ".metadata_never_index").touch()

    dmg_path = tmp_dir / out_name
    run_hdiutil_create(tauri_conf.get("productName", "BBK Cappuccino"), dmg_stage, dmg_path)
    return dmg_path


def package_windows_zip(tmp_dir, resources_dir, binary_path, out_name):
    pkg_dir = tmp_dir / "BBK-Cappuccino"
    shutil.copytree(resources_dir, pkg_dir, symlinks=True)
    shutil.copy2(binary_path, pkg_dir / binary_path.name)
    archive = Path(shutil.make_archive(
        str(tmp_dir / Path(out_name).stem),
        "zip",
        tmp_dir,
        pkg_dir.name,
    ))
    assert archive.name == out_name, f"归档名不符：{archive.name} != {out_name}"
    return archive


def main(argv=None):
    parser = argparse.ArgumentParser(description="组装各平台 BBK Cappuccino 发行包")
    parser.add_argument("--target", default=os.environ.get("BBK_TARGET_TRIPLE") or None,
                        help="目标 Rust 三元组（留空则自动探测当前平台）")
    parser.add_argument("--profile", default="release", choices=("release", "debug"),
                        help="Cargo 构建配置（默认 release）")
    parser.add_argument("--verify-stage", type=Path, help="校验发版目录中的完整制品集合")
    parser.add_argument("--version-label", help="待校验的产品版本标签")
    args = parser.parse_args(argv)
    if args.verify_stage:
        if not args.version_label:
            parser.error("--verify-stage 需要 --version-label")
        return verify_stage(args.verify_stage, args.version_label)

    PACKAGES_DIR.mkdir(parents=True, exist_ok=True)
    CHECKSUMS_DIR.mkdir(parents=True, exist_ok=True)
    tauri_conf = json.loads((TAURI_DIR / "tauri.conf.json").read_bytes())

    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        tmp_dir = Path(tmp)
        resources_dir = tmp_dir / "resources"
        resources_dir.mkdir()
        triple, lock, binary_path = stage_resources(resources_dir, args.profile, args.target)
        version_label = resolve_version_label(lock, tauri_conf)
        names = artifact_filenames(triple, version_label)

        if triple.endswith("apple-darwin"):
            artifacts = [package_macos_dmg(tmp_dir, resources_dir, binary_path, tauri_conf, version_label, names[0])]
        elif triple.endswith("linux-gnu"):
            # Why: 两个版本共用同一次清单校验和资源暂存，全部成功后才交付。
            artifacts = [
                package_appimage(tmp_dir, resources_dir, binary_path, triple, TAURI_DIR, tauri_conf, name)
                for name in names
            ]
        else:
            artifacts = [package_windows_zip(tmp_dir, resources_dir, binary_path, names[0])]

        for artifact in artifacts:
            with artifact.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            final_pkg = PACKAGES_DIR / artifact.name
            artifact.replace(final_pkg)
            checksum_file = CHECKSUMS_DIR / f"{artifact.name}.sha256"
            checksum_file.write_text(f"{digest}  {artifact.name}\n", encoding="ascii", newline="\n")
            print(f"Packaged: {final_pkg} (sha256:{digest})")


if __name__ == "__main__":
    main()

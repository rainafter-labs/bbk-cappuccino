# SPDX-License-Identifier: GPL-3.0-or-later
"""基于中英双语 CHANGELOG 生成产品发行说明，并支持在 Release 正文中嵌入/提取 release.lock.json 标记。"""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHANGELOG_ZH = REPO_ROOT / "docs/CHANGELOG.md"
DEFAULT_CHANGELOG_EN = REPO_ROOT / "docs/CHANGELOG.en.md"

LOCK_MARKER_RE = re.compile(r"<!--\s*bbk-release-lock-b64:([A-Za-z0-9+/=]+)\s*-->")
H2_VERSION_RE = re.compile(
    r"^##[ \t]+(?:\[([^\]]+)\](?:\([^)]*\))?|(\S+))(?:\s*(?:[-–—|:]|\().*)?$"
)
ATX_HEADING_RE = re.compile(r"^(#{1,6})([ \t]+.*)$")
FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
LINK_DEF_RE = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:[ \t]+\S+")


def encode_lock_marker(lock):
    raw = json.dumps(lock, sort_keys=True, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(raw).decode("ascii")
    return f"<!-- bbk-release-lock-b64:{b64} -->"


def extract_lock_from_body(body):
    match = LOCK_MARKER_RE.search(body or "")
    if not match:
        return None
    raw = base64.b64decode(match.group(1).encode("ascii"))
    return json.loads(raw.decode("utf-8"))


def parse_checksum_files(checksum_dir):
    entries = []
    directory = Path(checksum_dir)
    if not directory.is_dir():
        return entries
    for path in sorted(directory.glob("*.sha256")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.fullmatch(r"([0-9a-f]{64})\s+(.+)", line.strip())
            if m:
                entries.append((m.group(2), m.group(1)))
    entries.sort(key=lambda item: item[0])
    return entries


def _normalize_version(tag):
    cleaned = (tag or "").strip()
    if cleaned.startswith(("v", "V")):
        cleaned = cleaned[1:]
    return cleaned.lower()


def _strip_trailing_link_defs(lines):
    """剥离段落尾部 Keep a Changelog 风格的引用式链接定义。"""
    end = len(lines)
    while end > 0:
        line = lines[end - 1]
        if not line.strip() or LINK_DEF_RE.match(line):
            end -= 1
            continue
        break
    return lines[:end]


def _demote_headings(text, levels=1):
    """将 Markdown 段落中的 ATX 标题下移指定层级（跳过围栏代码块）。"""
    if levels <= 0:
        return text
    out = []
    fence = None
    for line in text.splitlines():
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
            elif line.lstrip().startswith(fence[0] * len(fence)) and not line.lstrip().strip(fence[0]).strip():
                fence = None
            out.append(line)
            continue
        if fence is None:
            heading = ATX_HEADING_RE.match(line)
            if heading:
                hashes = "#" * min(6, len(heading.group(1)) + levels)
                out.append(f"{hashes}{heading.group(2)}")
                continue
        out.append(line)
    return "\n".join(out)


def extract_changelog_section(text, version_tag, *, demote_headings=1):
    """从 CHANGELOG 文本中提取指定版本（二级标题）的非空正文。"""
    target = _normalize_version(version_tag)
    if not target:
        raise ValueError("版本号不能为空")

    sections = []
    collecting = False
    current = []
    fence = None

    for line in (text or "").splitlines():
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
            elif line.lstrip().startswith(fence[0] * len(fence)) and not line.lstrip().strip(fence[0]).strip():
                fence = None
            if collecting:
                current.append(line)
            continue

        if fence is None and (line.startswith("## ") or line.startswith("##\t") or line.startswith("# ")):
            if collecting:
                sections.append(current)
                collecting = False
                current = []
            match = H2_VERSION_RE.match(line)
            if match:
                label = (match.group(1) or match.group(2) or "").strip()
                if _normalize_version(label) == target:
                    collecting = True
            continue

        if collecting:
            current.append(line)

    if collecting:
        sections.append(current)

    if not sections:
        raise ValueError(f"未在更新日志中找到版本 {version_tag} 的章节")
    if len(sections) > 1:
        raise ValueError(f"更新日志中存在多个重复的版本 {version_tag} 章节")

    body_lines = _strip_trailing_link_defs(sections[0])
    body = "\n".join(body_lines).strip()
    if not body:
        raise ValueError(f"更新日志中的版本 {version_tag} 章节内容为空")
    return _demote_headings(body, levels=demote_headings)


def load_bilingual_changelog(
    version_tag,
    zh_path=DEFAULT_CHANGELOG_ZH,
    en_path=DEFAULT_CHANGELOG_EN,
):
    """读取并校验中英双语 CHANGELOG 中对应版本的非空更新说明。"""
    results = []
    for label, raw_path in (("中文", zh_path), ("英文", en_path)):
        path = Path(raw_path)
        if not path.is_file():
            raise ValueError(f"缺少{label}更新日志文件：{path}")
        try:
            section = extract_changelog_section(path.read_text(encoding="utf-8"), version_tag)
        except ValueError as exc:
            raise ValueError(f"{label}更新日志（{path}）校验失败：{exc}") from exc
        results.append(section)
    return results[0], results[1]


def build_compare_links(lock, previous_lock=None, workspace_repo="rainafter-labs/bbk-cappuccino"):
    """根据当前与上一版 release.lock.json 生成发生变更的上游与桌面仓库 Compare 链接。"""
    if not previous_lock:
        return []
    desktop_repo = "rainafter-labs/bbk-cappuccino-desktop"
    emu = lock["emulator"]
    bld = lock["blender"]
    prev_emu = previous_lock.get("emulator") or {}
    prev_bld = previous_lock.get("blender") or {}
    repos = [
        (
            "Desktop",
            desktop_repo,
            (previous_lock.get("desktop") or {}).get("commit"),
            lock["desktop"]["commit"],
            None,
            None,
        ),
        (
            "Emulator",
            emu["repo"],
            prev_emu.get("commit"),
            emu["commit"],
            prev_emu.get("git_tag"),
            emu.get("git_tag"),
        ),
        (
            "Blender",
            bld["repo"],
            prev_bld.get("commit"),
            bld["commit"],
            prev_bld.get("git_tag"),
            bld.get("git_tag"),
        ),
    ]
    links = []
    for label, repo, prev_sha, cur_sha, prev_tag, cur_tag in repos:
        if not prev_sha or not cur_sha or prev_sha == cur_sha:
            continue
        display = (
            f"{prev_tag}...{cur_tag}"
            if prev_tag and cur_tag and prev_tag != cur_tag
            else f"{prev_sha[:7]}...{cur_sha[:7]}"
        )
        url = f"https://github.com/{repo}/compare/{prev_sha[:7]}...{cur_sha[:7]}"
        links.append((label, display, url))
    return links


def render_release_notes(
    lock,
    changelog_zh,
    changelog_en,
    checksums=(),
    previous_tag=None,
    previous_lock=None,
    workspace_repo="rainafter-labs/bbk-cappuccino",
):
    product = lock.get("product") or "dev"
    workspace_sha = lock.get("workspace") or ""
    desktop_sha = lock["desktop"]["commit"]
    emu = lock["emulator"]
    bld = lock["blender"]
    desktop_repo = "rainafter-labs/bbk-cappuccino-desktop"
    emu_repo = emu["repo"]
    bld_repo = bld["repo"]

    zh_body = (changelog_zh or "").strip()
    en_body = (changelog_en or "").strip()
    if not zh_body:
        raise ValueError("中文更新日志内容不能为空")
    if not en_body:
        raise ValueError("英文更新日志内容不能为空")

    lines = [
        "[简体中文](#简体中文) | [English](#english)",
        "",
        # ===== 简体中文 =====
        "## 简体中文",
        "",
        f"**BBK Cappuccino {product}** 是步步高 i518 / i518B 音乐手机的跨平台 3D 桌面模拟器，内置桌面应用、MT6235B 模拟器内核与 1:1 3D 机身模型，本次面向五个目标平台提供七个安装包。",
        "",
        "### 组件版本清单",
        "",
        "| 组件 | 版本 / 标签 | 锁定提交 | 契约 |",
        "| --- | --- | --- | --- |",
        f"| **桌面应用（Desktop）** | `{product}` | [`{desktop_sha[:7]}`](https://github.com/{desktop_repo}/commit/{desktop_sha}) | Tauri v2 + React Three Fiber |",
        f"| **模拟器内核（Emulator Sidecar）** | [`{emu['git_tag']}`](https://github.com/{emu_repo}/releases/tag/{emu['git_tag']}) | [`{emu['commit'][:7]}`](https://github.com/{emu_repo}/commit/{emu['commit']}) | stdio 协议 `v{emu['protocolVersion']}` |",
        f"| **3D 机身资产（Blender i518）** | [`{bld['git_tag']}`](https://github.com/{bld_repo}/releases/tag/{bld['git_tag']}) | [`{bld['commit'][:7]}`](https://github.com/{bld_repo}/commit/{bld['commit']}) | Manifest `v{bld['manifestVersion']}` |",
        f"| **产品工作区（Workspace）** | `{product}` | [`{workspace_sha[:7]}`](https://github.com/{workspace_repo}/commit/{workspace_sha}) | `release.lock.json` |",
        "",
        "### 更新内容",
        "",
        zh_body,
        "",
        "### 下载与安装指南",
        "",
        "| 平台 | 安装包 | 使用方式 |",
        "| --- | --- | --- |",
        f"| **macOS (Apple Silicon / M 系列)** | `BBK-Cappuccino-{product}-macos-arm64.dmg` | 双击打开 `.dmg`，将 `BBK Cappuccino.app` 拖入 `Applications` |",
        f"| **macOS (Intel x64)** | `BBK-Cappuccino-{product}-macos-x64.dmg` | 双击打开 `.dmg`，将 `BBK Cappuccino.app` 拖入 `Applications` |",
        f"| **Windows (x64)** | `BBK-Cappuccino-{product}-windows-x64.zip` | 完整解压后运行 `bbk-cappuccino-desktop.exe`（保留同级 `vendor/` 目录） |",
        f"| **Linux (x64) 普通版** | `BBK-Cappuccino-{product}-linux-x64.AppImage` | 使用系统的 WebKitGTK 4.1、GTK 3 与 GStreamer |",
        f"| **Linux (x64) 完整版** | `BBK-Cappuccino-{product}-linux-x64-full.AppImage` | 内置 WebKitGTK、GTK 与音频插件 |",
        f"| **Linux (ARM64) 普通版** | `BBK-Cappuccino-{product}-linux-arm64.AppImage` | 使用系统的 WebKitGTK 4.1、GTK 3 与 GStreamer |",
        f"| **Linux (ARM64) 完整版** | `BBK-Cappuccino-{product}-linux-arm64-full.AppImage` | 内置 WebKitGTK、GTK 与音频插件 |",
        "",
        "**Linux** 任选对应架构的一种版本。执行 `chmod +x 文件名.AppImage` 后双击运行，首次启动会登记应用图标。两版均含模拟器和 3D 模型。",
        "",
        "> **macOS 首次运行提示**：当前开源构建未经过 Apple 商业公证，如系统提示“已损坏”或“无法验证开发者”，请在终端执行一次 `xattr -cr \"/Applications/BBK Cappuccino.app\"` 后打开。",
        ">",
        "> **合规声明**：本发行版**不包含**任何原厂固件（`ROM` / `.sym`）或受版权保护的商业资源。请在应用设置页导入您从合法持有的实体设备中提取的固件，或先使用 `Mock` 模式预览 3D 机模与按键交互。",
        "",
        "---",
        "",
        # ===== English =====
        "## English",
        "",
        f"**BBK Cappuccino {product}** is a cross-platform 3D desktop emulator for the BBK i518 / i518B music phone, combining the desktop app, MT6235B emulator engine, and 1:1 3D phone model in seven packages for five targets.",
        "",
        "### Component Versions",
        "",
        "| Component | Version / Tag | Pinned Commit | Contract |",
        "| --- | --- | --- | --- |",
        f"| **Desktop App** | `{product}` | [`{desktop_sha[:7]}`](https://github.com/{desktop_repo}/commit/{desktop_sha}) | Tauri v2 + React Three Fiber |",
        f"| **Emulator Sidecar** | [`{emu['git_tag']}`](https://github.com/{emu_repo}/releases/tag/{emu['git_tag']}) | [`{emu['commit'][:7]}`](https://github.com/{emu_repo}/commit/{emu['commit']}) | stdio protocol `v{emu['protocolVersion']}` |",
        f"| **Blender 3D Assets** | [`{bld['git_tag']}`](https://github.com/{bld_repo}/releases/tag/{bld['git_tag']}) | [`{bld['commit'][:7]}`](https://github.com/{bld_repo}/commit/{bld['commit']}) | Manifest `v{bld['manifestVersion']}` |",
        f"| **Product Workspace** | `{product}` | [`{workspace_sha[:7]}`](https://github.com/{workspace_repo}/commit/{workspace_sha}) | `release.lock.json` |",
        "",
        "### What's Changed",
        "",
        en_body,
        "",
        "### Downloads & Installation",
        "",
        "| Platform | Package | How to Install / Run |",
        "| --- | --- | --- |",
        f"| **macOS (Apple Silicon)** | `BBK-Cappuccino-{product}-macos-arm64.dmg` | Open the `.dmg` and drag `BBK Cappuccino.app` into `Applications` |",
        f"| **macOS (Intel x64)** | `BBK-Cappuccino-{product}-macos-x64.dmg` | Open the `.dmg` and drag `BBK Cappuccino.app` into `Applications` |",
        f"| **Windows (x64)** | `BBK-Cappuccino-{product}-windows-x64.zip` | Extract the full archive and run `bbk-cappuccino-desktop.exe` (keep `vendor/`) |",
        f"| **Linux (x64) Standard** | `BBK-Cappuccino-{product}-linux-x64.AppImage` | Uses system WebKitGTK 4.1, GTK 3 and GStreamer. |",
        f"| **Linux (x64) Full** | `BBK-Cappuccino-{product}-linux-x64-full.AppImage` | Includes WebKitGTK, GTK and audio plugins. |",
        f"| **Linux (ARM64) Standard** | `BBK-Cappuccino-{product}-linux-arm64.AppImage` | Uses system WebKitGTK 4.1, GTK 3 and GStreamer. |",
        f"| **Linux (ARM64) Full** | `BBK-Cappuccino-{product}-linux-arm64-full.AppImage` | Includes WebKitGTK, GTK and audio plugins. |",
        "",
        "**Linux** Choose one build for your CPU. Run `chmod +x filename.AppImage` and double-click the file. Both builds include the emulator and 3D model and register the app icon on first launch.",
        "",
        "> **macOS Gatekeeper Note**: Community builds are ad-hoc signed and not Apple-notarized. If macOS warns that the app is damaged or from an unidentified developer, run `xattr -cr \"/Applications/BBK Cappuccino.app\"` once in Terminal.",
        ">",
        "> **Compliance Notice**: This release contains **no** retail firmware binaries (`ROM` / `.sym`) or copyrighted commercial resources. Import legally dumped firmware via Settings, or explore the 3D hardware in `Mock` mode.",
        "",
    ]

    compare_links = build_compare_links(lock, previous_lock, workspace_repo)
    if previous_tag:
        lines += [
            f"**Full Workspace Diff**: https://github.com/{workspace_repo}/compare/{previous_tag}...{product}",
            "",
        ]
    if compare_links:
        formatted = " · ".join(f"{label} ([`{disp}`]({url}))" for label, disp, url in compare_links)
        lines += [
            f"**Component Diffs**: {formatted}",
            "",
        ]

    # ===== Collapsible Checksums & Source Metadata =====
    lines += [
        "<details>",
        "<summary>SHA-256 Checksums, Corresponding Source & <code>release.lock.json</code></summary>",
        "",
    ]
    if checksums:
        lines += [
            "#### SHA-256 Checksums",
            "",
            "| File | SHA-256 |",
            "| --- | --- |",
            *[f"| `{name}` | `{digest}` |" for name, digest in checksums],
            "",
        ]
    lines += [
        "#### Corresponding Source (GPL Compliance)",
        "",
        f"- Workspace: https://github.com/{workspace_repo}/tree/{workspace_sha}",
        f"- Desktop: https://github.com/{desktop_repo}/tree/{desktop_sha}",
        f"- Emulator (Source code & Unicorn source archive): https://github.com/{emu_repo}/releases/tag/{emu['git_tag']}",
        f"- Blender (3D `.blend` & export scripts): https://github.com/{bld_repo}/releases/tag/{bld['git_tag']}",
        "",
        "#### `release.lock.json`",
        "",
        "```json",
        json.dumps(lock, indent=2, ensure_ascii=False),
        "```",
        "",
        "</details>",
        "",
        encode_lock_marker(lock),
        "",
    ]
    return "\n".join(lines)


def _find_previous_release(workspace_repo, current_tag):
    """查找当前标签之前的最近一个正式发行版，返回 (tag, previous_lock)。"""
    try:
        out = subprocess.check_output(
            ["gh", "api", f"repos/{workspace_repo}/releases?per_page=20"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        releases = json.loads(out)
    except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError):
        return None, None

    for rel in releases:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        tag = rel.get("tag_name")
        if not tag or tag == current_tag:
            continue
        prev_lock = extract_lock_from_body(rel.get("body", ""))
        if not prev_lock:
            # 兼容早期（如 v0.1.0）把 release.lock.json 作为 Asset 挂载的发行版
            try:
                raw = subprocess.check_output(
                    ["gh", "release", "download", tag, "-R", workspace_repo, "-p", "release.lock.json", "-O", "-"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                )
                prev_lock = json.loads(raw)
            except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError):
                prev_lock = None
        return tag, prev_lock
    return None, None


def _ensure_utf8_stdio():
    # Why: Windows 默认 stdout/stderr 为 cp1252，输出中文校验提示或 Markdown 文本时会触发 UnicodeEncodeError。
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="生成或校验 BBK Cappuccino 双语发行说明")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_draft = sub.add_parser("draft-body", help="生成草稿占位正文（内嵌锁定清单标记）")
    p_draft.add_argument("lock_file")
    p_draft.add_argument("--output", default=None)

    p_extract = sub.add_parser("extract-lock", help="从 Release 正文提取内嵌的 release.lock.json")
    p_extract.add_argument("body_file")
    p_extract.add_argument("--output", required=True)

    p_check = sub.add_parser("check-changelog", help="校验中英双语 CHANGELOG 是否包含指定版本章节")
    p_check.add_argument("version_tag")
    p_check.add_argument("--changelog-zh", default=str(DEFAULT_CHANGELOG_ZH))
    p_check.add_argument("--changelog-en", default=str(DEFAULT_CHANGELOG_EN))

    p_gen = sub.add_parser("generate", help="基于双语 CHANGELOG 生成最终 Release Notes")
    p_gen.add_argument("lock_file")
    p_gen.add_argument("--checksums-dir", default=None)
    p_gen.add_argument("--changelog-zh", default=str(DEFAULT_CHANGELOG_ZH))
    p_gen.add_argument("--changelog-en", default=str(DEFAULT_CHANGELOG_EN))
    p_gen.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "rainafter-labs/bbk-cappuccino"))
    p_gen.add_argument("--no-gh", action="store_true", help="离线模式，不调用 gh API 查询上一发行版")
    p_gen.add_argument("--output", default=None)

    args = parser.parse_args(argv)
    if args.cmd == "draft-body":
        lock = json.loads(Path(args.lock_file).read_text(encoding="utf-8"))
        text = (
            f"Draft release for `{lock.get('product', 'dev')}` (building 7 packages for 5 targets...).\n\n"
            f"{encode_lock_marker(lock)}\n"
        )
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
    elif args.cmd == "extract-lock":
        body = Path(args.body_file).read_text(encoding="utf-8")
        lock = extract_lock_from_body(body)
        if not lock:
            sys.exit("未在 Release 正文中找到内嵌的 release.lock.json 标记")
        Path(args.output).write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    elif args.cmd == "check-changelog":
        try:
            load_bilingual_changelog(args.version_tag, args.changelog_zh, args.changelog_en)
        except ValueError as exc:
            sys.exit(str(exc))
        print(f"已验证双语更新日志包含版本 {args.version_tag}")
    elif args.cmd == "generate":
        lock = json.loads(Path(args.lock_file).read_text(encoding="utf-8"))
        product = lock.get("product")
        try:
            changelog_zh, changelog_en = load_bilingual_changelog(
                product, args.changelog_zh, args.changelog_en
            )
        except ValueError as exc:
            sys.exit(str(exc))
        checksums = parse_checksum_files(args.checksums_dir) if args.checksums_dir else []
        prev_tag, prev_lock = (None, None)
        if not args.no_gh:
            prev_tag, prev_lock = _find_previous_release(args.repo, product)
        body = render_release_notes(
            lock,
            changelog_zh=changelog_zh,
            changelog_en=changelog_en,
            checksums=checksums,
            previous_tag=prev_tag,
            previous_lock=prev_lock,
            workspace_repo=args.repo,
        )
        if args.output:
            Path(args.output).write_text(body, encoding="utf-8")
        else:
            sys.stdout.write(body)


if __name__ == "__main__":
    main()

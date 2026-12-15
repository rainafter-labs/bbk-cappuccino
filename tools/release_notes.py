# SPDX-License-Identifier: GPL-3.0-or-later
"""生成中英双语产品发行说明，并支持在 Release 正文中嵌入/提取 release.lock.json 标记。"""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys

LOCK_MARKER_RE = re.compile(r"<!--\s*bbk-release-lock-b64:([A-Za-z0-9+/=]+)\s*-->")

TYPE_LABELS = {
    "feat": ("新特性", "Features"),
    "fix": ("缺陷修复", "Bug Fixes"),
    "perf": ("性能优化", "Performance"),
    "refactor": ("架构重构", "Refactoring"),
    "docs": ("文档更新", "Documentation"),
    "test": ("测试验证", "Tests"),
    "chore": ("工程与构建", "Chore & CI"),
    "other": ("其他变更", "Other Changes"),
}

COMMIT_TYPE_RE = re.compile(r"^(feat|fix|perf|refactor|docs|test|chore|style|ci|build)(?:\([^)]+\))?!?:\s*(.+)$")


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


def _gh_commits(repo, endpoint, selector):
    """保留完整提交消息，读取可选的英文发行说明。"""
    try:
        out = subprocess.check_output(
            ["gh", "api", f"repos/{repo}/{endpoint}", "--jq",
             f"{selector} | map({{sha: .sha[0:7], message: .commit.message}})"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        rows = json.loads(out)
    except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError):
        return []
    commits = []
    for row in rows:
        subject, _, body = row["message"].partition("\n")
        english = re.search(r"^Release-note-en:[ \t]*(.+)$", body, re.I | re.M)
        commits.append({
            "sha": row["sha"], "subject": subject.strip(), "repo": repo,
            "english": english[1].strip() if english else "",
        })
    return commits


def _gh_compare_commits(repo, base_sha, head_sha):
    if not base_sha or not head_sha or base_sha == head_sha:
        return []
    return _gh_commits(repo, f"compare/{base_sha}...{head_sha}", ".commits")


def _gh_recent_commits(repo, head_sha, limit=15):
    if not head_sha:
        return []
    return _gh_commits(repo, f"commits?sha={head_sha}&per_page={limit}", ".")


def fetch_cross_repo_changes(lock, previous_lock=None, workspace_repo="rainafter-labs/bbk-cappuccino"):
    """按仓库采集与上一发行版之间的提交增量（首个版本则取近期提交）。"""
    repos = [
        ("Desktop", "rainafter-labs/bbk-cappuccino-desktop",
         (previous_lock or {}).get("desktop", {}).get("commit"),
         lock["desktop"]["commit"]),
        ("Emulator", lock["emulator"]["repo"],
         (previous_lock or {}).get("emulator", {}).get("commit"),
         lock["emulator"]["commit"]),
        ("Blender", lock["blender"]["repo"],
         (previous_lock or {}).get("blender", {}).get("commit"),
         lock["blender"]["commit"]),
        ("Workspace", workspace_repo,
         (previous_lock or {}).get("workspace"),
         lock.get("workspace")),
    ]
    grouped = {}
    for label, repo, prev_sha, cur_sha in repos:
        if prev_sha:
            items = _gh_compare_commits(repo, prev_sha, cur_sha)
        else:
            items = _gh_recent_commits(repo, cur_sha, limit=12 if label == "Desktop" else 6)
        if items:
            grouped[label] = {
                "repo": repo,
                "prev": prev_sha,
                "cur": cur_sha,
                "commits": items,
            }
    return grouped


def _classify_commit(subject):
    match = COMMIT_TYPE_RE.match(subject)
    if not match:
        return "other", subject
    kind = match.group(1)
    if kind in ("style", "ci", "build"):
        kind = "chore"
    return kind, match.group(2).strip()


ENGLISH_TITLES = Path(__file__).resolve().parents[1] / "docs/changelogs/english.json"
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af]")


def _english_description(item, desc, titles):
    # 提交前缀、范围和表情可能随提交整理变化，译文只匹配正文。
    title = re.sub(r"^[^\w]+\s+", "", desc)
    for candidate in (item.get("english"), titles.get(title), desc):
        if candidate and re.search("[a-zA-Z]", candidate) and not HAN.search(candidate):
            return candidate
    return None


def _format_changes_block(changes, lang):
    if not changes:
        return ["_暂无跨仓库增量提交记录。_" if lang == "zh" else "_No cross-repository commit diff available._"]
    titles = json.loads(ENGLISH_TITLES.read_text(encoding="utf-8")) if lang == "en" else {}
    lines = []
    for label, info in changes.items():
        repo = info["repo"]
        compare_hint = ""
        if info["prev"] and info["cur"] and info["prev"] != info["cur"]:
            compare_hint = f" · [`{info['prev'][:7]}...{info['cur'][:7]}`](https://github.com/{repo}/compare/{info['prev'][:7]}...{info['cur'][:7]})"
        lines.append(f"#### {label} (`{repo}`){compare_hint}")
        lines.append("")
        buckets = {}
        for item in info["commits"]:
            kind, desc = _classify_commit(item["subject"])
            if lang == "en":
                desc = _english_description(item, desc, titles)
                if not desc:
                    print(f"缺少英文发行说明：{repo}@{item['sha']} {item['subject']}", file=sys.stderr)
            buckets.setdefault(kind, []).append((item["sha"], desc))
        for kind in ("feat", "fix", "perf", "refactor", "docs", "test", "chore", "other"):
            entries = buckets.get(kind)
            if not entries:
                continue
            zh_lbl, en_lbl = TYPE_LABELS[kind]
            lbl = zh_lbl if lang == "zh" else en_lbl
            untranslated = []
            for sha, desc in entries:
                link = f"[`{sha}`](https://github.com/{repo}/commit/{sha})"
                if desc:
                    lines.append(f"- **[{lbl}]** {desc} ({link})")
                else:
                    untranslated.append(link)
            if untranslated:
                lines.append(f"- **[{lbl}]** {', '.join(untranslated)}")
        lines.append("")
    return lines


def render_release_notes(
    lock,
    checksums=(),
    changes=None,
    previous_tag=None,
    manual_notes=None,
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

    lines = [
        "[简体中文](#简体中文) | [English](#english)",
        "",
    ]
    if manual_notes and manual_notes.strip():
        lines += [manual_notes.strip(), "", "---", ""]

    # ===== 简体中文 =====
    lines += [
        "## 简体中文",
        "",
        f"**BBK Cappuccino {product}** 整合了桌面应用壳、MT6235B 模拟器 Sidecar 与 1:1 Blender i518 3D 资产，提供面向五个目标平台的七个安装包。",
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
        *_format_changes_block(changes or {}, "zh"),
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
    ]

    # ===== English =====
    lines += [
        "## English",
        "",
        f"**BBK Cappuccino {product}** bundles the Tauri v2 3D desktop shell, the MT6235B emulator sidecar, and 1:1 Blender i518 3D assets in seven packages for five targets.",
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
        *_format_changes_block(changes or {}, "en"),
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

    if previous_tag:
        lines += [
            f"**Full Workspace Diff**: https://github.com/{workspace_repo}/compare/{previous_tag}...{product}",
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成或读取 BBK Cappuccino 双语发行说明")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_draft = sub.add_parser("draft-body", help="生成草稿占位正文（内嵌锁定清单标记）")
    p_draft.add_argument("lock_file")
    p_draft.add_argument("--output", default=None)

    p_extract = sub.add_parser("extract-lock", help="从 Release 正文提取内嵌的 release.lock.json")
    p_extract.add_argument("body_file")
    p_extract.add_argument("--output", required=True)

    p_gen = sub.add_parser("generate", help="生成最终双语 Release Notes")
    p_gen.add_argument("lock_file")
    p_gen.add_argument("--checksums-dir", default=None)
    p_gen.add_argument("--manual-notes", default=None)
    p_gen.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "rainafter-labs/bbk-cappuccino"))
    p_gen.add_argument("--no-gh", action="store_true", help="离线模式，不调用 gh API 查询历史提交")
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
    elif args.cmd == "generate":
        lock = json.loads(Path(args.lock_file).read_text(encoding="utf-8"))
        checksums = parse_checksum_files(args.checksums_dir) if args.checksums_dir else []
        manual = None
        if args.manual_notes and Path(args.manual_notes).is_file():
            manual = Path(args.manual_notes).read_text(encoding="utf-8")
        prev_tag, prev_lock, changes = None, None, {}
        if not args.no_gh:
            prev_tag, prev_lock = _find_previous_release(args.repo, lock.get("product"))
            changes = fetch_cross_repo_changes(lock, prev_lock, args.repo)
        body = render_release_notes(
            lock,
            checksums=checksums,
            changes=changes,
            previous_tag=prev_tag,
            manual_notes=manual,
            workspace_repo=args.repo,
        )
        if args.output:
            Path(args.output).write_text(body, encoding="utf-8")
        else:
            sys.stdout.write(body)


if __name__ == "__main__":
    main()

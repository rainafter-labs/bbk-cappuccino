"""BBK Cappuccino 发 PR 前仓库卫生静态检查（禁止跟踪固件、镜像、本机覆写与构建产物）。"""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SUBREPOS = (".", "emulator", "blender", "desktop")

FORBIDDEN_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(^|/)upstreams\.local\.toml$"), "禁止提交本机上游覆写文件（请仅保留 upstreams.local.toml.example）"),
    (re.compile(r"\.(?:rom|qcow2|img|iso|dmg|exe|msi|AppImage|pkg\.tar\.zst)$", re.IGNORECASE), "禁止提交固件、磁盘镜像或安装包产物"),
    (re.compile(r"(^|/)\.build/"), "禁止提交 .build/ 临时锁定与缓存目录"),
)


def find_forbidden_tracked_paths(paths: list[str]) -> list[tuple[str, str]]:
    violations: list[tuple[str, str]] = []
    for raw in paths:
        normalized = raw.replace("\\", "/")
        for pattern, reason in FORBIDDEN_RULES:
            if pattern.search(normalized):
                violations.append((normalized, reason))
                break
    return violations


def _git_ls_files(repo_dir: Path) -> list[str]:
    out = subprocess.check_output(
        ["git", "-C", str(repo_dir), "ls-files", "-z"],
        text=False,
    ).decode("utf-8")
    return [p for p in out.split("\0") if p]


def main() -> int:
    all_violations: list[tuple[str, str, str]] = []
    for rel_repo in SUBREPOS:
        repo_dir = (ROOT / rel_repo).resolve()
        if not (repo_dir / ".git").exists():
            continue
        tracked = _git_ls_files(repo_dir)
        for path_str, reason in find_forbidden_tracked_paths(tracked):
            all_violations.append((rel_repo, path_str, reason))
        for diff_args in (["diff", "--cached", "--check"], ["diff", "--check"]):
            proc = subprocess.run(
                ["git", "-C", str(repo_dir), *diff_args],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                all_violations.append((rel_repo, " ".join(diff_args), proc.stdout.strip() or proc.stderr.strip()))

    if all_violations:
        print("[verify-pr] 检测到仓库卫生违规：", file=sys.stderr)
        for repo, item, reason in all_violations:
            print(f"  - [{repo}] {item}: {reason}", file=sys.stderr)
        return 1

    print("[verify-pr] 仓库产物红线与 diff 空白检查通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

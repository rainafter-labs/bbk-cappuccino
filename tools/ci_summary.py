# SPDX-License-Identifier: GPL-3.0-or-later
"""生成清晰的 GitHub Actions Job Summary（版本锁定摘要 + 多套件测试报告）。"""

import argparse
import json
import os
from pathlib import Path
import re
import sys


def _short_sha(sha):
    return sha[:7] if sha else "-"


def _commit_link(repo, sha):
    if not sha:
        return "-"
    return f"[`{_short_sha(sha)}`](https://github.com/{repo}/commit/{sha})"


def _release_link(repo, tag):
    if not tag:
        return "-"
    return f"[`{tag}`](https://github.com/{repo}/releases/tag/{tag})"


def render_resolve_summary(lock, workspace_repo="rainafter-labs/bbk-cappuccino"):
    """将 release.lock.json 渲染为易读的 Markdown 表格 + 可折叠 JSON。"""
    product = lock.get("product") or "-"
    workspace_sha = lock.get("workspace") or ""
    desktop = lock.get("desktop") or {}
    emu = lock.get("emulator") or {}
    bld = lock.get("blender") or {}

    desktop_repo = "rainafter-labs/bbk-cappuccino-desktop"
    emu_repo = emu.get("repo", "rainafter-labs/bbk-cappuccino-emulator")
    bld_repo = bld.get("repo", "rainafter-labs/bbk-cappuccino-blender")
    artifact_count = len(emu.get("artifacts") or {})
    desktop_status = "✅ Clean" if not desktop.get("dirty") else "⚠️ Dirty"

    lines = [
        "## Release Version Lock Summary",
        "",
        f"- **Product Ref**: `{product}`",
        f"- **Workspace Commit**: {_commit_link(workspace_repo, workspace_sha)}",
        f"- **Lock Schema**: `v{lock.get('schema', 1)}`",
        "",
        "| Component | Version / Tag | Commit | Contract | Details |",
        "| --- | --- | --- | --- | --- |",
        f"| **Desktop** | `{desktop_repo.split('/')[-1]}` | {_commit_link(desktop_repo, desktop.get('commit', ''))} | Tauri v2 | {desktop_status} |",
        f"| **Emulator** | {_release_link(emu_repo, emu.get('git_tag', ''))} (`{emu.get('version', '-')}`) | {_commit_link(emu_repo, emu.get('commit', ''))} | protocol `v{emu.get('protocolVersion', '-')}` | {artifact_count} target sidecars |",
        f"| **Blender** | {_release_link(bld_repo, bld.get('git_tag', ''))} (`{bld.get('version', '-')}`) | {_commit_link(bld_repo, bld.get('commit', ''))} | manifest `v{bld.get('manifestVersion', '-')}` | Web GLB archive |",
        "",
        "<details>",
        "<summary>完整 <code>release.lock.json</code></summary>",
        "",
        "```json",
        json.dumps(lock, indent=2, ensure_ascii=False),
        "```",
        "",
        "</details>",
        "",
    ]
    return "\n".join(lines)


def _decode_vitest_pkg(filename):
    stem = filename[:-5] if filename.endswith(".json") else filename
    if "__" in stem:
        scope, rest = stem.split("__", 1)
        return f"@{scope}/{rest.replace('__', '/')}"
    return stem


def _fmt_ms(ms):
    if ms is None or ms <= 0:
        return "<0.01s"
    return f"{ms / 1000:.2f}s" if ms >= 1000 else f"{int(round(ms))}ms"


def parse_vitest_dir(report_dir, workspace_root=None):
    rows = []
    details = []
    root_path = Path(workspace_root).resolve() if workspace_root else None
    directory = Path(report_dir)
    if not directory.is_dir():
        return rows, details

    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        pkg = _decode_vitest_pkg(path.name)
        results = data.get("testResults") or []
        passed = int(data.get("numPassedTests", 0))
        failed = int(data.get("numFailedTests", 0))
        skipped = int(data.get("numPendingTests", 0)) + int(data.get("numTodoTests", 0))
        duration_ms = sum(max(0, float(r.get("endTime", 0)) - float(r.get("startTime", 0))) for r in results)
        ok = bool(data.get("success")) and failed == 0
        rows.append({
            "name": f"`{pkg}`",
            "category": "Frontend (Vitest)",
            "files": len(results),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "duration": _fmt_ms(duration_ms),
            "ok": ok,
        })
        details.append(f"- **`{pkg}`** ({passed} passed" + (f", {failed} failed" if failed else "") + (f", {skipped} skipped" if skipped else "") + ")")
        for suite in results:
            suite_path = Path(suite.get("name", ""))
            if root_path:
                try:
                    display = suite_path.resolve().relative_to(root_path).as_posix()
                except ValueError:
                    display = suite_path.name
            else:
                display = suite_path.name
            icon = "✅" if suite.get("status") == "passed" else "❌"
            tests = len(suite.get("assertionResults") or [])
            dur = max(0, float(suite.get("endTime", 0)) - float(suite.get("startTime", 0)))
            details.append(f"  - {icon} `{display}` ({tests} tests · {_fmt_ms(dur)})")
    return rows, details


def parse_cargo_test_log(name, text):
    matches = re.findall(
        r"test result:\s+(\w+)\.\s+(\d+)\s+passed;\s+(\d+)\s+failed;\s+(\d+)\s+ignored;\s+\d+\s+measured;\s+\d+\s+filtered out;\s+finished in\s+([0-9.]+)s",
        text,
    )
    if not matches:
        return None
    passed = sum(int(m[1]) for m in matches)
    failed = sum(int(m[2]) for m in matches)
    skipped = sum(int(m[3]) for m in matches)
    seconds = sum(float(m[4]) for m in matches)
    ok = all(m[0] == "ok" for m in matches) and failed == 0
    return {
        "name": name,
        "category": "Rust (Cargo)",
        "files": len(matches),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "duration": f"{seconds:.2f}s",
        "ok": ok,
    }


def parse_python_unittest_log(name, text):
    run_match = re.search(r"Ran\s+(\d+)\s+tests?\s+in\s+([0-9.]+)s", text)
    if not run_match:
        return None
    total = int(run_match.group(1))
    seconds = float(run_match.group(2))
    failed = 0
    skipped = 0
    fail_m = re.search(r"failures=(\d+)", text)
    err_m = re.search(r"errors=(\d+)", text)
    skip_m = re.search(r"skipped=(\d+)", text)
    if fail_m:
        failed += int(fail_m.group(1))
    if err_m:
        failed += int(err_m.group(1))
    if skip_m:
        skipped += int(skip_m.group(1))
    passed = max(0, total - failed - skipped)
    ok = failed == 0 and bool(re.search(r"^OK\b", text, re.MULTILINE))
    return {
        "name": name,
        "category": "Python (unittest)",
        "files": 1,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "duration": f"{seconds:.2f}s",
        "ok": ok,
    }


def parse_pytest_log(name, text):
    summary_m = re.search(r"(\d+)\s+passed(?:,\s+(\d+)\s+failed)?(?:,\s+(\d+)\s+skipped)?.*in\s+([0-9.]+)s", text)
    if not summary_m:
        return None
    passed = int(summary_m.group(1))
    failed = int(summary_m.group(2) or 0)
    skipped = int(summary_m.group(3) or 0)
    seconds = float(summary_m.group(4))
    return {
        "name": name,
        "category": "Python (pytest)",
        "files": 1,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "duration": f"{seconds:.2f}s",
        "ok": failed == 0,
    }


def render_test_summary(title, vitest_dir=None, log_suites=(), workspace_root=None):
    rows = []
    details = []
    if vitest_dir:
        v_rows, v_details = parse_vitest_dir(vitest_dir, workspace_root)
        rows.extend(v_rows)
        details.extend(v_details)

    parsers = {
        "cargo": parse_cargo_test_log,
        "unittest": parse_python_unittest_log,
        "pytest": parse_pytest_log,
    }
    for suite_name, kind, log_path in log_suites:
        path = Path(log_path)
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        parsed = parsers[kind](suite_name, text)
        if parsed:
            rows.append(parsed)
        else:
            rows.append({
                "name": suite_name,
                "category": kind,
                "files": 1,
                "passed": 0,
                "failed": 1,
                "skipped": 0,
                "duration": "-",
                "ok": False,
            })

    lines = [f"## {title}", ""]
    if not rows:
        lines.append("_未采集到测试结果。_")
        lines.append("")
        return "\n".join(lines)

    lines.append("| Suite | Type | Targets | Passed | Failed | Skipped | Duration | Status |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |")
    for row in rows:
        icon = "✅" if row["ok"] else "❌"
        lines.append(
            f"| {row['name']} | {row['category']} | {row['files']} | {row['passed']} | {row['failed']} | {row['skipped']} | {row['duration']} | {icon} |"
        )
    total_files = sum(r["files"] for r in rows)
    total_passed = sum(r["passed"] for r in rows)
    total_failed = sum(r["failed"] for r in rows)
    total_skipped = sum(r["skipped"] for r in rows)
    all_ok = all(r["ok"] for r in rows)
    lines.append(
        f"| **Total ({len(rows)} suites)** | - | **{total_files}** | **{total_passed}** | **{total_failed}** | **{total_skipped}** | - | **{'✅' if all_ok else '❌'}** |"
    )

    if details:
        lines += ["", "<details>", "<summary>Frontend Test Files Breakdown</summary>", "", *details, "", "</details>"]
    lines.append("")
    return "\n".join(lines)


def _write_output(markdown, output_path):
    if output_path:
        with open(output_path, "a", encoding="utf-8") as stream:
            stream.write(markdown + "\n")
    else:
        sys.stdout.write(markdown)


def _ensure_utf8_stdio():
    # Why: Windows 默认 stdout/stderr 为 cp1252，直接写出包含状态 emoji 的摘要文本会触发编码异常。
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="生成 GitHub Actions Job Summary")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lock = sub.add_parser("resolve-lock", help="渲染 release.lock.json 摘要")
    p_lock.add_argument("lock_file", help="release.lock.json 路径")
    p_lock.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "rainafter-labs/bbk-cappuccino"))
    p_lock.add_argument("--output", default=os.environ.get("GITHUB_STEP_SUMMARY"))

    p_test = sub.add_parser("test-report", help="聚合 Vitest / Cargo / Python 测试摘要")
    p_test.add_argument("--title", required=True)
    p_test.add_argument("--vitest-dir", default=None)
    p_test.add_argument("--workspace-root", default=os.getcwd())
    p_test.add_argument("--log-suite", action="append", default=[],
                        help="格式：名称::类型(cargo|unittest|pytest)::日志路径")
    p_test.add_argument("--output", default=os.environ.get("GITHUB_STEP_SUMMARY"))

    args = parser.parse_args(argv)
    if args.cmd == "resolve-lock":
        lock = json.loads(Path(args.lock_file).read_text(encoding="utf-8"))
        _write_output(render_resolve_summary(lock, args.repo), args.output)
    elif args.cmd == "test-report":
        parsed_suites = []
        for spec in args.log_suite:
            parts = spec.split("::", 2)
            if len(parts) != 3:
                parser.error(f"非法 --log-suite 参数：{spec}")
            parsed_suites.append(tuple(parts))
        md = render_test_summary(args.title, args.vitest_dir, parsed_suites, args.workspace_root)
        _write_output(md, args.output)


if __name__ == "__main__":
    main()

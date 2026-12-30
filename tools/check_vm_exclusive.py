"""检查本机 mac26 / win11 测试虚拟机串行互斥状态，防止双 VM 并发拖垮宿主。"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

VALID_TARGETS = ("mac26", "win11")


def evaluate_vm_exclusivity(target: str, running_vms: dict[str, bool]) -> list[str]:
    if target not in VALID_TARGETS:
        return [f"未知虚拟机目标：{target}（仅支持 {', '.join(VALID_TARGETS)}）"]
    peer = "win11" if target == "mac26" else "mac26"
    if running_vms.get(peer, False):
        stop_hint = (
            "virsh --connect qemu:///system shutdown win11"
            if peer == "win11"
            else "reims-local stop Mac26"
        )
        return [
            f"禁止同时运行 mac26 与 win11：准备测试 {target}，但检测到 {peer} 仍在运行（请先执行 `{stop_hint}` 并确认关机后再切换）。"
        ]
    return []


def detect_running_vms() -> dict[str, bool]:
    win11_running = False
    if shutil.which("virsh"):
        proc = subprocess.run(
            ["virsh", "--connect", "qemu:///system", "domstate", "win11"],
            capture_output=True,
            text=True,
            check=False,
        )
        win11_running = proc.returncode == 0 and "running" in proc.stdout.lower()

    mac26_running = False
    if shutil.which("pgrep"):
        proc = subprocess.run(
            ["pgrep", "-f", "qemu-system-x86_64.*Mac26|reims.*Mac26"],
            capture_output=True,
            text=True,
            check=False,
        )
        mac26_running = proc.returncode == 0 and bool(proc.stdout.strip())

    return {"mac26": mac26_running, "win11": win11_running}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="检查 mac26 / win11 虚拟机串行互斥前置条件")
    parser.add_argument("target", choices=VALID_TARGETS, help="准备启动或测试的目标虚拟机")
    args = parser.parse_args(argv)

    running = detect_running_vms()
    errors = evaluate_vm_exclusivity(args.target, running)
    if errors:
        for err in errors:
            print(f"[check-vm] {err}", file=sys.stderr)
        return 1
    print(f"[check-vm] 通过：允许串行操作 {args.target}（当前状态：{running}）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

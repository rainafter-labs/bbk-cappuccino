"""多仓库开发与产品制品入口。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
BLENDER = ROOT / "blender"
BUILD = ROOT / ".build"
LOCK = BUILD / "release.lock.json"
CLI = "tools/upstreams/src/cli.mjs"


def run(*args, cwd=DESKTOP, env=None):
    print("+", *map(str, args), flush=True)
    subprocess.run([shutil.which(args[0]) or args[0], *args[1:]], cwd=cwd, check=True, env=env)


def doctor():
    required = ("git", "just", "meta", "node", "pnpm", "cargo", "uv", "blender", "tar", "zstd")
    missing = [name for name in required if not shutil.which(name)]
    if missing:
        sys.exit("缺少工具 " + ", ".join(missing))
    for name in required:
        output = subprocess.check_output([shutil.which(name), "--version"], text=True)
        print(output.splitlines()[0])


def export():
    version = os.getenv("BBK_ASSET_VERSION")
    if not version:
        tag = subprocess.check_output(["git", "describe", "--tags", "--abbrev=0",
                                       "--match", "v[0-9]*"], cwd=BLENDER, text=True)
        version = tag.strip().removeprefix("v")
    run("blender", "--background", "i518.blend", "--python-exit-code", "1",
        "--python", "scripts/export_web.py", "--", "--out", "dist/web", "--version", version, cwd=BLENDER)
    run(sys.executable, "scripts/verify_web_export.py", "--dir", "dist/web", "--zip",
        f"dist/bbk-i518-web-{version}.zip", "--sums", "dist/SHA256SUMS", "--blend", "i518.blend", cwd=BLENDER)


def resolve():
    BUILD.mkdir(exist_ok=True)
    temp = BUILD / f"lock-{os.getpid()}.json"
    run("node", CLI, "resolve", temp)
    temp.replace(LOCK)


def sync(remote=False):
    env = os.environ.copy()
    if remote:
        if "BBK_RELEASE_LOCK" not in env:
            if not LOCK.exists():
                resolve()
            env["BBK_RELEASE_LOCK"] = str(LOCK)
        env["BBK_RELEASE_LOCK"] = str(Path(env["BBK_RELEASE_LOCK"]).resolve())
    else:
        env.pop("BBK_RELEASE_LOCK", None)
        local = DESKTOP / "upstreams.local.toml"
        if not local.exists():
            shutil.copyfile(DESKTOP / "upstreams.local.toml.example", local)
        if not (BLENDER / "dist/web/manifest.json").exists():
            export()
    run("node", CLI, "fetch", env=env)
    run("node", CLI, "verify", env=env)
    run("pnpm", "build")


def main(command):
    if command == "doctor":
        doctor()
    elif command == "bootstrap":
        run("uv", "sync", "--frozen", cwd=ROOT / "emulator")
        run("pnpm", "install", "--frozen-lockfile")
        sync()
    elif command == "assets":
        export()
        sync()
    elif command == "resolve":
        resolve()
    elif command in ("sync", "release"):
        sync(command == "release")
    elif command == "versions":
        run("node", CLI, "info")
    else:
        sys.exit("未知命令 " + command)


if __name__ == "__main__":
    main(sys.argv[1])

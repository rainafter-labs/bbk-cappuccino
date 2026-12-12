"""按白名单组装可移植发行目录，不复制开发机配置与固件。"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "desktop"
VENDOR = APP / "vendor"
OUTPUT = ROOT / ".build"


def stage(dest, profile):
    resolved = json.loads((VENDOR / "upstreams.resolved.json").read_bytes())
    lock = json.loads((VENDOR / "release.lock.json").read_bytes())
    triple = resolved["targetTriple"]
    for name in ("blender", "emulator"):
        source = resolved[name]
        if source["mode"] != "remote" or any(source[k] != lock[name][k] for k in ("repo", "version", "commit")):
            sys.exit(f"拒绝打包未锁定的组件 {name}")
    if profile == "release" and (lock["desktop"]["dirty"] or
        subprocess.check_output(["git", "status", "--porcelain"], cwd=APP)):
        sys.exit("正式打包需要干净的桌面仓库")
    subprocess.run(["node", "tools/upstreams/src/cli.mjs", "verify"], cwd=APP, check=True)
    exe = "bbk-cappuccino-desktop" + (".exe" if os.name == "nt" else "")
    shutil.copy2(APP / "target" / profile / exe, dest)
    for name in ("upstreams.toml", "LICENSE"):
        shutil.copy2(APP / name, dest)
    sidecar = Path("emulator/sidecar") / triple
    shutil.copytree(VENDOR / sidecar, dest / "vendor" / sidecar, symlinks=True)
    for name in ("upstreams.resolved.json", "release.lock.json"):
        shutil.copy2(VENDOR / name, dest / "vendor")
    for name in ("LICENSE", "ATTRIBUTION.md"):
        shutil.copy2(VENDOR / "blender/i518" / name, dest / ("Blender-" + name))
    shutil.copytree(VENDOR / "blender/i518/LICENSES", dest / "LICENSES")
    return triple


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        dest = Path(tmp) / "BBK-Cappuccino"
        dest.mkdir()
        target = stage(dest, "release")
        archive = Path(shutil.make_archive(str(OUTPUT / ("BBK-Cappuccino-" + target)),
                       "zip" if os.name == "nt" else "gztar", tmp, dest.name))
        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        Path(str(archive) + ".sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
        print(archive)

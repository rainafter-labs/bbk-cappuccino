# SPDX-License-Identifier: GPL-3.0-or-later
"""按白名单组装可移植发行目录，不复制开发机配置与固件。"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from distribution import check_sidecar, prepare_distribution

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "desktop"
VENDOR = APP / "vendor"
OUTPUT = ROOT / ".build"


def stage(dest, profile):
    info = json.loads(subprocess.check_output(["node", "tools/upstreams/src/cli.mjs", "info"], cwd=APP))
    manifest_root = Path(info.get("manifestRoot", VENDOR))
    resolved = json.loads((manifest_root / "upstreams.resolved.json").read_bytes())
    lock = json.loads((manifest_root / "release.lock.json").read_bytes())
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
    bundle = check_sidecar(VENDOR / sidecar, lock["emulator"], triple)
    staged = dest / "vendor" / sidecar / bundle.name
    shutil.copytree(bundle, staged, symlinks=True)
    for name in ("upstreams.resolved.json", "release.lock.json"):
        shutil.copy2(manifest_root / name, dest / "vendor")
    for name in ("LICENSE", "ATTRIBUTION.md"):
        shutil.copy2(VENDOR / "blender/i518" / name, dest / ("Blender-" + name))
    shutil.copytree(VENDOR / "blender/i518/LICENSES", dest / "LICENSES")
    prepare_distribution(ROOT, dest, lock, triple, staged, dest.parent / f"BBK-Cappuccino-{triple}-sources.zip")
    return triple


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        dest = Path(tmp) / "BBK-Cappuccino"
        dest.mkdir()
        target = stage(dest, "release")
        archive = Path(shutil.make_archive(str(Path(tmp) / ("BBK-Cappuccino-" + target)),
                       "zip" if os.name == "nt" else "gztar", tmp, dest.name))
        for artifact in (Path(tmp) / f"BBK-Cappuccino-{target}-sources.zip", archive):
            with artifact.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            artifact.replace(OUTPUT / artifact.name)
            (OUTPUT / (artifact.name + ".sha256")).write_text(
                f"{digest}  {artifact.name}\n", encoding="ascii", newline="\n")
            print(OUTPUT / artifact.name)

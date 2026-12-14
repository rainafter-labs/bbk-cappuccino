# SPDX-License-Identifier: GPL-3.0-or-later
"""汇总分发许可、校验随包交付的 Sidecar 与依赖，并生成对应源码说明。"""

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tomllib


# 部分 npm 包和 crate 省略了上游仓库根目录中的许可。按组件补齐，新增缺失项须人工审核。
SUPPLEMENTS = {
    "Inflector": "Inflector", "alloc-stdlib": "alloc-stdlib",
    "selectors": "MPL-2.0", "@mediapipe/tasks-vision": "Apache-2.0", "draco3d": "Apache-2.0",
    **dict.fromkeys((
        "@react-three/fiber", "maath", "stats-gl", "dlopen2", "dlopen2_derive", "libappindicator-sys",
        "specta", "specta-macros", "specta-serde", "specta-typescript", "specta-util",
        "tauri-plugin", "tauri-specta-macros", "webview2-com", "webview2-com-macros", "webview2-com-sys",
        "block2", "dispatch2", "objc2", "objc2-app-kit", "objc2-core-foundation", "objc2-core-graphics",
        "objc2-encode", "objc2-exception-helper", "objc2-foundation", "objc2-io-surface",
        "objc2-quartz-core", "objc2-uniform-type-identifiers", "objc2-web-kit",
    ), "MIT"),
}


def verify_checksum(path, digest):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"缺少常规文件 {path}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 校验失败 {path.name}")


def check_sources(folder):
    seen = set()
    for line in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([\w.-]+\.tar\.(?:gz|bz2))", line)
        if not match or match[2] in seen:
            raise ValueError(f"非法源码清单行 {line!r}")
        verify_checksum(folder / match[2], match[1])
        seen.add(match[2])
    if seen != {p.name for p in folder.iterdir()} - {"SHA256SUMS"} or not (
        "emulator.tar.gz" in seen and any(n.startswith("unicorn-") for n in seen)
    ):
        raise ValueError("Sidecar 源码清单不完整")


def check_sidecar(directory, pin, triple):
    manifests = list(directory.rglob("sidecar.json"))
    if len(manifests) != 1:
        raise ValueError("需要唯一的 Sidecar 清单")
    bundle = manifests[0].parent
    meta = json.loads(manifests[0].read_bytes())
    if (meta["git_sha"], meta["version"], meta["target_triple"]) != (pin["commit"], pin["version"], triple):
        raise ValueError("Sidecar 版本、提交或平台与锁文件不符")
    for name in ("LICENSE", "LICENSES/Python.txt", "LICENSES/unicorn/COPYING",
                 "SOURCE.md", "THIRD-PARTY-NOTICES.md"):
        path = bundle / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Sidecar 缺少 {name}，请使用包含源码说明及许可声明的发行版")
    # 兼容历史版本（包内自带 SOURCES/）与新版精简包（由 GitHub Release 同页提供 Source code 与 Unicorn 源码包）。
    sources_dir = bundle / "SOURCES"
    if sources_dir.exists():
        sums = sources_dir / "SHA256SUMS"
        if not sums.is_file() or not sums.stat().st_size:
            raise ValueError("Sidecar 缺少 SOURCES/SHA256SUMS，请使用包含源码及许可声明的发行版")
        check_sources(sources_dir)
    else:
        source_md = (bundle / "SOURCE.md").read_text(encoding="utf-8")
        if pin["commit"] not in source_md or "unicorn" not in source_md.lower():
            raise ValueError("Sidecar SOURCE.md 缺少对应提交或 Unicorn 源码说明")
    return bundle


def notice(lines, dest, path, name, version, expression, author, url):
    """保留组件随附的许可正文和 NOTICE，相同文本按内容去重。"""
    label = f"{name} {version}"
    files = []
    for file in sorted(path.iterdir()):
        if (file.is_file() and not file.is_symlink()
                and re.fullmatch(r"((un)?licen[cs]e|copying|notice|copyright)([._-].*)?", file.name, re.I)):
            data = file.read_bytes()
            if not data.strip():
                continue
            filename = hashlib.sha256(data).hexdigest() + ".txt"
            (dest / filename).write_bytes(data)
            files.append(f"[{file.name}](LICENSES/dependencies/{filename})")
    if not expression:
        raise ValueError(f"缺少许可声明 {label}")
    if not files:
        extra = SUPPLEMENTS.get(name)
        spdx = {"Inflector": "BSD-2-Clause", "alloc-stdlib": "BSD-3-Clause"}.get(extra, extra)
        if not extra or spdx not in expression.split(" OR "):
            raise ValueError(f"请补充上游许可正文 {label} ({expression})")
        files.append(f"[{spdx}](LICENSES/{extra}.txt)")
    lines.append(f"- [{label}]({url}) · {expression} · {author or '见上游'} · {' '.join(files)}")


def node_notices(app, lines, dest):
    pnpm = shutil.which("pnpm")
    subprocess.run([pnpm, "license:node"], cwd=app, check=True)
    report = json.loads(subprocess.check_output([pnpm, "licenses", "list", "--prod", "--json"], cwd=app))
    lines += ["", "## Node 生产依赖", ""]
    for expression, packages in sorted(report.items()):
        for item in packages:
            versions = set()
            for location in item["paths"]:
                path = Path(location).resolve()
                if not path.is_relative_to(app / "node_modules"):
                    raise ValueError(f"依赖目录不在工作区内 {item['name']}")
                info = json.loads((path / "package.json").read_bytes())
                name, version = info["name"], info["version"]
                if name != item["name"] or version not in item["versions"]:
                    raise ValueError(f"Node 依赖元数据不匹配 {name}")
                if version in versions:
                    continue
                versions.add(version)
                notice(lines, dest, path, name, version, expression, item.get("author"),
                       f"https://www.npmjs.com/package/{name}/v/{version}")
            if versions != set(item["versions"]):
                raise ValueError(f"缺少 Node 依赖版本 {item['name']}")


def cargo_notices(app, lines, dest, triple):
    metadata = json.loads(subprocess.check_output([
        "cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", triple,
        "--features", "custom-protocol",
    ], cwd=app))
    lock = tomllib.loads((app / "Cargo.lock").read_text(encoding="utf-8"))
    hashes = {(x["name"], x["version"], x["source"]): x["checksum"]
              for x in lock["package"] if "checksum" in x}
    lines += ["", "## Cargo 依赖（含构建及测试依赖）", ""]
    for item in metadata["packages"]:
        path = Path(item["manifest_path"]).parent
        if item["source"] is None:
            if not path.is_relative_to(app):
                raise ValueError("存在未归档的工作区外路径依赖")
            continue
        name, version = item["name"], item["version"]
        # Cargo 注册表的 src 与 cache 目录使用同一注册表标识。
        crate = path.parents[2] / "cache" / path.parent.name / f"{name}-{version}.crate"
        verify_checksum(crate, hashes[name, version, item["source"]])
        # 从已校验版本的公共依赖中复用完整的标准许可文本。
        if name == "cssparser":
            shutil.copyfile(path / "LICENSE", dest.parent / "MPL-2.0.txt")
        if name == "tauri":
            shutil.copyfile(path / "LICENSE-APACHE-2.0", dest.parent / "Apache-2.0.txt")
        notice(lines, dest, path, name, version, item["license"] or item["license_file"],
               ", ".join(item["authors"]), f"https://crates.io/crates/{name}/{version}")


def render_source_md(workspace, lock, sidecar_rel):
    desktop_commit = lock["desktop"]["commit"]
    emu = lock["emulator"]
    bld = lock["blender"]
    product = lock.get("product", "dev")
    return (
        "# 对应源码与可复现构建 / Corresponding Source\n\n"
        f"本发行版（`{product}`）由以下锁定提交与上游发行制品构建，完整清单见随包附带的 `vendor/release.lock.json`。\n\n"
        "| 组件 / Component | 仓库与提交 / Repository & Commit | 版本 / Release |\n"
        "| --- | --- | --- |\n"
        f"| Workspace | [rainafter-labs/bbk-cappuccino](https://github.com/rainafter-labs/bbk-cappuccino/tree/{workspace}) (`{workspace[:7]}`) | `{product}` |\n"
        f"| Desktop | [rainafter-labs/bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop/tree/{desktop_commit}) (`{desktop_commit[:7]}`) | commit `{desktop_commit[:7]}` |\n"
        f"| Emulator | [{emu['repo']}](https://github.com/{emu['repo']}/tree/{emu['commit']}) (`{emu['commit'][:7]}`) | [{emu['git_tag']}](https://github.com/{emu['repo']}/releases/tag/{emu['git_tag']}) |\n"
        f"| Blender | [{bld['repo']}](https://github.com/{bld['repo']}/tree/{bld['commit']}) (`{bld['commit'][:7]}`) | [{bld['git_tag']}](https://github.com/{bld['repo']}/releases/tag/{bld['git_tag']}) |\n\n"
        "按工作区 `.github/workflows/release.yml` 与 `docs/releases.md` 的步骤检出上述提交并放置 `vendor/release.lock.json` 即可完整复现构建。\n"
        "Rust 与 Node 依赖分别由 `desktop/Cargo.lock` 与 `desktop/pnpm-lock.yaml` 锁定。\n\n"
        f"[模拟器源码和构建方法]({sidecar_rel}/SOURCE.md) · [第三方声明](THIRD-PARTY-NOTICES.md)\n"
    )


def prepare_distribution(root, dest, lock, triple, sidecar):
    app = root / "desktop"
    licenses = dest / "LICENSES" / "dependencies"
    licenses.mkdir(parents=True)
    for name in ("MIT", "Inflector", "alloc-stdlib"):
        shutil.copyfile(root / "tools/notices" / f"{name}.txt", licenses.parent / f"{name}.txt")
    sidecar_rel = sidecar.relative_to(dest).as_posix()
    lines = ["# 第三方许可与来源", "", "本清单包括构建依赖。每个组件保留上游许可。",
             f"- [模拟器及原生库]({sidecar_rel}/THIRD-PARTY-NOTICES.md)",
             "- [机模、字体及商标](Blender-ATTRIBUTION.md)（对 GLB 进行了网格优化及压缩）",
             "- [Liquid Glass](LICENSES/liquid-glass.txt)（MIT）"]
    shutil.copyfile(app / "packages/ui/src/components/liquid-glass/LICENSE", dest / "LICENSES/liquid-glass.txt")
    node_notices(app, lines, licenses)
    workspace = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if workspace != lock.get("workspace", workspace):
        raise ValueError("工作区提交与发布清单不符")
    for component, commit in (
        ("workspace", workspace),
        ("desktop", lock["desktop"]["commit"]),
        ("emulator", lock["emulator"]["commit"]),
        ("blender", lock["blender"]["commit"]),
    ):
        if not re.fullmatch("[0-9a-f]{40}", commit):
            raise ValueError(f"非法提交 {component}")
    cargo_notices(app, lines, licenses, triple)
    for name in set(SUPPLEMENTS.values()):
        if not (licenses.parent / f"{name}.txt").read_bytes().strip():
            raise ValueError(f"补充许可为空 {name}")
    (dest / "THIRD-PARTY-NOTICES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (dest / "SOURCE.md").write_text(render_source_md(workspace, lock, sidecar_rel), encoding="utf-8")

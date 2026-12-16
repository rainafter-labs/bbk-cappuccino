# 构建与发行

## 两条验证路径

- `Source Integration` 工作流在主分支推送、PR、手动触发及每周定时任务中运行。它从三个组件仓库克隆源码，导出 Blender 模型，执行协议、前端和 Rust 测试。
- `Product Build and Release` 工作流在每天 UTC 04:17 或收到 `upstream-release` 通知后生成候选构建。手动运行可以指定不带 v 的模拟器和模型版本。只有向主仓库推送产品版本标签才进入发布阶段。

即时通知可选。在模拟器与 Blender 的 Actions secrets 中配置 `BBK_DISPATCH_TOKEN`，仅授权目标产品仓库发送 repository dispatch 所需的权限。未配置时依靠定时检查。工作流使用公开资源读取组件。

## 选择和冻结版本

1. 推送 `v*` 产品标签后，`resolve` 阶段先运行 `python3 tools/release_notes.py check-changelog <tag>`，校验[更新日志](CHANGELOG.md)与[英文更新日志](CHANGELOG.en.md)均已包含该版本的非空章节；缺失、重复或内容为空时会立即中止构建。随后在 Desktop 选定提交上读取兼容范围，按语义版本从高到低筛选稳定发行版。跳过草稿、预发布、平台不全、缺少摘要或契约不兼容的版本。网络错误和摘要不匹配会中止构建。
2. 解析器固定上游提交、平台摘要、协议金标清单摘要和 Web ZIP 摘要。主仓库追加产品标签和工作区提交。各平台消费同一份 `release.lock.json`。
3. 产品标签构建先把锁定清单内嵌在 Release 草稿正文标记中（不向公开 Assets 挂载额外元数据文件）。重试时自动提取并校验该清单。前端构建与契约测试在 `frontend` 任务运行一次后复用至五个平台，各平台重新校验下载内容、版本、目标平台及真实 Sidecar 握手（`macos-x64` 在 `macos-26` 上交叉编译并通过 Rosetta 2 运行握手测试）。失败时保留草稿。
4. 五个平台全部通过后，`publish` 按产品标签逐一核对 7 个安装包的文件名与 SHA-256。Linux x64、ARM64 各发布普通版和完整版，macOS 发布两个架构的 DMG，Windows 发布 x64 ZIP。`tools/release_notes.py` 从 [CHANGELOG.md](CHANGELOG.md) 与 [CHANGELOG.en.md](CHANGELOG.en.md) 提取对应版本章节并拼接组件版本表、跨仓库对比链接、SHA-256 校验和与 `release.lock.json` 后正式发布。GitHub Release 标题统一固定为与产品标签一致的版本号（`vX.Y.Z`，由工作流 `freeze` 与 `publish` 阶段通过 `--title "$GITHUB_REF_NAME"` 自动写入，与 `emulator` / `blender` 上游发行页保持一致）。macOS `.dmg` 内置标准 `BBK Cappuccino.app`（ad-hoc 签名）与 `/Applications` 快捷方式；Linux 使用单文件 AppImage。Windows 为便携目录，需要完整解压并保留 `vendor/` 与许可材料。

发布新版本前，请在 [CHANGELOG.md](CHANGELOG.md) 与 [CHANGELOG.en.md](CHANGELOG.en.md) 中维护对应的 `## [vX.Y.Z] - YYYY-MM-DD` 章节（日常改动可先写入 `## [未发布]` / `## [Unreleased]`）。更新日志面向最终用户，需用通俗语言写清具体变化、适用平台或场景以及带来的直接效果，避免堆砌内部工程术语或空泛描述。本地可先运行 `python3 tools/release_notes.py check-changelog vX.Y.Z` 确认双语章节格式无误后再打标签。

## 本地复现

### Linux AppImage

Linux 发行构建使用与目标同架构的 Ubuntu 24.04 环境。安装下列依赖后执行通用构建步骤。打包脚本将 linuxdeploy、appimagetool 和 Type 2 运行时保存到 `.build/appimage-tools/`，首次下载和缓存复用都会核对 SHA-256。工具使用解包模式，构建机无需挂载 FUSE。

```sh
sudo apt-get install -y libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev zstd \
  desktop-file-utils libglib2.0-bin gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-pulseaudio
```

两版的 `usr/bin/` 均保留运行配置、`vendor/` 和许可材料。图形驱动由宿主提供。CI 解包后核对图标、桌面条目、上游资源和锁文件，分别启动包内 Sidecar 完成协议握手。

- **普通版**（`linux-<架构>.AppImage`）使用系统提供的 WebKitGTK 4.1、GTK 3 和 GStreamer。启动时检查动态链接库，缺失时提示安装命令。音频插件需要单独确认。
- **完整版**（`linux-<架构>-full.AppImage`）内置 WebKitGTK 及其辅助进程、GTK 和 GStreamer 音频插件。

两个版本共享设置和桌面入口，入口指向最近一次启动的文件。

| 发行版 | 普通版运行依赖 |
| --- | --- |
| Ubuntu 24.04 / Debian（提供 WebKitGTK 4.1 的版本） | `sudo apt install libwebkit2gtk-4.1-0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good` |
| Arch Linux | `sudo pacman -S --needed webkit2gtk-4.1 gst-plugins-base gst-plugins-good` |
| Fedora | `sudo dnf install webkit2gtk4.1 gstreamer1-plugins-base gstreamer1-plugins-good` |

普通版使用 Ubuntu 24.04 构建的程序。若系统库版本过旧，请使用兼容的发行版环境。

发行版采用 `io.github.rainafterlabs.bbk-cappuccino` 作为桌面标识，开发窗口追加 `.dev`。首次启动 AppImage 时，程序会在 `$XDG_DATA_HOME`（默认 `~/.local/share`）下写入 `applications/io.github.rainafterlabs.bbk-cappuccino.desktop` 和 `io.github.rainafterlabs.bbk-cappuccino/appimage.png`。后续只更新带 `X-BBK-AppImage=true` 标记的条目。移除镜像时可一并删除这两个文件，保留同目录下的个人数据。

### 通用构建步骤

```sh
just resolve
just sync-release
just test-contracts
just test-integration
(cd desktop && cargo build --locked --release -p bbk-cappuccino-desktop --features custom-protocol)
python3 tools/package.py
```

在全新工作区中仅验证发行制品时，先运行 `cd desktop && pnpm install --frozen-lockfile`，随后返回工作区根目录。历史版本先检出清单中的 workspace 和 desktop.commit，复制发行清单到 .build/release.lock.json，直接从 `just sync-release` 开始。打包工具要求干净的桌面仓库，只复制可执行程序、已验证的目标平台 Sidecar、运行配置和许可材料。

本地使用 `BBK_EMULATOR_VERSION=0.2.1 BBK_BLENDER_VERSION=1.0.1 just resolve` 可以复测指定组合。若需恢复最新兼容版，清除覆盖变量并再次执行 `just resolve`。运行 `just sync` 恢复本地联调。

SHA256 用于校验制品一致性，首次选择信任 GitHub Release 元数据。历史重建依赖原始上游制品仍可下载。

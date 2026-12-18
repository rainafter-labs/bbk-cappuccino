# BBK Cappuccino

[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-14795e)](#发行制品与复现)
[![Stack](https://img.shields.io/badge/Stack-MT6235B%20%2B%20Blender%20%2B%20Tauri%20v2-2f6f9f)](#四仓库体系与相互配合)
[![Protocol](https://img.shields.io/badge/Protocol-stdio%20v1-6b7280)](#运行时与资产契约)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](#开源许可证)
[![English README](https://img.shields.io/badge/README-English-blue)](README_en.md)

简体中文 | [English](README_en.md) · [更新日志](docs/CHANGELOG.md) · [开发指南](CONTRIBUTING.md) · [架构与契约](docs/architecture.md) · [构建与发行](docs/releases.md)

**BBK Cappuccino** 是**步步高（BBK）i518 / i518B 音乐手机**的跨平台 3D 桌面模拟器项目，原生支持 **Linux（x64 / ARM64）**、**macOS（Apple Silicon / Intel）** 与 **Windows（x64）**。

本仓库（`bbk-cappuccino`）自身**不包含**模拟器引擎、3D 模型源文件或桌面应用代码，仅维护多仓库清单（[`.meta.yaml`](.meta.yaml)）、联合任务脚本（[`justfile`](justfile)、[`tools/workspace.py`](tools/workspace.py)）、自动化验证工作流（[`.github/workflows/integration.yml`](.github/workflows/integration.yml)）与发行打包工具（[`.github/workflows/release.yml`](.github/workflows/release.yml)、[`tools/package.py`](tools/package.py)、[`tools/distribution.py`](tools/distribution.py)）。它通过这些可复现的脚本与清单，将三个独立演进、独立许可的组件仓库整合为统一产品：由 **Unicorn（ARM926EJ-S / MT6235B）** 模拟器运行未修改原厂固件，由 **1:1 实测 Blender 资产管线** 提供黑白双配色非全贴合 3D 机身，再经 **Tauri v2 + React Three Fiber + Three.js** 桌面壳呈现可交互棚拍体验与音频/外设控制。

> **定位与合规边界**：本项目定位于**计算机底层系统学习实验平台**与**停产功能机数字保存**。四个仓库均**不包含、不提供、也不分发任何原厂固件二进制（`ROM`、`SECONDARY_ROM`、`DEMAND_PAGING_ROM0`）、`.sym` 符号表或受版权保护的商业资源**。运行真实系统需由用户自行提供从合法持有的实体设备提取的固件；无固件时可在桌面端切换至 `Mock` 传输模式预览 3D 机身、按键联动与本地音频。

## 效果展示

以下截图分别引用自三个上游组件仓库，展示桌面端成品交互、模拟器原生 `240×320` 固件画面与 Blender 1:1 实测机模细节：

### 桌面应用实机效果（[bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop)）

| 主界面 | 白色机身反光 | 非全贴合屏幕特写 |
| :---: | :---: | :---: |
| ![主界面](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-main-use.png) | ![白色机身反光](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-white-reflection.png) | ![非全贴合屏幕特写](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-white-screen-bezel.png) |
| **键盘背光特写** | **背面镜头特写** | **设置界面** |
| ![键盘背光特写](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-black-keypad-backlight.png) | ![背面镜头特写](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-back-camera.png) | ![设置界面](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-settings-battery.png) |

### 模拟器原生固件画面（[bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator)）

| 待机主界面 | 十二宫格主菜单 | 音乐播放器（陈致逸 - 山雀儿） | UC 浏览器（手机搜狐网） |
| :---: | :---: | :---: | :---: |
| <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-idle.png" width="180" alt="待机主界面" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-main-menu.png" width="180" alt="十二宫格主菜单" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-music-player.png" width="180" alt="音乐播放器（陈致逸 - 山雀儿）" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-uc-sohu.png" width="180" alt="UC 浏览器（手机搜狐网）" /> |
| **游戏：幽浮入侵** | **游戏：魔法对对碰** | **英语学堂主菜单** | **新英汉词典查词（apple）** |
| <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-game-ufo.png" width="180" alt="游戏：幽浮入侵" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-game-match3.png" width="180" alt="游戏：魔法对对碰" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-english-hall.png" width="180" alt="英语学堂主菜单" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-english-dict.png" width="180" alt="新英汉词典查词（apple）" /> |

> 更多原生 LCD 截图（系统设置、合成相机预览、语音背单词、英语考试等）与架构图见 [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator#运行效果展示)。

### 1:1 3D 机身模型与细节（[bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender)）

| 白色与黑色机型（正面） | 白色与黑色机型（背面） | 黑色键盘特写 | 白色底部接口 |
| :---: | :---: | :---: | :---: |
| ![白色与黑色机型正面](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/hero_dual_front.png) | ![白色与黑色机型背面](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/hero_dual_back.png) | ![黑色键盘特写](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/black_keypad_macro.png) | ![白色底部接口](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/white_bottom.png) |

> 更多单色视图与微距渲染见 [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender#效果预览)。

## 整体能力概览

| 维度 | 核心能力 | 负责组件 |
| --- | --- | --- |
| **硬件、固件与系统模拟** | `MT6235B`（`ARM926EJ-S` / `Nucleus RTOS` / `MAUI`）指令执行、MMIO 与 50 路中断、双盘 FAT16（`C:\` / `D:\`）与虚拟 SD 卡（`E:\`）、`240×320` 6 图层彩屏、Java/内置游戏、音乐播放器、英语学堂/词典、摄像头与 HTTPS→XHTML-MP 联网转码 | [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) |
| **1:1 3D 外观资产** | `47 × 113 × 13.6 mm` 实机比例、黑白双配色、非全贴合屏幕（`0.76 mm` 空气层）、双层透明水晶键帽、Cairo 13 张程序化纹理与 5 组外设法线锚点 | [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) |
| **3D 桌面壳与交互** | Tauri v2（`wry` / `cef` 双运行时泛型）、增量 LCD 快速路径与 AgX 后处理、8 通道 WebAudio 混音（预留 HRTF 空间化节点边界）、多 GPU 切换、固件保险库、键盘与手柄映射 | [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) |
| **多仓库串联、联合验证与打包发行** | `.meta.yaml` 跨仓库克隆与本地源码联调切换、TS/Rust/Python 契约与 Sidecar 握手验证、跨仓库发版调度及基于 `release.lock.json` 的五平台便携包与源码归档打包 | **bbk-cappuccino**（本仓库） |

## 四仓库体系与相互配合

四个仓库**不使用 Git submodule，也不合并为单一 monorepo**，各自独立维护 Git 历史、版本号与开源许可证，通过**显式协议契约 + 版本化制品 + 工作流调度**协同工作：

```mermaid
flowchart LR
    subgraph Upstream["上游生产仓库（独立提交 · 独立发布）"]
        EMU["bbk-cappuccino-emulator<br/>GPL-2.0-only · Python + Unicorn"]
        BLD["bbk-cappuccino-blender<br/>GPL-2.0-or-later / CC-BY-SA-4.0 / OFL-1.1"]
    end

    subgraph Consumer["桌面消费端（可独立克隆开发）"]
        DSK["bbk-cappuccino-desktop<br/>GPL-3.0-or-later · Tauri v2 + R3F + Rust"]
    end

    subgraph Integration["本仓库（.meta.yaml · justfile · tools/ · .github/workflows/）"]
        ROOT["bbk-cappuccino<br/>meta + just + CI + release.lock.json"]
    end

    EMU -->|"mtk6235-sidecar 子进程 + stdio v1<br/>20 组金标样本"| DSK
    BLD -->|"bbk-i518-web-ver.zip<br/>i518.glb + manifestVersion: 1"| DSK
    EMU -.->|"upstream-release dispatch"| ROOT
    BLD -.->|"upstream-release dispatch"| ROOT
    ROOT -->|"just sync / assets / check<br/>生成 upstreams.local.toml"| DSK
    ROOT -->|"锁定桌面提交与上游 SHA256<br/>为五个平台构建七个安装包"| DSK
```

### 各仓库职责与配合入口

| 目录 / 仓库 | 角色 | 核心交付物与配合方式 | 许可证 |
| --- | --- | --- | --- |
| 根目录 · [bbk-cappuccino](https://github.com/rainafter-labs/bbk-cappuccino) | 集成验证与打包分发 | 维护 [`.meta.yaml`](.meta.yaml)、[`justfile`](justfile)、[tools/workspace.py](tools/workspace.py)、[tools/package.py](tools/package.py) 与 [tools/distribution.py](tools/distribution.py)；运行最新源码联合验证，并按 [Desktop `upstreams.toml`](https://github.com/rainafter-labs/bbk-cappuccino-desktop/blob/main/upstreams.toml) 解析生成唯一 `release.lock.json`，打包五平台便携发行版与对应源码归档 | `GPL-3.0-or-later` |
| `emulator/` · [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | 硬件与固件模拟引擎 | 提供 `mtk6235` CLI/GUI 与 `mtk6235-sidecar` 无头子进程；维护大端 stdio 二进制协议 `v1` 规范与 20 组金标样本；发布 5 平台 `mtk6235-sidecar-*.tar.zst` 后可通知本仓库触发产品集成 | `GPL-2.0-only` |
| `blender/` · [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) | 3D 机身资产与导出管线 | 从 `i518.blend` 通过 `export_web.py` / `verify_web_export.py` 输出未压缩 `bbk-i518-web-<ver>.zip`（含 `i518.glb`、`manifest.json`、16 组按键 `node`/`baseNode`、屏幕占位与 5 个锚点）；发版后可通知本仓库验证并锁定 | 脚本 `GPL-2.0-or-later`；模型纹理 `CC-BY-SA-4.0 OR GPL-2.0-or-later`；字体 `OFL-1.1` |
| `desktop/` · [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | 3D 桌面应用与契约消费端 | 通过 `upstreams.toml` 声明兼容范围，并支持 `upstreams.local.toml` 链接同级源码联调；消费端执行 `gltf-transform`（meshopt）优化、TS/Rust 双端 `bbk-protocol` 校验、Tauri 中枢与 3D/音频渲染 | `GPL-3.0-or-later` |

### 运行时与资产契约

1. **进程与协议隔离**：Desktop 不直接链接模拟器 Python/C 代码，而是以独立子进程拉起 `mtk6235-sidecar`，通过大端线帧 stdio 二进制协议 `v1` 交换 `240×320` 帧缓冲、8 通道音频指令、背光/振动状态与按键/外设事件（详见证件见 [架构与契约](docs/architecture.md)）。
2. **只读模型契约**：Blender 负责几何、烘焙贴图、双配色根节点与按键/锚点命名（`manifestVersion: 1`），Desktop 优化时校验并保留全部关键节点，不回写上游 `.blend`。
3. **跨仓库变更顺序**：改动协议或硬件行为时，先在 `emulator/` 补规范、实现与金标样本，再同步 `desktop/` 的 Rust/TS 解码与消费；改动外观资产时，在 `blender/` 脚本修改后运行 `just assets` 导出校验并驱动桌面端重构建。

## 选择使用与开发方式

### 方式 A：直接使用桌面产品（无需配置开发环境）

前往本仓库的 [GitHub Releases](https://github.com/rainafter-labs/bbk-cappuccino/releases) 下载对应平台的发行包，并核对资产列表或发行说明中的 SHA-256。启动后可在设置页导入自备合法固件，或先以 `Mock` 模式体验。

- **Linux x64 / ARM64**：普通版（`linux-<架构>.AppImage`）使用系统的 [WebKitGTK 4.1、GTK 3 和 GStreamer](docs/releases.md#linux-appimage)。需要内置依赖时，下载完整版（`linux-<架构>-full.AppImage`）。两版均含模拟器和 3D 模型。将 `.AppImage` 放到长期存放的位置，执行 `chmod +x 文件名.AppImage` 后双击运行。首次启动会在当前用户的应用菜单登记程序和图标。移动文件后再运行一次即可更新路径。缺少 FUSE 时可运行 `./文件名.AppImage --appimage-extract-and-run`。
- **macOS Apple Silicon / Intel**：打开 `.dmg`，将 `BBK Cappuccino.app` 拖入 `Applications`。
- **Windows x64**：完整解压 `.zip`，保留同级 `vendor/` 和 `LICENSES/` 目录。

### 方式 B：仅修改桌面界面、材质或音频

无需克隆全部四个仓库，直接单独克隆 [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop)，运行 `pnpm upstreams:fetch && pnpm upstreams:verify` 即可自动从上游 GitHub Releases 拉取并校验已发布的 Sidecar 与 Blender Web 资产包。

### 方式 C：完整四仓库联合开发（协议 / 硬件 / 模型 / 集成）

安装 [meta 0.4.1](https://github.com/gitkb/meta/releases/tag/v0.4.1)（含 `meta-git`）和 [just](https://github.com/casey/just) 后执行以下命令（完整依赖如 Python 3.14、uv、Node.js 24、pnpm 11.7.0、Rust stable、Blender 5.3.1、tar、zstd 与 Linux WebKitGTK 库见[开发指南](CONTRIBUTING.md)）：

```sh
meta git clone https://github.com/rainafter-labs/bbk-cappuccino.git
cd bbk-cappuccino
just doctor
just bootstrap
just dev
```

首次 `just bootstrap` 会冻结同步模拟器 Python 环境与桌面端依赖，若缺少本地模型导出物则自动启动 Blender 在后台生成 Web 资产包（耗时取决于硬件，后续复用已有导出物）。修改模型、纹理或导出脚本后运行 `just assets` 重新导出校验并构建桌面端。

### `justfile` 常用联合命令

| 命令 | 说明 |
| --- | --- |
| `just sync` / `just dev` | 生成或沿用 `desktop/upstreams.local.toml` 链接本地 `../emulator` 与 `../blender` 并构建；`dev` 额外启动桌面应用 |
| `just assets` | 触发 `blender/` 导出 Web ZIP、校验哈希与节点后同步到桌面端并构建 |
| `just versions` | 查看 `upstreams.toml` 兼容范围、本地覆盖与当前解析的提交/版本 |
| `just resolve` | 从上游 GitHub Releases 解析兼容稳定版并写入 `.build/release.lock.json` |
| `just sync-release` / `just dev-release` | 按 `release.lock.json` 拉取远端发行制品并切换到发布态校验；`dev-release` 额外启动应用 |
| `just test-contracts` | 校验上游契约、TS/Rust 双端 `bbk-protocol` 金标样本、设备描述与 meshopt 优化后 GLB 节点 |
| `just test-integration` | 运行真实 Sidecar 握手与异常退出集成测试 |
| `just test` / `just check` | 执行 Python/TS/Rust 测试，或切回本地源码执行 lint、格式、构建、契约、单测与 `pnpm license:check` 许可证检查 |

> **协作提醒**：四个仓库各自拥有独立 `.git` 目录与提交规范（根仓库提供 `.agents/skills/commit-message` 与 `.agents/skills/commit-message-groups` 技能）。提交前使用 `meta git status` 检查各仓库状态，分别提交改动；不要执行带清理选项的 `meta git update`，也不要将 `emulator.toml`、固件、数据盘或 `desktop/upstreams.local.toml` 提交到 Git。

## 发行制品与复现

本仓库的自动化工作流包含两条路径（详见证件见[构建与发行](docs/releases.md)）：

- **Source Integration**（[.github/workflows/integration.yml](.github/workflows/integration.yml)）：在 `main` 推送、PR、手动触发与每周定时运行，拉取三子仓库最新代码执行 Blender 导出、协议、前端与 Rust 联合测试。
- **Product Build and Release**（[.github/workflows/release.yml](.github/workflows/release.yml)）：在每日 UTC 04:17、收到上游 `upstream-release` dispatch 通知或推送产品 `v*` 标签时运行；先在 `frontend` 任务统一完成前端构建、类型检查、契约测试与许可证门禁，随后五个平台（`linux-x64`、`linux-arm64`、`macos-arm64`、`macos-x64`、`windows-x64`，其中 `macos-x64` 在 Apple Silicon runner 交叉编译并通过 Rosetta 2 验证握手）消费同一份 `release.lock.json`，复验下载摘要与真实 Sidecar 握手后由 [tools/package.py](tools/package.py) 打包，最终校验 SHA-256 并生成中英双语发行说明（五个目标平台共发布 7 个安装包）。

本地复现指定发行组合或最新锁定版：

```sh
just resolve
just sync-release
just test-contracts
just test-integration
(cd desktop && cargo build --locked --release -p bbk-cappuccino-desktop --features custom-protocol)
python3 tools/package.py
```

打包产物输出至 `.build/release-stage/release-packages/`（附带内部校验文件于 `release-checksums/`）。包内自带 `SOURCE.md`（指向四个仓库的精确锁定提交与上游发行页）、`THIRD-PARTY-NOTICES.md` 与 `vendor/release.lock.json`。缺少源码或许可文件的旧版 Sidecar 会被拒绝。

如需切回本地源码联调，执行 `just sync`。

## 合规与版权声明

1. **不含原厂固件与商业资源**：本仓库及各组件仓库均不提供或分发原厂固件、`.sym` 符号表、出厂内置资料或第三方版权图片/词典数据。真实系统运行所需的固件须由用户从合法持有的设备自行提取，且仅限个人学习、教学研究与数字保存用途。
2. **商标声明**：文档、模型与界面中涉及的“步步高（BBK）”“vivo”“SRS”“WOW HD”及第三方预装软件名称归各自原权利人所有。本项目为独立非商业技术复原，与原厂商无隶属、授权或合作关系。

## 开源许可证

本仓库的工具脚本、配置文件与工作流定义采用 **[GNU General Public License v3.0 or later（GPL-3.0-or-later）](LICENSE)** 分发。各组件源码、模型、纹理与字体继续遵循各自仓库及随附许可文件：

| 范围 | 许可证（SPDX） | 边界说明 |
| --- | --- | --- |
| **bbk-cappuccino**（本仓库） | `GPL-3.0-or-later` | 维护多仓库清单、联合验证脚本与打包发行工具（见 [LICENSE](LICENSE)） |
| [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | `GPL-3.0-or-later` | `pnpm license:check` 分别检查 Cargo 依赖与 Node 生产依赖 |
| [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | `GPL-2.0-only` | 独立进程通过 stdio 通信。协议规范和合成样本按其随附的 MIT 许可复用 |
| [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) | `GPL-2.0-or-later`（脚本）<br/>`CC-BY-SA-4.0 OR GPL-2.0-or-later`（模型纹理）<br/>`OFL-1.1`（内嵌字体） | 随包分发 `LICENSE`、`LICENSES/*.txt` 与 `ATTRIBUTION.md` |

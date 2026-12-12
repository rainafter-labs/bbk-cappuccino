# BBK Cappuccino

[English](README_en.md) · [开发指南](CONTRIBUTING.md) · [架构与契约](docs/architecture.md) · [构建与发行](docs/releases.md)

BBK Cappuccino 在桌面上模拟步步高 i518B 音乐手机。模拟器执行手机固件，桌面应用把屏幕画面、声音和按键事件接入可交互的三维机身。运行手机系统需要自行提供合法取得的固件。

## 选择开发方式

只修改桌面界面、材质或音频时，可以单独克隆 [Desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop)，直接使用已发布的模拟器和模型。修改协议、硬件行为或模型时，建议使用完整工作区。

安装 [meta](https://github.com/gitkb/meta/releases/tag/v0.4.1) 和 [just](https://github.com/casey/just) 后执行以下命令。完整依赖见[开发指南](CONTRIBUTING.md)。

```sh
meta git clone https://github.com/rainafter-labs/bbk-cappuccino.git
cd bbk-cappuccino
just doctor
just bootstrap
just dev
```

首次初始化会启动 Blender 在后台烘焙贴图并导出模型，耗时取决于硬件。已有导出物时直接复用。修改模型、纹理或导出脚本后运行 `just assets`。

## 工作区

| 目录 | 仓库 | 维护内容 |
| --- | --- | --- |
| 根目录 | [bbk-cappuccino](https://github.com/rainafter-labs/bbk-cappuccino) | 多仓库配置、联合验证、产品构建 |
| `emulator/` | [模拟器](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | MT6235B、固件执行、stdio 协议、Sidecar 制品 |
| `blender/` | [模型](https://github.com/rainafter-labs/bbk-cappuccino-blender) | i518 机身、纹理、按键与外设锚点、Web 导出 |
| `desktop/` | [桌面应用](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | Tauri、React、Three.js、空间音频与资产优化 |

四个仓库独立提交。使用 `meta git status` 检查各仓库，使用 `just versions` 查看当前构建的上游来源和提交。

## 发行制品

`just resolve` 从 GitHub Releases 选择兼容的稳定版，`just dev-release` 按生成的清单启动。正式构建使用同一份 `release.lock.json`，无需在 Desktop 中提交上游补丁版本或平台摘要。

本仓库采用 [GPL-3.0-or-later](LICENSE)。组件源码、模型、纹理与字体按各自仓库及随附的许可文件分发。仓库不包含手机固件。

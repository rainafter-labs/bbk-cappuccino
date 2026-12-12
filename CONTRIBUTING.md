# 开发指南

## 环境

参考环境使用 meta 0.4.1（需要同时安装 meta-git）、just 1.59、Python 3.14、uv、Node.js 24、pnpm 11.7.0、Rust stable、Blender 5.3.1（内置 Python 需要 Pillow）、tar 和 zstd。Linux 还需要 WebKitGTK 4.1 及 GTK 开发库。运行完整许可检查需要 cargo-deny。Windows 使用支持 sh 的终端，确保 python3 可用。

## 常用任务

| 命令 | 行为 |
| --- | --- |
| `meta project check` | 检查三个子仓库是否存在 |
| `just doctor` | 检查工作区和工具版本 |
| `just bootstrap` | 根据锁文件安装依赖，缺少模型时执行 Blender 导出，随后同步与构建 |
| `just sync` / `just dev` | 首次生成 Desktop 本地覆盖配置，后续沿用已有路径。后者还会启动应用 |
| `just assets` | 重建模型与 ZIP，校验资产后构建桌面端 |
| `just versions` | 查看兼容范围、本地覆盖和实际使用的版本及提交 |
| `just resolve` | 刷新 .build/release.lock.json |
| `just sync-release` / `just dev-release` | 按清单获取制品，缺少清单时解析。后者还会启动应用 |
| `just test-contracts` | 验证协议、设备描述、模型优化及节点 |
| `just test-integration` | 测试 Sidecar 握手、异常退出与可用的本地固件 |
| `just test` / `just check` | 全量测试，或切回源码并执行构建、静态检查、测试和许可证检查 |

完整模拟器测试需要本地固件。公开 CI 使用合成数据。不要将 emulator.toml、固件或数据盘加入 Git。

## 多仓库改动

从 `meta git status` 开始。在各仓库分别提交改动，先发布兼容的生产端，再更新需要新能力的消费者。主仓库只提交产品级改动。不要使用批量清理命令移除旧仓库，忽略文件可能包含用户数据。

将原有工作区迁移到新目录时，保留三个仓库各自的 .git 和个人配置。重新创建路径已变化的 Python 虚拟环境，再运行 `just bootstrap`。若已有 desktop/upstreams.local.toml，检查其中的路径是否为 `../emulator` 与 `../blender`。这些路径以 Desktop 根目录为基准。

# 构建与发行

## 两条验证路径

- `Source Integration` 工作流在主分支推送、PR、手动触发及每周定时任务中运行。它从三个组件仓库克隆源码，导出 Blender 模型，执行协议、前端和 Rust 测试。
- `Product Build and Release` 工作流在每天 UTC 04:17 或收到 `upstream-release` 通知后生成候选构建。手动运行可以指定不带 v 的模拟器和模型版本。只有向主仓库推送产品版本标签才进入发布阶段。

即时通知可选。在模拟器与 Blender 的 Actions secrets 中配置 `BBK_DISPATCH_TOKEN`，仅授权目标产品仓库发送 repository dispatch 所需的权限。未配置时依靠定时检查。工作流使用公开资源读取组件。

## 选择和冻结版本

1. 在 Desktop 选定提交上读取兼容范围，按语义版本从高到低筛选稳定发行版。跳过草稿、预发布、平台不全、缺少摘要或契约不兼容的版本。网络错误和摘要不匹配会中止构建。
2. 解析器固定上游提交、平台摘要、协议金标清单摘要和 Web ZIP 摘要。主仓库追加产品标签和工作区提交。各平台消费同一份 `release.lock.json`。
3. 产品标签构建先把锁定清单内嵌在 Release 草稿正文标记中（不向公开 Assets 挂载额外元数据文件）。重试时自动提取并校验该清单。前端构建与契约测试在 `frontend` 任务运行一次后复用至五个平台，各平台重新校验下载内容、版本、目标平台及真实 Sidecar 握手（`macos-x64` 在 `macos-15` 上交叉编译并通过 Rosetta 2 运行握手测试）。失败时保留草稿。
4. 五个平台全部通过后在 `publish` 阶段校验 SHA-256 摘要，仅将 5 个面向用户的平台安装包上传至 Release（`BBK-Cappuccino-<ver>-macos-arm64.dmg`、`macos-x64.dmg`、`windows-x64.zip`、`linux-x64.tar.gz`、`linux-arm64.tar.gz`），并由 `tools/release_notes.py` 自动生成中英双语跨仓库更新日志后正式发布。macOS `.dmg` 内置标准 `BBK Cappuccino.app`（ad-hoc 签名）与 `/Applications` 快捷方式；Windows 与 Linux 为便携目录，需要完整解压并保留 `vendor/` 与许可材料。

可在 `docs/changelogs/<tag>.md` 编写手工维护的双语发布亮点，发布脚本会自动置顶并拼接跨仓库提交明细。

## 本地复现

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

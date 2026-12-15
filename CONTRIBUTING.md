# 开发指南

## 环境

参考环境使用 meta 0.4.1（需要同时安装 meta-git）、just 1.59、Python 3.14、uv、Node.js 24、pnpm 11.7.0、Rust stable、Blender 5.3.1（内置 Python 需要 Pillow）、tar 和 zstd。Linux 还需要 WebKitGTK 4.1 及 GTK 开发库。运行完整许可检查需要 cargo-deny。Windows 使用支持 sh 的终端，确保 python3 可用。

## 常用任务

| 命令 | 行为 |
| --- | --- |
| `just status` | 并行查看各仓库的分支和本地改动 |
| `just context` | 查看项目标签和依赖关系，跳过 Git 状态查询 |
| `just affected emulator` | 按声明的依赖关系查询下游项目，也可以传入 `blender` 或 `desktop` |
| `just worktrees` | 列出 Meta 工作树集合 |
| `just snapshot` | 输出各仓库当前提交的 JSON 清单，供联合测试记录使用 |
| `just check-diff` | 并行检查各仓库已暂存和未暂存的差异，任一检查失败则退出 |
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

先用 `just context` 和 `just status` 了解仓库关系与本地改动。修改协议前运行 `just affected emulator`，修改模型前运行 `just affected blender`。两者的下游都是 Desktop。查询依据是 [工作区配置](.meta.yaml) 中的 `depends_on`，具体测试范围还需结合改动内容确定。

按业务范围查看差异时，`protocol` 选择 Emulator 和 Desktop，`model` 选择 Blender 和 Desktop。多个标签取并集，加入根仓库用 `--include .`。

```sh
meta --tag protocol git status -sb
meta --tag model --include . git diff --stat HEAD
```

联合验证前可执行 `mkdir -p .build && just snapshot > .build/test-commits.json`。清单记录各仓库的 HEAD，未提交的改动需另行说明。产品发布仍使用 `release.lock.json`。

在各仓库分别提交改动，先发布兼容的生产端，再更新需要新能力的消费者。主仓库只提交产品级改动。

需要写入英文发行说明的改动，可以保留中文提交标题，在提交正文末尾另起一行写 `Release-note-en: Fix the taskbar icon on Linux`。已合入的提交可通过[英文标题表](docs/changelogs/english.json)补译，详见[发行指南](docs/releases.md)。

## 跨仓库工作树

需要保留当前开发现场时，在根目录预览并创建独立的联调目录。选择 `desktop` 会自动包含根仓库及其依赖 `emulator`、`blender`。仅选择 `emulator` 则不会带上依赖它的 Desktop。

```sh
meta --dry-run git worktree create protocol-v2 --repo desktop
meta git worktree create protocol-v2 --repo desktop
cd .worktrees/protocol-v2
just bootstrap
```

默认从各仓库的 `origin/main` 创建分支。若要包含本地已提交的修改，创建时使用 `meta git worktree create protocol-v2 HEAD --repo desktop`。两个示例都使用默认工作树目录，设置了 `META_WORKTREES` 时以预演输出为准。

新工作树单独安装依赖并生成资产，可以复用 uv、pnpm 和 Cargo 的下载缓存。运行 `just check` 前，在新工作树的 `emulator/emulator.toml` 中仅设置 `[firmware]` 下的 `dir`，使用已有固件目录的绝对路径。这样模拟器和 Desktop 的真实固件测试都能找到固件，各工作树也能独立使用自己的可写数据盘。只运行模拟器测试时，也可通过 `MTK6235_FIRMWARE_DIR` 指定目录。

回到原工作区后，用 `just worktrees` 查看列表，用 `meta git worktree status protocol-v2` 和 `meta git worktree diff protocol-v2` 检查各仓库状态与差异。移除前先保存需要保留的忽略文件，它们会随工作树一起删除。

## 补齐或迁移仓库

如果仅克隆了根仓库或缺少子仓库，先运行 `meta --dry-run git update`，再用 `meta git update` 补齐，最后执行 `just doctor`。已存在的仓库保持原分支和提交。不要使用批量清理选项，忽略文件可能包含用户数据。

将原有工作区迁移到新目录时，保留三个仓库各自的 .git 和个人配置。重新创建路径已变化的 Python 虚拟环境，再运行 `just bootstrap`。若已有 desktop/upstreams.local.toml，检查其中的路径是否为 `../emulator` 与 `../blender`。这些路径以 Desktop 根目录为基准。

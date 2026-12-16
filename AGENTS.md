# BBK Cappuccino 协作规范

使用中文回答、注释、编写文档与提交说明。英文 README 与标识符除外。

- 根仓库只维护工作区配置、开发工具、联合验证与产品发布。进入 emulator、blender、desktop 后先读对应 AGENTS.md，分别提交。禁止强制添加子仓库、固件、镜像、个人配置、构建产物或备份。
- 跨仓库改动前用 `just context` 和 `just status` 核对依赖与工作区状态。修改上游时用 `just affected <项目名>` 确认下游验证范围。需要隔离联调时按 [开发指南](CONTRIBUTING.md#跨仓库工作树) 创建工作树，保留原工作区的本地改动。
- 协议和合成样本以模拟器为准，模型与 Manifest 以 Blender 导出为准，Desktop 维护兼容范围和消费逻辑。禁止直接链接模拟器源码或引入 Git 子模块。
- 变更协议时同时验证 Python、Rust、TypeScript 的最大边界和畸形输入。变更模型时运行 just assets 和 just test-contracts。发布工具变更要验证干净克隆、清单重放、校验失败路径和实际 Sidecar 握手。
- 产品发版使用同一份 release.lock.json，GitHub Release 标题统一设为版本号标签（`vX.Y.Z`）。除非明确要求，不创建标签、发布版本、批量推送或执行带清理选项的 meta git update。
- 提交前运行相关测试与 git diff --check。每个提交只做一件事，标题采用 type(scope): emoji 中文动词短语。根仓库使用 dev-workflow、docs 或 release 范围。

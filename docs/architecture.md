# 组件边界与兼容性

工作区根目录只跟踪配置、工具、联合验证与产品文档。`.meta.yaml` 声明克隆地址、初始分支和依赖方向。各仓库独立提交、独立发布。Desktop 内部继续使用 pnpm、Turbo 与 Cargo，模拟器使用 uv，模型由 Blender 生成。

## 运行时通信

Desktop 通过标准输入输出启动并管理独立的模拟器进程。Python 端维护[协议规范](https://github.com/rainafter-labs/bbk-cappuccino-emulator/tree/main/docs/protocol)和[合成金标样本](https://github.com/rainafter-labs/bbk-cappuccino-emulator/tree/main/tests/fixtures/protocol/v1)。Rust 校验消息并桥接事件、画面和音频，前端通过传输层消费它们。

修改消息格式时，先在模拟器端补规范、实现与样本，再验证 Rust 和 TypeScript 的解码、编码、协商及边界行为。真实固件只用于开发机上的集成测试。

## 资产交付

Blender 从 i518.blend 生成 Web ZIP、manifest.json、GLB 与许可材料。Desktop 同步时检查版本及来源，构建时执行 meshopt 优化，随后才启动 Vite。优化前后必须保留双变体、16 组按键、屏幕、5 个外设锚点及第二套纹理坐标。

## 兼容性

| 生产端 | 交付内容 | 消费端依据 |
| --- | --- | --- |
| Emulator | 五个平台的 Sidecar 归档 | SemVer 范围、目标三元组、协议版本、摘要 |
| Emulator | 协议样本 | 固定提交、清单摘要、每个样本的长度与摘要 |
| Blender | Web ZIP | SemVer 范围、Manifest 主版本、资产版本、摘要 |
| Desktop | 桌面可执行程序 | 固定提交、通过联合验证的实际组件版本 |

[Desktop 兼容声明](https://github.com/rainafter-labs/bbk-cappuccino-desktop/blob/main/upstreams.toml) 是版本范围的维护入口。确切版本组合随每次产品发行保存。产品工作流与子仓库没有共享 Git 索引，也不要求同步修改版本号。

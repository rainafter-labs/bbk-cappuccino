---
name: cross-platform-verify
description: BBK Cappuccino 跨平台构建、串行 VM（mac26 / win11）无弹窗验证与 CI 跟踪流程。用于跨仓库契约验证、Desktop/Sidecar 实测、3D/UI 视觉自验及 GitHub Actions CI 跟踪。
---

# BBK Cappuccino 跨平台验证与交付流程

## 1. 角色与代理分工

- **主线程负责**：代码与协议根因分析、方案决策、跨仓库改动汇总与最终评审。
- **执行子代理负责**：实际来宾 CUA 交互、跨平台端到端操作验证以及通过 `gh` 跟踪 CI 至完成。

## 2. 串行 VM 与零弹窗硬防呆

操作 `mac26` 或 `win11` 前，**必须依次完成以下前置检查**：
1. 先读取对应全局虚拟机技能（`mac26-vm` / `win11-vm`）；
2. 运行互斥守卫确认另一台虚拟机已完全关机：
   ```bash
   just check-vm mac26   # 或 just check-vm win11
   ```
3. **禁止在用户当前桌面弹出虚拟机窗口或观察器**：
   - SSH / 来宾 CUA 默认无头启动：`reims-local start Mac26 --headless` 或 `virsh --connect qemu:///system start win11`；
   - 必须使用宿主 GUI 时，仅在 `agent-workspace-linux` 隐藏工作区中显式传 `acknowledge_hidden_workspace=true`、`open_viewer=false`，并调用受保护包装入口。

## 3. 本地发 PR 前硬门禁

跨仓库改动前先用 `just context` 与 `just affected <项目>` 确认影响面；提交或发 PR 前统一运行：

```bash
just verify-pr
```

涉及 3D 模型或 Manifest 改动时补跑 `just assets`；涉及发布工具改动时补跑干净克隆、清单重放与真实 Sidecar 握手测试（`just test-integration`）。

## 4. 用户视角关键验证入口（Feature Map）

| 验证域 | 入口与操作路径 | 可观察终态断言 |
| :--- | :--- | :--- |
| 桌面冷启动与 3D 光照 | 启动 Desktop 应用进入默认机模视角 | 机模材质/光照首帧正确无闪烁，无控制台异常 |
| 悬停提示与设置弹窗 | 打开设置弹窗并移动至右上角菜单/快捷键区域 | 弹窗层级正确，不遮挡活动提示且无毛玻璃延迟卡顿 |
| 模拟器按键与 WebView 交互 | 点击物理按键区与屏幕内应用（如音乐/铃声/浏览器） | 背面点击不穿透屏幕，按键响应与音频焦点切换正常 |
| 跨平台 Sidecar 握手 | macOS（Intel sidecar）与 Windows（Tauri 环境）分别启动 | Sidecar 启动、版本握手与退场清理无僵尸进程 |

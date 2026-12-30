default:
    @just --list

# 查看各仓库的分支和本地改动
status:
    @meta --parallel git status -sb

# 查看工作区结构和项目依赖
context:
    @meta context --no-status

# 查询依赖指定项目的下游仓库
affected project:
    @meta project dependents -- {{quote(project)}}

# 列出跨仓库工作树
worktrees:
    @meta git worktree list

# 以 JSON 输出参与联合验证的仓库及其提交
snapshot:
    @meta --strict --parallel --json --fields project,stdout git rev-parse HEAD

doctor:
    meta project check
    python3 tools/workspace.py doctor

bootstrap: doctor
    python3 tools/workspace.py bootstrap

assets:
    python3 tools/workspace.py assets

sync:
    python3 tools/workspace.py sync

dev: sync
    cd desktop && pnpm dev

resolve:
    python3 tools/workspace.py resolve

sync-release:
    python3 tools/workspace.py release

dev-release: sync-release
    cd desktop && pnpm dev

versions:
    python3 tools/workspace.py versions

test-contracts:
    cd desktop && pnpm upstreams:verify
    cd desktop && cargo test --locked -p bbk-protocol
    cd desktop && pnpm --filter @bbk-cappuccino/protocol test
    cd desktop && pnpm --filter @bbk-cappuccino/device-i518 test
    cd desktop && pnpm assets:optimize
    cd desktop && pnpm --filter @bbk-cappuccino/assets-i518 test

test-integration:
    cd desktop && cargo test --locked --test sidecar_handshake

test:
    cd emulator && uv run --frozen pytest -q
    cd desktop && pnpm test
    cd desktop && cargo test --locked --workspace

# 分别检查暂存和未暂存的修改，避免同一行的改动相互抵消。
check-diff:
    meta --strict --parallel exec git diff --cached --check
    meta --strict --parallel exec git diff --check

# 校验虚拟机串行互斥前置条件（target: mac26 | win11）
check-vm target:
    python3 tools/check_vm_exclusive.py {{quote(target)}}

# 发 PR 前本地硬门禁：产物/空白卫生 + 工具单测 + 契约与测试
verify-pr:
    python3 tools/check_pr_hygiene.py
    python3 -m unittest discover -s tools
    just test-contracts
    just test

check: sync
    cd desktop && pnpm lint && pnpm fmt:check
    cd desktop && pnpm build && pnpm typecheck
    just test-contracts
    just test
    cd desktop && pnpm license:check
    python3 -m unittest discover -s tools
    just check-diff

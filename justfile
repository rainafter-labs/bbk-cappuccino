default:
    @just --list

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

check: sync
    cd desktop && pnpm lint && pnpm fmt:check
    cd desktop && pnpm build && pnpm typecheck
    just test-contracts
    just test
    cd desktop && cargo deny check licenses
    just check-diff

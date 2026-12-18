# BBK Cappuccino

[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-14795e)](#releases--reproducibility)
[![Stack](https://img.shields.io/badge/Stack-MT6235B%20%2B%20Blender%20%2B%20Tauri%20v2-2f6f9f)](#four-repo-architecture--collaboration)
[![Protocol](https://img.shields.io/badge/Protocol-stdio%20v1-6b7280)](#runtime--asset-contracts)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](#license)
[![中文 README](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87-blue)](README.md)

[简体中文](README.md) | English · [Changelog](docs/CHANGELOG.en.md) · [Contributing Guide](CONTRIBUTING.md) · [Architecture & Contracts](docs/architecture.md) · [Builds & Releases](docs/releases.md)

**BBK Cappuccino** is a cross-platform 3D desktop emulator project for the **BBK i518 / i518B Music Phone**, natively supporting **Linux (x64 / ARM64)**, **macOS (Apple Silicon / Intel)**, and **Windows (x64)**.

This repository (`bbk-cappuccino`) contains **no** emulator engine, 3D model sources, or desktop application code of its own; it tracks only the multi-repo manifest ([`.meta.yaml`](.meta.yaml)), task runner scripts ([`justfile`](justfile), [`tools/workspace.py`](tools/workspace.py)), integration CI ([`.github/workflows/integration.yml`](.github/workflows/integration.yml)), and release packaging pipeline ([`.github/workflows/release.yml`](.github/workflows/release.yml), [`tools/package.py`](tools/package.py), [`tools/distribution.py`](tools/distribution.py)). Through these reproducible manifests and scripts, it connects three independently versioned and licensed component repositories into a unified product: an **Unicorn (`ARM926EJ-S` / `MT6235B`)** emulator running unmodified retail firmware, a **1:1 real-scale Blender asset pipeline** featuring white and black colorways with a non-laminated display, and a **Tauri v2 + React Three Fiber + Three.js** desktop shell with studio rendering and audio/peripheral controls.

> **Scope & Legal Boundary**: This project is dedicated to **computer systems education** and **digital preservation of a discontinued feature phone**. None of the four repositories **contain, provide, or distribute any retail firmware binaries (`ROM`, `SECONDARY_ROM`, `DEMAND_PAGING_ROM0`), `.sym` symbol tables, or copyrighted commercial assets**. Running real firmware requires supplying files legally extracted from hardware you own; without firmware, you can switch the desktop app to `Mock` transport mode to inspect the 3D hardware, key animations, and local audio preview.

## Screenshots

The previews below are linked directly from the three upstream component repositories, highlighting the desktop shell experience, native `240×320` emulator frames, and 1:1 measured Blender hardware renders:

### Desktop Application ([bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop))

| Main View | White Chassis Reflection | Non-Laminated Screen Closeup |
| :---: | :---: | :---: |
| ![Main View](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-main-use.png) | ![White Chassis Reflection](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-white-reflection.png) | ![Non-Laminated Screen Closeup](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-white-screen-bezel.png) |
| **Keypad Backlight Closeup** | **Rear Camera Closeup** | **Battery Settings** |
| ![Keypad Backlight Closeup](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-black-keypad-backlight.png) | ![Rear Camera Closeup](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/closeup-back-camera.png) | ![Battery Settings](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-desktop/main/docs/assets/app-settings-battery.png) |

### Native Emulator Firmware Frames ([bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator))

| Idle Home Screen | Main Menu (12-Icon Grid) | Music Player (陈致逸 - 山雀儿) | UC Browser (Mobile Sohu News) |
| :---: | :---: | :---: | :---: |
| <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-idle.png" width="180" alt="Idle Home Screen" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-main-menu.png" width="180" alt="Main Menu (12-Icon Grid)" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-music-player.png" width="180" alt="Music Player (陈致逸 - 山雀儿)" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-uc-sohu.png" width="180" alt="UC Browser (Mobile Sohu News)" /> |
| **Game: UFO Invasion** | **Game: Magic Match-3** | **English Hall Main Menu** | **English-Chinese Dictionary (`apple`)** |
| <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-game-ufo.png" width="180" alt="Game: UFO Invasion" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-game-match3.png" width="180" alt="Game: Magic Match-3" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-english-hall.png" width="180" alt="English Hall Main Menu" /> | <img src="https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-emulator/main/docs/assets/screenshot-english-dict.png" width="180" alt="English-Chinese Dictionary (apple)" /> |

> See [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator/blob/main/README_en.md#screenshots) for additional native LCD captures (System Settings, Synthetic Camera Preview, Vocabulary Trainer, English Exam) and architecture diagrams.

### 1:1 3D Phone Model & Details ([bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender))

| White & Black Units (Front) | White & Black Units (Rear) | Black Keypad Closeup | White Bottom Ports |
| :---: | :---: | :---: | :---: |
| ![White and Black Units Front](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/hero_dual_front.png) | ![White and Black Units Rear](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/hero_dual_back.png) | ![Black Keypad Closeup](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/black_keypad_macro.png) | ![White Bottom Ports](https://raw.githubusercontent.com/rainafter-labs/bbk-cappuccino-blender/main/docs/assets/white_bottom.png) |

> See [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender/blob/main/README_en.md#showcase) for more single-colorway views and macro renders.

## Feature Overview

| Area | Capabilities | Owned By |
| --- | --- | --- |
| **Hardware, Firmware & System Emulation** | `MT6235B` (`ARM926EJ-S` / `Nucleus RTOS` / `MAUI`) execution, MMIO & 50-line CIRQ, dual-partition FAT16 (`C:\` / `D:\`) & virtual SD (`E:\`), `240×320` 6-layer LCD, native & JBlend Java games, Music Player, English dictionaries & *English Hall*, camera, virtual SIM, and HTTPS→XHTML-MP web proxy | [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) |
| **1:1 3D Visual Assets** | Real-world `47 × 113 × 13.6 mm` dimensions, white & black colorways, non-laminated screen (`0.76 mm` air gap), two-layer crystal keycaps, 13 procedural Cairo textures, and 5 outward-normal peripheral anchors | [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) |
| **3D Desktop Shell & Interaction** | Tauri v2 (`wry` / `cef` generic runtime), incremental LCD fast path & AgX post-processing, 8-channel WebAudio mixer (with graph boundary reserved for HRTF spatialization), multi-GPU selection, firmware vault, and keyboard/gamepad presets | [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) |
| **Integration, Verification & 5-Platform Packaging** | `.meta.yaml` multi-repo cloning & local source linking, TS/Rust/Python contract & sidecar handshake verification, cross-repo release dispatch, and `release.lock.json`-pinned portable & source archives | **bbk-cappuccino** (this repo) |

## Four-Repo Architecture & Collaboration

The four repositories keep **separate Git histories, independent semantic versions, and distinct open-source licenses** (no Git submodules, no monorepo merge). They coordinate through **explicit binary/asset contracts, versioned release bundles, and CI dispatch**:

```mermaid
flowchart LR
    subgraph Upstream["Upstream Producers (Independent Commits & Releases)"]
        EMU["bbk-cappuccino-emulator<br/>GPL-2.0-only · Python + Unicorn"]
        BLD["bbk-cappuccino-blender<br/>GPL-2.0-or-later / CC-BY-SA-4.0 / OFL-1.1"]
    end

    subgraph Consumer["Desktop Consumer (Standalone-Capable)"]
        DSK["bbk-cappuccino-desktop<br/>GPL-3.0-or-later · Tauri v2 + R3F + Rust"]
    end

    subgraph Integration["This Repo (.meta.yaml · justfile · tools/ · .github/workflows/)"]
        ROOT["bbk-cappuccino<br/>meta + just + CI + release.lock.json"]
    end

    EMU -->|"mtk6235-sidecar subprocess + stdio v1<br/>20 golden fixtures"| DSK
    BLD -->|"bbk-i518-web-ver.zip<br/>i518.glb + manifestVersion: 1"| DSK
    EMU -.->|"upstream-release dispatch"| ROOT
    BLD -.->|"upstream-release dispatch"| ROOT
    ROOT -->|"just sync / assets / check<br/>links upstreams.local.toml"| DSK
    ROOT -->|"locks desktop commit & upstream SHA256<br/>builds 7 packages for 5 targets"| DSK
```

### Repository Roles & Integration Boundaries

| Directory / Repo | Role | Deliverables & Collaboration Mechanism | License |
| --- | --- | --- | --- |
| Root · [bbk-cappuccino](https://github.com/rainafter-labs/bbk-cappuccino) | Integration verification & release packaging | Maintains [`.meta.yaml`](.meta.yaml), [`justfile`](justfile), [tools/workspace.py](tools/workspace.py), [tools/package.py](tools/package.py), and [tools/distribution.py](tools/distribution.py); runs latest-source integration CI, resolves [Desktop `upstreams.toml`](https://github.com/rainafter-labs/bbk-cappuccino-desktop/blob/main/upstreams.toml) into a single `release.lock.json`, and packages five-platform portable bundles & `*-sources.zip` | `GPL-3.0-or-later` |
| `emulator/` · [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | Hardware & firmware emulator | Provides both the `mtk6235` CLI/GUI and headless `mtk6235-sidecar`; owns the big-endian stdio binary protocol `v1` spec and 20 golden fixtures; publishes 5-platform `mtk6235-sidecar-*.tar.zst` archives and dispatches `upstream-release` to this repo | `GPL-2.0-only` |
| `blender/` · [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) | 3D phone assets & export pipeline | Exports uncompressed `bbk-i518-web-<ver>.zip` from `i518.blend` via `export_web.py` / `verify_web_export.py` (`i518.glb`, `manifest.json`, 16 key `node`/`baseNode` pairs, screen placeholder, 5 anchors); dispatches `upstream-release` on tagged releases | Scripts `GPL-2.0-or-later`; assets `CC-BY-SA-4.0 OR GPL-2.0-or-later`; fonts `OFL-1.1` |
| `desktop/` · [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | 3D desktop shell & consumer | Declares supported ranges in `upstreams.toml` and links sibling source checkouts via `upstreams.local.toml`; runs `gltf-transform` (meshopt) optimization, dual TS/Rust `bbk-protocol` codecs, Tauri hub, and 3D/audio rendering | `GPL-3.0-or-later` |

### Runtime & Asset Contracts

1. **Process & License Isolation**: Desktop never links emulator source code directly; it spawns `mtk6235-sidecar` as an isolated child process exchanging `240×320` frames, 8-channel audio commands, device LED/vibrator states, and keypad/peripheral events over stdio binary protocol `v1` (see [Architecture & Contracts](docs/architecture.md)).
2. **Read-Only Model Contract**: Blender owns geometry, baked textures, colorway roots, and node/anchor naming (`manifestVersion: 1`). Desktop validates and optimizes the bundle into meshopt GLB without modifying `.blend` sources.
3. **Cross-Repo Change Order**: Protocol or hardware changes land first in `emulator/` (spec, implementation, golden fixtures) before updating `desktop/` codecs and UI. Visual model changes land in `blender/` scripts, followed by `just assets` to re-export, verify, and rebuild the desktop app.

## Choosing How to Use or Develop

### Option A: End Users (Prebuilt Portable Bundles)

Download your build from [GitHub Releases](https://github.com/rainafter-labs/bbk-cappuccino/releases) and check the SHA-256 digest in the asset list or release notes. Import your own legally dumped firmware in Settings or try `Mock` mode.

- **Linux x64 / ARM64** — The standard build (`linux-<arch>.AppImage`) uses your system’s WebKitGTK 4.1, GTK 3 and GStreamer. Choose Full (`linux-<arch>-full.AppImage`) to get these dependencies bundled. Both include the emulator and 3D model. Save the `.AppImage` in a permanent location, run `chmod +x filename.AppImage`, then double-click it. The first launch registers the app and icon in your user menu. Launch again after moving the file to update the path. Without FUSE, run `./filename.AppImage --appimage-extract-and-run`.
- **macOS Apple Silicon / Intel** — Open the `.dmg` and drag `BBK Cappuccino.app` into `Applications`.
- **Windows x64** — Extract the entire `.zip` file, keeping `vendor/` and `LICENSES/` intact.

### Option B: Desktop UI, Shaders, or Audio Only

You do not need to clone all four repositories. Clone [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) standalone and run `pnpm upstreams:fetch && pnpm upstreams:verify` to pull verified Sidecar and Blender Web bundles directly from GitHub Releases.

### Option C: Full Four-Repo Co-Development

Install Git, [meta 0.4.1](https://github.com/gitkb/meta/releases/tag/v0.4.1) (including `meta-git`), [just](https://github.com/casey/just), Python 3.14, uv, Node.js 24, pnpm 11.7.0, Rust stable (`cargo-deny` for license checks), Blender 5.3.1 (with `Pillow` installed in Blender's bundled Python), `tar`, `zstd`, and Tauri system dependencies (see [Contributing Guide](CONTRIBUTING.md)):

```sh
meta git clone https://github.com/rainafter-labs/bbk-cappuccino.git
cd bbk-cappuccino
just doctor
just bootstrap
just dev
```

The first `just bootstrap` syncs the frozen Python environment and desktop dependencies, and runs Blender headless to export the Web asset bundle if missing (reused on subsequent runs). Run `just assets` after modifying source models, textures, or export scripts.

### Common `justfile` Commands

| Command | Behavior |
| --- | --- |
| `just sync` / `just dev` | Ensures `desktop/upstreams.local.toml` points to `../emulator` & `../blender` and builds; `dev` launches the desktop app |
| `just assets` | Re-exports and verifies the Blender Web ZIP, then syncs and rebuilds the desktop app |
| `just versions` | Prints declared `upstreams.toml` ranges, local overrides, and resolved commits/versions |
| `just resolve` | Resolves compatible upstream releases into `.build/release.lock.json` |
| `just sync-release` / `just dev-release` | Fetches and verifies upstream release artifacts from `release.lock.json`; `dev-release` also launches the app |
| `just test-contracts` | Verifies upstream contracts, TS/Rust `bbk-protocol` golden fixtures, device manifest, and optimized GLB nodes |
| `just test-integration` | Runs real `mtk6235-sidecar` handshake and exit-handling integration tests |
| `just test` / `just check` | Runs Python/TS/Rust tests, or switches to local sources and runs lint, formatting, builds, contracts, tests and `pnpm license:check` |

> **Collaboration Note**: Each of the four repositories has its own `.git` directory and commit guidelines (this root repo also provides `.agents/skills/commit-message` and `.agents/skills/commit-message-groups`). Check repository status with `meta git status` and commit each repository separately. Never run destructive `meta git update` cleanup flags or commit `emulator.toml`, firmware files, disk images, or `desktop/upstreams.local.toml`.

## Releases & Reproducibility

Automation in this repository follows two pipelines (see [Builds & Releases](docs/releases.md)):

- **Latest-Source Integration** ([.github/workflows/integration.yml](.github/workflows/integration.yml)): Runs on `main` pushes, PRs, manual dispatch, and weekly schedule; checks out all component repos, exports Blender assets, and runs protocol, frontend, and Rust tests.
- **Product Integration & 5-Platform Release** ([.github/workflows/release.yml](.github/workflows/release.yml)): Runs daily at 04:17 UTC, on `upstream-release` dispatches from Emulator/Blender, or on `v*` product tags. A single `frontend` job builds and validates the frontend, contract tests, and license gates once; then all five targets (`linux-x64`, `linux-arm64`, `macos-arm64`, `macos-x64`, `windows-x64`, with `macos-x64` cross-compiled on Apple Silicon and handshake-tested via Rosetta 2) consume the same `release.lock.json`, package platform deliverables via [tools/package.py](tools/package.py), verify SHA-256 checksums, and publish seven packages for five targets with bilingual release notes.

Reproduce a release package locally:

```sh
just resolve
just sync-release
just test-contracts
just test-integration
(cd desktop && cargo build --locked --release -p bbk-cappuccino-desktop --features custom-protocol)
python3 tools/package.py
```

Packaged outputs are written under `.build/release-stage/release-packages/` (with internal checksums in `release-checksums/`). Each bundle embeds `SOURCE.md` (linking to pinned commits and upstream releases), `THIRD-PARTY-NOTICES.md`, and `vendor/release.lock.json`. Packaging rejects older Sidecars missing sources or license files.

Run `just sync` afterward to return to local source co-development.

## Legal Notice & Disclaimer

1. **No Retail Firmware or Commercial Assets**: Neither this repository nor any component repository provides or distributes retail firmware, `.sym` symbol tables, factory data packs, or copyrighted dictionaries/media. Firmware required to boot the OS must be extracted by the user from legitimately owned hardware strictly for personal study, research, and digital preservation.
2. **Trademarks**: Brand names and marks such as "BBK", "步步高", "vivo", "SRS", "WOW HD", and third-party pre-installed software names belong to their respective owners. This project is an independent non-commercial reconstruction with no affiliation or endorsement.

## License

Scripts, configuration files, and workflow definitions in this repository are licensed under **[GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](LICENSE)**. Each component repository retains its own license:

| Component | License (SPDX) | Boundary |
| --- | --- | --- |
| **bbk-cappuccino** (this repo) | `GPL-3.0-or-later` | Multi-repo manifest, integration CI scripts, and packaging tools (see [LICENSE](LICENSE)) |
| [bbk-cappuccino-desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) | `GPL-3.0-or-later` | `pnpm license:check` checks Cargo and production Node dependencies separately |
| [bbk-cappuccino-emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) | `GPL-2.0-only` | Independent process over stdio. The specification and synthetic fixtures can be reused under their accompanying MIT license |
| [bbk-cappuccino-blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) | `GPL-2.0-or-later` (scripts)<br/>`CC-BY-SA-4.0 OR GPL-2.0-or-later` (assets)<br/>`OFL-1.1` (bundled fonts) | Ships `LICENSE`, `LICENSES/*.txt`, and `ATTRIBUTION.md` inside exported bundles |

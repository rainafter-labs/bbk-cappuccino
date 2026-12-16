# Changelog

[简体中文](CHANGELOG.md) | English

This file documents user-facing features, improvements, and fixes in each public release of **BBK Cappuccino**. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases adhere to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **Writing guidelines**: Record only changes that affect how users install, run, or experience the app, leaving out internal CI or refactoring noise. Write in plain language so every entry stands on its own—state what changed, which platform or scenario it applies to, and the visible result—without requiring readers to inspect Git commits. Before pushing a `v*` product tag, move pending items into `## [vX.Y.Z] - YYYY-MM-DD` and keep [CHANGELOG.md](CHANGELOG.md) in sync.

## [Unreleased]

### Added

- **Standard and Full Linux AppImage editions**: The Standard build uses your system's WebKitGTK 4.1, GTK 3, and GStreamer libraries for a smaller download, while the Full build bundles those UI and audio runtimes for distributions that lack them. Both editions include the emulator and 3D phone model and automatically register a desktop entry and icon on first launch.

### Changed

- **Smaller bundled emulator footprint**: Dropped unused headless graphics dependencies and kept only the ARM emulation components, reducing package size and first-launch extraction time.

### Fixed

- **macOS Settings rendering**: Fixed black rectangles appearing on certain controls inside the Settings dialog on macOS.
- **Linux taskbar icon and AppImage relaunch**: Fixed the missing application icon in Linux taskbars/app switchers and ensured in-app restarts reopen the current AppImage path reliably.

## [v0.1.0] - 2026-12-14

### Added

- **Initial cross-platform desktop release**: Ships ready-to-run builds for Windows (x64 portable ZIP), macOS (Apple Silicon and Intel `.dmg` installers), and Linux (x64 and ARM64) with no development environment required.
- **Interactive 1:1 3D BBK i518 hardware**: Switch between white and black colorways featuring the non-laminated display and crystal keycaps, with mouse, keyboard, and gamepad input plus multi-channel audio playback.
- **Retail firmware emulation and firmware-free preview**: Import legally dumped firmware from hardware you own in Settings to run the original system UI, music player, built-in and Java games, English Hall, dictionary, and web proxy; without firmware, use `Mock` mode to inspect the 3D phone, key animations, and local audio.
- **Transparent, firmware-free distribution**: Contains no retail firmware binaries (`ROM` / `.sym`) or copyrighted commercial assets, and includes source references (`SOURCE.md`), third-party license notices (`THIRD-PARTY-NOTICES.md`), and the exact version lock (`release.lock.json`) in every package for independent verification.

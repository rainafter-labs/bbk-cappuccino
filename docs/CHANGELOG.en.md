# Changelog

[简体中文](CHANGELOG.md) | English

This file documents user-facing features, improvements, and fixes in each public release of **BBK Cappuccino**. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases adhere to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **Writing guidelines**: Record only changes that affect how users install, run, or experience the app, leaving out internal CI or refactoring noise. Write in plain language so every entry stands on its own—state what changed, which platform or scenario it applies to, and the visible result—without requiring readers to inspect Git commits. Before pushing a `v*` product tag, move pending items into `## [vX.Y.Z] - YYYY-MM-DD` and keep [CHANGELOG.md](CHANGELOG.md) in sync.

## [Unreleased]

## [v0.2.1] - 2026-12-16

### Fixed

- **Linux AppImage firmware boot failure (`Errno 30: Read-only file system`)**: Moved the packaged emulator's working directory and default internal NAND storage image out of the read-only application bundle into the user's writable application data directory, isolated per firmware folder. Both Standard and Full Linux AppImage editions now boot firmware directly from read-only mounts, and macOS/Windows users keep their per-firmware NAND data across app upgrades.

## [v0.2.0] - 2026-12-16

### Added

- **Split-pane Liquid Glass Settings with live search**: Redesigned the Settings dialog with a two-column inset-grouped layout, sidebar navigation, instant bilingual search, detail subpages, and a dedicated Battery & Peripherals tab.
- **Two-way host folder sync for the virtual SD card**: Select any local folder directly as the phone's SD card; files sync automatically on boot and changes are safely written back on shutdown or swap.
- **Live host webcam capture**: Streams live frames from your computer's camera into the emulated phone so built-in camera features work with real video input.
- **Standard and Full Linux AppImage editions**: The Standard build uses your system's WebKitGTK 4.1, GTK 3, and GStreamer libraries for a smaller download, while the Full build bundles those UI and audio runtimes for distributions that lack them. Both editions include the emulator and 3D phone model and automatically register a desktop entry and icon on first launch.

### Changed

- **Streamlined single-folder firmware setup**: Replaced archive import and separate factory `config` pickers with direct in-place selection of an extracted firmware folder, automatically detecting its `config/` directory.
- **Smaller bundled emulator footprint**: Dropped unused headless graphics dependencies and kept only the ARM emulation components, reducing package size and first-launch extraction time.

### Fixed

- **macOS Settings rendering and nested glass buttons**: Fixed black rectangles on Settings controls on macOS and eliminated background bleed-through on nested glass button groups inside menus or hot-reloaded views.
- **Settings restoration and compliance reset**: Fixed saved settings hydration on startup and ensured clearing the firmware folder resets the compliance acknowledgment state.
- **Linux camera preview, taskbar icon, and AppImage relaunch**: Fixed Linux WebView camera mounting and frame fallback decoding, restored the missing taskbar/app-switcher icon, and ensured in-app restarts reopen the current AppImage path reliably.

## [v0.1.0] - 2026-12-14

### Added

- **Initial cross-platform desktop release**: Ships ready-to-run builds for Windows (x64 portable ZIP), macOS (Apple Silicon and Intel `.dmg` installers), and Linux (x64 and ARM64) with no development environment required.
- **Interactive 1:1 3D BBK i518 hardware**: Switch between white and black colorways featuring the non-laminated display and crystal keycaps, with mouse, keyboard, and gamepad input plus multi-channel audio playback.
- **Retail firmware emulation and firmware-free preview**: Import legally dumped firmware from hardware you own in Settings to run the original system UI, music player, built-in and Java games, English Hall, dictionary, and web proxy; without firmware, use `Mock` mode to inspect the 3D phone, key animations, and local audio.
- **Transparent, firmware-free distribution**: Contains no retail firmware binaries (`ROM` / `.sym`) or copyrighted commercial assets, and includes source references (`SOURCE.md`), third-party license notices (`THIRD-PARTY-NOTICES.md`), and the exact version lock (`release.lock.json`) in every package for independent verification.

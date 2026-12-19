# Changelog

[简体中文](CHANGELOG.md) | English

This file documents user-facing features, improvements, and fixes in each public release of **BBK Cappuccino**. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases adhere to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **Writing guidelines**: Record only changes that affect how users install, run, or experience the app, leaving out internal CI or refactoring noise. Write in plain language so every entry stands on its own—state what changed, which platform or scenario it applies to, and the visible result—without requiring readers to inspect Git commits. Before pushing a `v*` product tag, move pending items into `## [vX.Y.Z] - YYYY-MM-DD` and keep [CHANGELOG.md](CHANGELOG.md) in sync.

## [Unreleased]

## [v0.3.2] - 2026-12-19

### Added

- **Direct compressed audio passthrough and chunked playback**: Long tracks and firmware-requested compressed audio can now be streamed in chunks and decoded directly via Web Audio on the desktop, automatically falling back to WAV if decoding fails—fixing silent playback for tracks exceeding the single-frame limit.

### Fixed

- **Fixed background music pause/resume and sound-effect conflicts**: Stopping UI or notification tones no longer stops active background music or resets its progress; background music now suspends and resumes reliably per firmware logic, and paused tracks can resume even after being evicted from the audio cache.
- **Fixed power-on via long-pressing the End key**: Resolved an issue where holding the End key for two seconds after powering off failed to boot the phone back up.
- **Fixed QQ2010 and QQ Browser networking crashes**: Prevented null-callback crashes caused by spurious write notifications, extended the legacy vtable for QQ Browser plugin compatibility, short-circuited obsolete background config polling to avoid heap exhaustion, and blocked dead relay hosts.
- **Improved missing factory-asset hints and crash diagnostics**: Displays a warning in Settings when the firmware folder lacks a factory `config/` folder or archive and automatically rebuilds internal storage once supplied; latches the first fatal error headline so long stack traces or generic exit events do not overwrite the root cause.

## [v0.3.1] - 2026-12-19

### Fixed

- **Fixed lagging Liquid Glass refraction on the toolbar during phone motion**: While rotating or dragging the 3D phone, toolbar glass now reuses scene scissor bounds and the shared backdrop texture to refresh sampling over visible regions; during slow consecutive frames it coalesces at most one adjacent frame, and immediately syncs the latest frame once settled, when the LCD updates, or when a popover opens.

## [v0.3.0] - 2026-12-19

### Added

- **Cross-platform light/dark theme synced with the 3D studio**: Added an appearance theme setting that switches both the app UI and the 3D studio backdrop/stage seamlessly, including Linux cold-start and live-toggle support.
- **Follow-system interface language**: Added a System option to Language settings so the app automatically defaults to Chinese or English based on your OS locale.
- **Window state persistence and flicker-free startup**: Remembers the main window's position, size, and maximized state across restarts, and waits until the first 3D frame and lighting are initialized before revealing the window to prevent startup flicker.
- **Native interaction guards, frosted glass tooltips, and one-click log copy**: Added native desktop interaction guards and viewport-aware frosted glass tooltips, added one-click diagnostic log copying, and made repository entries clickable links to GitHub in the open-source licenses detail view.
- **Liquid Glass battery slider and dynamic app version**: Replaced the battery level control with a green Liquid Glass slider, updated the About copy, and displayed the app version dynamically.

### Changed

- **Photo-calibrated white and black i518 3D hardware**: Rebuilt the rear camera's slim metal inner ring and three-element lens group with layered rendering to mask sensor glare; smoothed rear shell corner curvature and highlights, made the headphone jack flush, recessed the bottom port, and refined keypad stroke proportions.
- **Refined Settings navigation and canvas interactions**: Reduced Settings sidebar switching latency with cleaner copy, defaulted the menu's Settings shortcut to the Battery & Peripherals tab, and removed double-click camera toggling on the canvas to avoid accidental triggers.

### Fixed

- **Prevented rear-view clicks from hitting front keys**: Clicking the back of the phone or areas occluded by the housing no longer passes through to trigger front keypad buttons.
- **Disabled whole-page zoom and fixed titlebar dragging**: Blocked WebView and touch-gesture whole-page zooming while keeping two-finger 3D canvas gestures intact, and restored dragging on the immersive main window titlebar.
- **Eliminated false low-FPS warnings and fixed live diagnostics**: Triggered performance warnings only when sustained active 3D rendering averages below 30 FPS for 5 seconds, removing false alerts on idle frames; fixed draw-call stats and enabled live FPS/log updates.
- **Fixed tooltip overlap, keycap transmission flicker, and firmware clear persistence**: Fixed top-layer tooltip clipping and overlap in expanded states, kept crystal keycap transmission consistent while rotating in Ultra quality, and ensured clearing the firmware folder persists across restarts.
- **Preserved FAT16 hidden and system attributes in virtual SD sync**: Kept and synced FAT16 hidden/system attributes during two-way host folder sync and offline image rebuilds (via `.hidden` on Linux and hidden file attributes on Windows), preventing system folders such as `@JAVA` from appearing unexpectedly.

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

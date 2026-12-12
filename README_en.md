# BBK Cappuccino

[简体中文](README.md)

BBK Cappuccino runs BBK i518B firmware in an emulator and connects its display, audio and keypad to an interactive 3D phone. Supply your own legally obtained firmware.

The workspace keeps three independent repositories together with [meta](https://github.com/gitkb/meta/releases/tag/v0.4.1).

- [Emulator](https://github.com/rainafter-labs/bbk-cappuccino-emulator) implements the MT6235B and the stdio protocol.
- [Blender](https://github.com/rainafter-labs/bbk-cappuccino-blender) maintains the model and exports the Web asset bundle.
- [Desktop](https://github.com/rainafter-labs/bbk-cappuccino-desktop) runs the Tauri shell, 3D scene and audio engine. It can also build independently using published components.

Install Git, meta, just, Python 3.14, uv, Node.js 24, pnpm 11.7.0, Rust, Blender 5.3.1, tar, zstd and the Tauri system dependencies.

```sh
meta git clone https://github.com/rainafter-labs/bbk-cappuccino.git
cd bbk-cappuccino
just doctor
just bootstrap
just dev
```

The first bootstrap bakes the model in Blender. Run `just assets` after changing the source model or textures. Use `just resolve` to select compatible releases, `just dev-release` to run them and `just sync` to return to local sources. Each product release records its exact component versions, commits and checksums in `release.lock.json`.

Workspace tools are licensed under [GPL-3.0-or-later](LICENSE). The components retain their respective licenses.

# Harmonia Windows host

The Tauri v2 host embeds the complete React build. A single Windows WebView2 window
loads the bundled assets and accepts local navigation only. The compatibility layer
in `bridge.js` preserves the editor command names. The two Tauri commands send
window actions to Rust and engine operations to the packaged Python worker.

## Build from the project root

Use a Windows x64 machine with the MSVC Rust toolchain, Windows SDK, Node.js and
the Harmonia Python environment. Prepare the Basic Pitch model and native
`harmonia_core` extension using the project setup first. Use an empty output folder
for a fresh release.

```powershell
$env:HARMONIA_DIST = Join-Path $env:TEMP 'Harmonia-portable'
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
cargo test --manifest-path src-tauri/Cargo.toml --locked --release
cargo build --manifest-path src-tauri/Cargo.toml --locked --release
python tools/build.py --worker
python src-tauri/notices.py $env:HARMONIA_DIST
Copy-Item src-tauri/target/release/Harmonia.exe -Destination $env:HARMONIA_DIST
Copy-Item 'docs/Start here.txt' -Destination $env:HARMONIA_DIST
node frontend/desktop-check.mjs "$env:HARMONIA_DIST/Harmonia.exe"
```

Run `Harmonia.exe` in the resulting directory and keep the sibling `worker`
directory and all three notice archives together. If `CARGO_TARGET_DIR` is set,
copy the host from that target directory instead.

## Runtime

The worker receives the host window handle for native file dialogs. Each command
has a numeric ID and uses UTF-8 JSON over inherited anonymous pipes. Replies may
arrive out of order. Native file drops are forwarded by the host. A drag out of
the editor releases host mouse capture before the worker initiates the OLE drag.
Closing the window sends the worker a shutdown packet and allows eight seconds
for cleanup.

To test without changing the user's library, launch the host with a temporary
`HARMONIA_HOME` and a separate `WEBVIEW2_USER_DATA_FOLDER`. Keep both variables
local to the test process.

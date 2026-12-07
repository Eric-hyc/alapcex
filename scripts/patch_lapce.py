#!/usr/bin/env python3
"""Repoint lapce's floem deps and adapt desktop-only APIs for Android.

Runs in CI. lapce vendored at ./lapce, floem at ./floem, wasi at ./wasi-experimental-http.
"""
import re

p = 'lapce/Cargo.toml'
s = open(p).read()

# floem -> ../floem (our adapted copy, rev 31fa8f4)
s = re.sub(
    r'\[workspace\.dependencies\.floem\]\n# path = "[^"]*"\ngit = "https://github\.com/lapce/floem"\nrev = "[^"]+"\n',
    '[workspace.dependencies.floem]\npath = "../floem"\n', s)

# floem-editor-core -> ../floem/editor-core
s = re.sub(
    r'\[workspace\.dependencies\.floem-editor-core\]\n# path = "[^"]*"\ngit = "https://github\.com/lapce/floem"\nrev = "[^"]+"\n',
    '[workspace.dependencies.floem-editor-core]\npath = "../floem/editor-core"\n', s)

# lapce enables a feature our floem does not ship: drop it.
s = s.replace(', "rfd-async-std"', '')

open(p, 'w').write(s)

# ---------------------------------------------------------------------------
# winit fork: floem 31fa8f4 needs winit::window::CursorIcon and
# winit::window::Fullscreen to be public. winit::window == winit_core::window.
ww = 'winit/winit-core/src/window.rs'
ws = open(ww).read()
ws = ws.replace('use cursor_icon::CursorIcon;', 'pub use cursor_icon::CursorIcon;')
ws = ws.replace(
    'use crate::monitor::{Fullscreen, MonitorHandle};',
    'pub use crate::monitor::Fullscreen;\nuse crate::monitor::MonitorHandle;')
open(ww, 'w').write(ws)

# ---------------------------------------------------------------------------
# floem key.rs: the resolved keyboard_types NamedKey has no `Space` variant;
# represent it as Key::Character(" ").
kk = 'floem/src/views/editor/keypress/key.rs'
ks = open(kk).read()
ks = ks.replace('Key::Named(Space),', 'Key::Character(" ".into()),')
open(kk, 'w').write(ks)

# ---------------------------------------------------------------------------
# wasi-experimental-http-wasmtime (vendored, wasmtime-14 era): pin wasmtime to
# "14" so it does not resolve to 51 and split the graph.
wc = 'wasi-experimental-http/crates/wasi-experimental-http-wasmtime/Cargo.toml'
cw = open(wc).read()
cw = cw.replace('wasmtime = "*"', 'wasmtime = "14"')
cw = cw.replace('wasmtime-wasi = "*"', 'wasmtime-wasi = "14"')
cw = cw.replace('wasi-common = "*"', 'wasi-common = "14"')
open(wc, 'w').write(cw)

# wasmtime::Error does NOT implement std::error::Error on aarch64-linux-android,
# so the 5 linker.func_wrap(...)? calls need the error mapped to anyhow.
q = 'wasi-experimental-http/crates/wasi-experimental-http-wasmtime/src/lib.rs'
w = open(q).read()
for pat in (
    '        ).map_err(|e| anyhow::format_err!("wasi experimental http: {}", e))?;',
    '        ).map_err(|e| anyhow::format_err!("wasi experimental http: {e}"))?;',
):
    w = w.replace(pat, '        )?;')
w = w.replace(
    '            },\n        )?;',
    '            },\n        ).map_err(|e| anyhow::format_err!("wasi experimental http: {}", e))?;')
w = w.replace(
    '    pub fn add_to_linker<T>(',
    "    pub fn add_to_linker<T: 'static>(")
open(q, 'w').write(w)

# ---------------------------------------------------------------------------
# trash: no Android backend; adapt to move_to_trash on android.
r = 'lapce/lapce-proxy/Cargo.toml'
t = open(r).read()
t = t.replace('trash = "3.0.6"\n', '')
t = t.rstrip('\n') + (
    '\n\n# trash has no Android backend; dispatch.rs adapts the call there\n'
    "[target.'cfg(not(target_os = \"android\"))'.dependencies.trash]\n"
    'version = "3.0.6"\n')
open(r, 'w').write(t)

d = 'lapce/lapce-proxy/src/dispatch.rs'
u = open(d).read()
OLD = (
    '            TrashPath { path } => {\n'
    '                let result = trash::delete(path)\n'
    '                    .map(|_| ProxyResponse::Success {})\n'
    '                    .map_err(|e| RpcError {\n'
    '                        code: 0,\n'
    '                        message: e.to_string(),\n'
    '                    });\n')
NEW = (
    '            TrashPath { path } => {\n'
    '                #[cfg(not(target_os = "android"))]\n'
    '                let result = trash::delete(path)\n'
    '                    .map(|_| ProxyResponse::Success {})\n'
    '                    .map_err(|e| RpcError {\n'
    '                        code: 0,\n'
    '                        message: e.to_string(),\n'
    '                    });\n'
    '                #[cfg(target_os = "android")]\n'
    '                let result = move_to_trash(&path)\n'
    '                    .map(|_| ProxyResponse::Success {})\n'
    '                    .map_err(|e| RpcError {\n'
    '                        code: 0,\n'
    '                        message: e.to_string(),\n'
    '                    });\n')
assert OLD in u, 'dispatch.rs TrashPath arm not found'
u = u.replace(OLD, NEW)
if 'fn move_to_trash' not in u:
    u += (
        '\n\n#[cfg(target_os = "android")]\n'
        'fn move_to_trash(path: &std::path::Path) -> std::io::Result<()> {\n'
        '    let Some(parent) = path.parent() else {\n'
        '        return Err(std::io::Error::new(std::io::ErrorKind::InvalidInput, "no parent dir"));\n'
        '    };\n'
        '    let Some(name) = path.file_name() else {\n'
        '        return Err(std::io::Error::new(std::io::ErrorKind::InvalidInput, "no file name"));\n'
        '    };\n'
        '    let trash_dir = parent.join(".trash");\n'
        '    std::fs::create_dir_all(&trash_dir)?;\n'
        '    std::fs::rename(path, trash_dir.join(name))?;\n'
        '    Ok(())\n'
        '}\n')
open(d, 'w').write(u)

# ---------------------------------------------------------------------------
# floem 31fa8f4 vs our floem-winit fork: ApplicationHandler has
# `destroy_surfaces`, not `exiting`. Rename floem's impl to match.
fa = 'floem/src/app.rs'
fs = open(fa).read()
fs = fs.replace(
    '    fn exiting(&mut self, _event_loop: &dyn ActiveEventLoop) {',
    '    fn destroy_surfaces(&mut self, _event_loop: &dyn ActiveEventLoop) {')
open(fa, 'w').write(fs)
print('=== patched (wasi-14 + func_wrap + trash + exiting + CursorIcon/Fullscreen + Space) ===')
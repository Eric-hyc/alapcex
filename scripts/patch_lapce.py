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
# winit fork: floem 31fa8f4 needs winit::window::CursorIcon/Fullscreen/Icon
# public. winit::window == winit_core::window.
ww = 'winit/winit-core/src/window.rs'
ws = open(ww).read()
ws = ws.replace('use cursor_icon::CursorIcon;', 'pub use cursor_icon::CursorIcon;')
ws = ws.replace(
    'use crate::monitor::{Fullscreen, MonitorHandle};',
    'pub use crate::monitor::Fullscreen;\nuse crate::monitor::MonitorHandle;')
ws = ws.replace('use crate::icon::Icon;', 'pub use crate::icon::Icon;')
open(ww, 'w').write(ws)

# ---------------------------------------------------------------------------
# floem key.rs round 1: the resolved keyboard_types NamedKey has no `Space`
# variant; represent it as Key::Character(" ") (expression context is fine).
kk = 'floem/src/views/editor/keypress/key.rs'
ks = open(kk).read()
ks = ks.replace('Key::Named(Space),', 'Key::Character(" ".into()),')
open(kk, 'w').write(ks)

# ---------------------------------------------------------------------------
# floem 31fa8f4 vs our floem-winit fork (keyboard_types 0.8.0):
# - ModifiersState: super_key removed -> meta_key
# - KeyCode: Meta/SuperLeft/SuperRight removed -> MetaLeft/MetaRight
# - NamedKey has no Space; in *pattern* position we must not use .into(),
#   and binding by value moves out of a shared ref (E0507). So match on
#   `...as_ref()` (Key<&str>) and compare the &str directly.
# - WindowEvent: DroppedFile/HoveredFile/HoveredFileCancelled
#   -> DragDropped/DragEntered/DragLeft, plus new DragMoved variant
# - Ime::DeleteSurrounding / ButtonSource::TabletTool need match arms

kb = 'floem/src/keyboard.rs'
ks2 = open(kb).read()
ks2 = ks2.replace('if value.super_key() {', 'if value.meta_key() {')
open(kb, 'w').write(ks2)

for kf in ('floem/src/views/editor/keypress/key.rs',
           'floem/src/views/editor/keypress/press.rs'):
    kt = open(kf).read()
    kt = kt.replace('PhysicalKey::Code(KeyCode::SuperLeft)',
                    'PhysicalKey::Code(KeyCode::MetaLeft)')
    kt = kt.replace('PhysicalKey::Code(KeyCode::SuperRight)',
                    'PhysicalKey::Code(KeyCode::MetaRight)')
    kt = kt.replace('PhysicalKey::Code(KeyCode::Meta)',
                    'PhysicalKey::Code(KeyCode::MetaLeft)')
    open(kf, 'w').write(kt)

# --- Space: per-site fixes ---
# dropdown.rs: matches! -> || comparison in expression context (allows .into()).
dd = 'floem/src/views/dropdown.rs'
dt = open(dd).read()
OLD_DD = ('            Event::KeyUp(ref key_event)\n'
          '                if matches!(\n'
          '                    key_event.key.logical_key,\n'
          '                    Key::Named(NamedKey::Enter) | Key::Named(NamedKey::Space)\n'
          '                ) =>')
NEW_DD = ('            Event::KeyUp(ref key_event)\n'
          '                if key_event.key.logical_key == Key::Named(NamedKey::Enter)\n'
          '                    || key_event.key.logical_key == Key::Character(" ".into()) =>')
assert OLD_DD in dt, 'dropdown.rs Space matches! not found'
dt = dt.replace(OLD_DD, NEW_DD)
open(dd, 'w').write(dt)

# list.rs: split the OR-arm into two arms; match on .as_ref() to avoid move.
li = 'floem/src/views/list.rs'
lt = open(li).read()
lt = lt.replace('            match key_event.key.logical_key {',
                '            match key_event.key.logical_key.as_ref() {')
OLD_LI = ('                Key::Named(NamedKey::Enter) | Key::Named(NamedKey::Space) => {\n'
          '                    list_id.update_state(ListUpdate::Accept);\n'
          '                    EventPropagation::Stop\n'
          '                }')
NEW_LI = ('                Key::Named(NamedKey::Enter) => {\n'
          '                    list_id.update_state(ListUpdate::Accept);\n'
          '                    EventPropagation::Stop\n'
          '                }\n'
          '                Key::Character(c) if c == " " => {\n'
          '                    list_id.update_state(ListUpdate::Accept);\n'
          '                    EventPropagation::Stop\n'
          '                }')
assert OLD_LI in lt, 'list.rs Space arm not found'
lt = lt.replace(OLD_LI, NEW_LI)
open(li, 'w').write(lt)

# text_input.rs: match on .as_ref(); space arm compares &str.
ti = 'floem/src/views/text_input.rs'
tt = open(ti).read()
tt = tt.replace('        let handled = match event.key.logical_key {',
                '        let handled = match event.key.logical_key.as_ref() {')
tt = tt.replace('            Key::Named(NamedKey::Space) => {',
                '            Key::Character(c) if c == " " => {')
open(ti, 'w').write(tt)

# editor/view.rs: if-let has no guard slot; use matches! with guard.
ev = 'floem/src/views/editor/view.rs'
et = open(ev).read()
et = et.replace(
    '} else if let KeyInput::Keyboard(Key::Named(NamedKey::Space), _) = keypress.key',
    '} else if matches!(&keypress.key, KeyInput::Keyboard(Key::Character(c), _) if c.as_str() == " ")')
open(ev, 'w').write(et)

# app_handle.rs: file-drag WindowEvent renames + DragMoved arms.
ah = 'floem/src/app_handle.rs'
at = open(ah).read()
at = at.replace('WindowEvent::DroppedFile(_) => "DroppedFile",',
                'WindowEvent::DragDropped { .. } => "DroppedFile",')
at = at.replace('WindowEvent::HoveredFile(_) => "HoveredFile",',
                'WindowEvent::DragEntered { .. } => "HoveredFile",')
at = at.replace('WindowEvent::HoveredFileCancelled => "HoveredFileCancelled",',
                'WindowEvent::DragLeft { .. } => "HoveredFileCancelled",')
OLD_WH = ('            WindowEvent::DroppedFile(path) => {\n'
          '                window_handle.dropped_file(path);\n'
          '            }\n'
          '            WindowEvent::HoveredFile(_) => {}\n'
          '            WindowEvent::HoveredFileCancelled => {}')
NEW_WH = ('            WindowEvent::DragDropped { paths, .. } => {\n'
          '                for path in paths {\n'
          '                    window_handle.dropped_file(path);\n'
          '                }\n'
          '            }\n'
          '            WindowEvent::DragEntered { .. } => {}\n'
          '            WindowEvent::DragMoved { .. } => {}\n'
          '            WindowEvent::DragLeft { .. } => {}')
assert OLD_WH in at, 'app_handle.rs DroppedFile dispatch arm not found'
at = at.replace(OLD_WH, NEW_WH)
at = at.replace('                WindowEvent::DragEntered { .. } => "HoveredFile",\n'
                '                WindowEvent::DragLeft { .. } => "HoveredFileCancelled",',
                '                WindowEvent::DragEntered { .. } => "HoveredFile",\n'
                '                WindowEvent::DragMoved { .. } => "DragMoved",\n'
                '                WindowEvent::DragLeft { .. } => "HoveredFileCancelled",')
open(ah, 'w').write(at)

wh2 = 'floem/src/window_handle.rs'
wt2 = open(wh2).read()
OLD_IME = ('            Ime::Disabled => {\n'
           '                self.event(Event::ImeDisabled);\n'
           '            }\n'
           '        }')
NEW_IME = ('            Ime::Disabled => {\n'
           '                self.event(Event::ImeDisabled);\n'
           '            }\n'
           '            Ime::DeleteSurrounding { .. } => {}\n'
           '        }')
assert OLD_IME in wt2, 'window_handle.rs ime match not found'
wt2 = wt2.replace(OLD_IME, NEW_IME)
open(wh2, 'w').write(wt2)

pr = 'floem/src/pointer.rs'
pt = open(pr).read()
pt = pt.replace('ButtonSource::Unknown(n) => PointerButton::Unknown(n),',
                'ButtonSource::TabletTool { .. } => PointerButton::Unknown(0),\n'
                '            ButtonSource::Unknown(n) => PointerButton::Unknown(n),')
open(pr, 'w').write(pt)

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
print('=== patched (round4: as_ref matches + matches! guard for Space, DragMoved) ===')
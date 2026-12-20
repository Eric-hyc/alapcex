#!/usr/bin/env python3
"""Android adaptation for lapce-app + floem action exports + lapce-core Directory.

Runs after patch_lapce.py. All edits are string replacements on vendored
sources so the desktop behaviour is unchanged.
"""

# ---------------------------------------------------------------------------
# floem: make file_action module available on Android. Our floem/src/file_action.rs
# has Android stubs for open_file/save_as (report "no file chosen"), desktop keeps rfd.
for f, old, new in (
    ('floem/src/lib.rs',
     '#[cfg(any(feature = "rfd-async-std", feature = "rfd-tokio"))]\npub mod file_action;',
     '#[cfg(any(feature = "rfd-async-std", feature = "rfd-tokio", target_os = "android"))]\npub mod file_action;'),
    ('floem/src/action.rs',
     '#[cfg(any(feature = "rfd-async-std", feature = "rfd-tokio"))]\npub use crate::file_action::*;',
     '#[cfg(any(feature = "rfd-async-std", feature = "rfd-tokio", target_os = "android"))]\npub use crate::file_action::*;'),
):
    t = open(f).read()
    assert old in t, f'{f}: file_action cfg not found'
    open(f, 'w').write(t.replace(old, new))

# ---------------------------------------------------------------------------
# lapce-app app.rs launch(): on Android, never respawn ourselves ("--wait"
# detach-from-terminal hack). NativeActivity already gives us a process.
fa = 'lapce/lapce-app/src/app.rs'
t = open(fa).read()
OLD_LAUNCH = ('    // small hack to unblock terminal if launched from it\n'
              '    // launch it as a separate process that waits\n'
              '    if !cli.wait {')
NEW_LAUNCH = ('    // small hack to unblock terminal if launched from it\n'
              '    // launch it as a separate process that waits\n'
              '    // (Android: never respawn; NativeActivity runs android_main directly)\n'
              '    if !cli.wait && !cfg!(target_os = "android") {')
assert OLD_LAUNCH in t, 'app.rs respawn block not found'
t = t.replace(OLD_LAUNCH, NEW_LAUNCH)
open(fa, 'w').write(t)

# ---------------------------------------------------------------------------
# lapce-core Directory: the `directories` crate has no Android backend
# (BaseDirs/ProjectDirs return None), so LapceDb::new() aborted with
# "can't get config directory". On Android, root everything under LAPCE_HOME,
# which android_main sets to the app's internal data dir.
# NOTE: in the resolved `directories` version, ProjectDirs::from_path returns
# Option<ProjectDirs> already.
dc = 'lapce/lapce-core/src/directory.rs'
t = open(dc).read()
OLD_DIR = ('    pub fn home_dir() -> Option<PathBuf> {\n'
           '        BaseDirs::new().map(|d| PathBuf::from(d.home_dir()))\n'
           '    }\n'
           '\n'
           '    #[cfg(not(feature = "portable"))]\n'
           '    fn project_dirs() -> Option<ProjectDirs> {\n'
           '        ProjectDirs::from("dev", "lapce", NAME)\n'
           '    }')
NEW_DIR = ('    #[cfg(not(target_os = "android"))]\n'
           '    pub fn home_dir() -> Option<PathBuf> {\n'
           '        BaseDirs::new().map(|d| PathBuf::from(d.home_dir()))\n'
           '    }\n'
           '\n'
           '    /// Android: the `directories` crate has no Android backend.\n'
           '    /// android_main puts the app data dir in LAPCE_HOME before\n'
           '    /// calling lapce_app::app::launch().\n'
           '    #[cfg(target_os = "android")]\n'
           '    pub fn home_dir() -> Option<PathBuf> {\n'
           '        std::env::var("LAPCE_HOME").ok().map(PathBuf::from)\n'
           '    }\n'
           '\n'
           '    #[cfg(all(not(target_os = "android"), not(feature = "portable")))]\n'
           '    fn project_dirs() -> Option<ProjectDirs> {\n'
           '        ProjectDirs::from("dev", "lapce", NAME)\n'
           '    }\n'
           '\n'
           '    /// Android: project dirs under the app data dir (LAPCE_HOME).\n'
           '    #[cfg(target_os = "android")]\n'
           '    fn project_dirs() -> Option<ProjectDirs> {\n'
           '        let base = std::env::var("LAPCE_HOME").ok()?;\n'
           '        ProjectDirs::from_path(PathBuf::from(base).join(NAME))\n'
           '    }')
assert OLD_DIR in t, 'directory.rs home_dir/project_dirs not found'
t = t.replace(OLD_DIR, NEW_DIR)
open(dc, 'w').write(t)

# ---------------------------------------------------------------------------
# floem-winit android backend: winit-core's DEFAULT `set_ime_allowed` builds an
# ImeEnableRequest whose caps say "without_hint_and_purpose" but whose data
# carries hint_and_purpose, so ImeEnableRequest::new(...) always fails and
# `.unwrap()` panics during window creation (WindowHandle::process_update ->
# set_ime_allowed). The android backend never overrode it. Provide a no-op
# (IME handled by our future custom keyboard).
wa = 'winit/winit-android/src/event_loop.rs'
t = open(wa).read()
OLD_IME = '    fn set_ime_cursor_area(&self, _position: Position, _size: Size) {}'
NEW_IME = ('    fn set_ime_cursor_area(&self, _position: Position, _size: Size) {}\n'
           '    fn set_ime_allowed(&self, _allowed: bool) {}')
assert OLD_IME in t, 'winit-android set_ime_cursor_area not found'
t = t.replace(OLD_IME, NEW_IME)
open(wa, 'w').write(t)

# ---------------------------------------------------------------------------
# lapce-app keymap.rs: keyboard_types 0.8.0 renamed SuperLeft/SuperRight -> MetaLeft/MetaRight
# and removed bare Meta and NamedKey::Space.
km = 'lapce/lapce-app/src/keypress/keymap.rs'
t = open(km).read()
t = t.replace('"meta" => KeyCode::Meta,', '"meta" => KeyCode::MetaLeft,')
t = t.replace('"super" => KeyCode::Meta,', '"super" => KeyCode::MetaLeft,')
t = t.replace('PhysicalKey::Code(KeyCode::SuperLeft)',
              'PhysicalKey::Code(KeyCode::MetaLeft)')
t = t.replace('PhysicalKey::Code(KeyCode::SuperRight)',
              'PhysicalKey::Code(KeyCode::MetaRight)')
t = t.replace('PhysicalKey::Code(KeyCode::Meta)',
              'PhysicalKey::Code(KeyCode::MetaLeft)')
t = t.replace('"space" => Key::Named(NamedKey::Space),',
              '"space" => Key::Character(" ".into()),')
# Display impl: NamedKey has no Space arm; drop it (falls through to _ => "Unidentified").
t = t.replace('                    NamedKey::Space => f.write_str("Space"),\n', '')
open(km, 'w').write(t)

# ---------------------------------------------------------------------------
# lapce-app keypress/key.rs: space is a Character now; reuse the key itself.
kf = 'lapce/lapce-app/src/keypress/key.rs'
t = open(kf).read()
t = t.replace('KeyMapKey::Logical(Key::Named(NamedKey::Space))',
              'KeyMapKey::Logical(key_without_modifiers.to_owned())')
open(kf, 'w').write(t)

# ---------------------------------------------------------------------------
# lapce-app keypress.rs:
# - our winit fork has no KeyEventExtModifierSupplement trait; key_without_modifiers
#   is a plain field on KeyEvent.
# - Space arrives as Key::Character(" ") and is handled by the Character branch,
#   so the redundant NamedKey::Space branch is removed.
kp = 'lapce/lapce-app/src/keypress.rs'
t = open(kp).read()
t = t.replace(
    '    keyboard::{Key, KeyEvent, KeyEventExtModifierSupplement, Modifiers, NamedKey},',
    '    keyboard::{Key, KeyEvent, Modifiers, NamedKey},')
t = t.replace('key_without_modifiers: ev.key.key_without_modifiers(),',
              'key_without_modifiers: ev.key.key_without_modifiers.clone(),')
OLD = ('                } else if let Key::Named(NamedKey::Space) = logical {\n'
       '                    focus.receive_char(" ");\n'
       '                    self.count.set(None);\n'
       '                    return KeyPressHandle {\n'
       '                        handled: true,\n'
       '                        keymatch,\n'
       '                        keypress,\n'
       '                    };\n'
       '                }')
assert OLD in t, 'keypress.rs Space branch not found'
t = t.replace(OLD, '                }')
open(kp, 'w').write(t)

# ---------------------------------------------------------------------------
# lapce-app update.rs: no self-update on Android (APK is reinstalled by the user).
up = 'lapce/lapce-app/src/update.rs'
t = open(up).read()
if 'self-update is not supported on Android' not in t:
    t += ('\n\n// android self-update stub: APK is reinstalled, not self-updated.\n'
          '#[cfg(target_os = "android")]\n'
          'pub fn extract(_src: &Path, _process_path: &Path) -> Result<PathBuf> {\n'
          '    Err(anyhow!("self-update is not supported on Android"))\n'
          '}\n'
          '\n'
          '#[cfg(target_os = "android")]\n'
          'pub fn restart(_path: &Path) -> Result<()> {\n'
          '    Err(anyhow!("self-update is not supported on Android"))\n'
          '}\n')
open(up, 'w').write(t)

# ---------------------------------------------------------------------------
# floem renderer gpu_resources.rs: on the Android emulator (SwiftShader GLES
# 3.0) the adapter reports max_compute_workgroups_per_dimension = 0, while
# Limits::default() / Limits::downlevel_defaults() request 65535 ->
# DeviceRequestError -> panic at floem/src/app_handle.rs:83
# (rx.recv().unwrap().unwrap()). vger only uses vertex/fragment shaders (no
# compute), so request the adapter's own limits. Also log the chosen adapter
# (shows up in logcat as RustStdoutStderr).
gr = 'floem/renderer/src/gpu_resources.rs'
t = open(gr).read()
if 'required_limits: adapter.limits(),' not in t:
    assert 'required_limits: Limits::default(),' in t, 'gpu_resources.rs Limits::default not found'
    t = t.replace('required_limits: Limits::default(),',
                  'required_limits: adapter.limits(),')
    t = t.replace('required_limits: Limits::downlevel_defaults(),',
                  'required_limits: adapter.limits(),')
    t = t.replace('use wgpu::{Backends, Limits};', 'use wgpu::Backends;')
    OLD_TX = '                tx.send(\n                    match adapter'
    NEW_TX = ('                eprintln!(\n'
              '                    "[floem] adapter: {:?} max_compute_workgroups_per_dimension={}",\n'
              '                    adapter.get_info(),\n'
              '                    adapter.limits().max_compute_workgroups_per_dimension\n'
              '                );\n'
              '                tx.send(\n'
              '                    match adapter')
    assert OLD_TX in t, 'gpu_resources.rs tx.send not found'
    t = t.replace(OLD_TX, NEW_TX)
    open(gr, 'w').write(t)

# ---------------------------------------------------------------------------
# floem app_handle.rs: touch has NO PointerMoved before PointerButton
# (winit-android sends PointerEntered{position} then PointerButton{position}),
# but WindowHandle::pointer_button uses self.cursor_position which is only
# updated by pointer_move -> taps land on the PREVIOUS touch position
# ("some keys work, some don't"). Feed the event position into pointer_move
# before handling PointerEntered / PointerButton.
ah = 'floem/src/app_handle.rs'
t = open(ah).read()
OLD_PB = ('            WindowEvent::PointerEntered { .. } => {}\n'
          '            WindowEvent::PointerLeft { .. } => {\n'
          '                window_handle.pointer_leave();\n'
          '            }\n'
          '            WindowEvent::MouseWheel { delta, .. } => {\n'
          '                window_handle.mouse_wheel(delta);\n'
          '            }\n'
          '            WindowEvent::PointerButton { state, button, .. } => {\n'
          '                window_handle.pointer_button(button, state);\n'
          '            }')
NEW_PB = ('            WindowEvent::PointerEntered { position, .. } => {\n'
          '                let position: LogicalPosition<f64> = position.to_logical(window_handle.scale);\n'
          '                let point = Point::new(position.x, position.y);\n'
          '                window_handle.pointer_move(point);\n'
          '            }\n'
          '            WindowEvent::PointerLeft { .. } => {\n'
          '                window_handle.pointer_leave();\n'
          '            }\n'
          '            WindowEvent::MouseWheel { delta, .. } => {\n'
          '                window_handle.mouse_wheel(delta);\n'
          '            }\n'
          '            WindowEvent::PointerButton {\n'
          '                state,\n'
          '                button,\n'
          '                position,\n'
          '                ..\n'
          '            } => {\n'
          '                let position: LogicalPosition<f64> = position.to_logical(window_handle.scale);\n'
          '                let point = Point::new(position.x, position.y);\n'
          '                window_handle.pointer_move(point);\n'
          '                window_handle.pointer_button(button, state);\n'
          '            }')
assert OLD_PB in t, 'app_handle.rs pointer arms not found'
t = t.replace(OLD_PB, NEW_PB)
open(ah, 'w').write(t)

print('=== patched lapce-app/core (keyboard, file_action, no-respawn, Directory, IME no-op, update stub, gpu adapter limits, touch pointer pos) ===')

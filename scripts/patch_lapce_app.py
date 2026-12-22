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

# ---------------------------------------------------------------------------
# floem window_handle.rs: enable the floem-drawn context menu (popout menus,
# top menu bar) on Android too. Linux/FreeBSD draw the menu as an overlay view
# (context_menu_view); Windows/macOS use muda. Android had no branch, so
# popout_menu / show_context_menu did nothing ("top menu unusable").
wh = 'floem/src/window_handle.rs'
t = open(wh).read()
t = t.replace('any(target_os = "linux", target_os = "freebsd")',
              'any(target_os = "linux", target_os = "freebsd", target_os = "android")')

# Android resume: TerminateWindow -> destroy_surfaces, InitWindow -> can_create_surfaces.
# floem's can_create_surfaces only creates the initial windows (initial_windows is
# drained once), so after backgrounding + resume nothing re-creates the wgpu
# surface -> black screen. Track a surface_lost flag and recreate surface+renderer.
if 'surface_lost' not in t:
    t = t.replace(
        '    dropper_file: Option<PathBuf>,\n}',
        '    #[cfg(target_os = "android")]\n'
        '    pub(crate) surface_lost: bool,\n'
        '    #[cfg(target_os = "android")]\n'
        '    pub(crate) font_embolden: f32,\n'
        '    dropper_file: Option<PathBuf>,\n}')
    t = t.replace(
        '            last_pointer_down: None,\n'
        '            dropper_file: None,\n'
        '        };',
        '            last_pointer_down: None,\n'
        '            #[cfg(target_os = "android")]\n'
        '            surface_lost: false,\n'
        '            #[cfg(target_os = "android")]\n'
        '            font_embolden,\n'
        '            dropper_file: None,\n'
        '        };')
    OLD_INIT = '    pub(crate) fn init_renderer(&mut self, gpu_resources: Option<GpuResources>) {'
    NEW_INIT = ('    #[cfg(target_os = "android")]\n'
                '    pub(crate) fn mark_surface_lost(&mut self) {\n'
                '        self.surface_lost = true;\n'
                '    }\n'
                '\n'
                '    #[cfg(target_os = "android")]\n'
                '    pub(crate) fn recreate_surface(&mut self, gpu_resources: Option<GpuResources>) {\n'
                '        if !self.surface_lost {\n'
                '            return;\n'
                '        }\n'
                '        self.surface_lost = false;\n'
                '        let Some(window) = self.window.clone() else {\n'
                '            return;\n'
                '        };\n'
                '        let scale = self.scale;\n'
                '        let size = self.size.get_untracked() * scale;\n'
                '        if let Some(resources) = gpu_resources {\n'
                '            match resources.instance.create_surface(Arc::clone(&window)) {\n'
                '                Ok(surface) => {\n'
                '                    self.paint_state = PaintState::new(\n'
                '                        window.clone(),\n'
                '                        surface,\n'
                '                        resources.clone(),\n'
                '                        scale,\n'
                '                        size,\n'
                '                        self.font_embolden,\n'
                '                    );\n'
                '                    self.init_renderer(Some(resources));\n'
                '                }\n'
                '                Err(_) => {\n'
                '                    self.surface_lost = true;\n'
                '                }\n'
                '            }\n'
                '        } else {\n'
                '            let gpu_resources_rx = GpuResources::request(\n'
                '                move |window_id| {\n'
                '                    Application::send_proxy_event(UserEvent::GpuResourcesUpdate { window_id });\n'
                '                },\n'
                '                wgpu::Features::empty(),\n'
                '                window.clone(),\n'
                '            );\n'
                '            self.paint_state = PaintState::new_pending(\n'
                '                window.clone(),\n'
                '                gpu_resources_rx,\n'
                '                scale,\n'
                '                size,\n'
                '                self.font_embolden,\n'
                '            );\n'
                '        }\n'
                '    }\n'
                '\n'
                '    pub(crate) fn init_renderer(&mut self, gpu_resources: Option<GpuResources>) {')
    assert OLD_INIT in t, 'window_handle.rs init_renderer not found'
    t = t.replace(OLD_INIT, NEW_INIT)
open(wh, 'w').write(t)

# ---------------------------------------------------------------------------
# floem app_handle.rs: hook the Android surface lifecycle into ApplicationHandle.
ah2 = 'floem/src/app_handle.rs'
t = open(ah2).read()
if 'destroy_android_surfaces' not in t:
    OLD_APP = ('            gpu_resources: None,\n'
               '            config,\n'
               '        }\n'
               '    }')
    NEW_APP = ('            gpu_resources: None,\n'
               '            config,\n'
               '        }\n'
               '    }\n'
               '\n'
               '    #[cfg(target_os = "android")]\n'
               '    pub(crate) fn destroy_android_surfaces(&mut self) {\n'
               '        for handle in self.window_handles.values_mut() {\n'
               '            handle.mark_surface_lost();\n'
               '        }\n'
               '    }\n'
               '\n'
               '    #[cfg(target_os = "android")]\n'
               '    pub(crate) fn recreate_android_surfaces(&mut self) {\n'
               '        let gpu_resources = self.gpu_resources.clone();\n'
               '        for handle in self.window_handles.values_mut() {\n'
               '            handle.recreate_surface(gpu_resources.clone());\n'
               '        }\n'
               '    }')
    assert OLD_APP in t, 'app_handle.rs ApplicationHandle::new not found'
    t = t.replace(OLD_APP, NEW_APP)
    open(ah2, 'w').write(t)

# ---------------------------------------------------------------------------
# floem app.rs: Android lifecycle hooks.
# - destroy_surfaces: mark surfaces lost; do NOT fire WillTerminate (that is
#   desktop "app is exiting" semantics; on Android it fires on every background).
# - can_create_surfaces: also re-create surfaces for existing windows on resume.
fa2 = 'floem/src/app.rs'
t = open(fa2).read()
OLD_CCS = ('    fn can_create_surfaces(&mut self, event_loop: &dyn ActiveEventLoop) {\n'
           '        while let Some(window_creation) = self.initial_windows.pop() {\n'
           '            self.handle.new_window(\n'
           '                event_loop,\n'
           '                window_creation.view_fn,\n'
           '                window_creation.config.unwrap_or_default(),\n'
           '            );\n'
           '        }\n'
           '    }')
NEW_CCS = ('    fn can_create_surfaces(&mut self, event_loop: &dyn ActiveEventLoop) {\n'
           '        while let Some(window_creation) = self.initial_windows.pop() {\n'
           '            self.handle.new_window(\n'
           '                event_loop,\n'
           '                window_creation.view_fn,\n'
           '                window_creation.config.unwrap_or_default(),\n'
           '            );\n'
           '        }\n'
           '        #[cfg(target_os = "android")]\n'
           '        self.handle.recreate_android_surfaces();\n'
           '    }')
assert OLD_CCS in t, 'app.rs can_create_surfaces not found'
t = t.replace(OLD_CCS, NEW_CCS)
OLD_DS = ('    fn destroy_surfaces(&mut self, _event_loop: &dyn ActiveEventLoop) {\n'
          '        if let Some(action) = self.handle.event_listener.as_ref() {\n'
          '            action(AppEvent::WillTerminate);\n'
          '        }\n'
          '    }')
NEW_DS = ('    fn destroy_surfaces(&mut self, _event_loop: &dyn ActiveEventLoop) {\n'
          '        #[cfg(target_os = "android")]\n'
          '        self.handle.destroy_android_surfaces();\n'
          '        #[cfg(not(target_os = "android"))]\n'
          '        if let Some(action) = self.handle.event_listener.as_ref() {\n'
          '            action(AppEvent::WillTerminate);\n'
          '        }\n'
          '    }')
assert OLD_DS in t, 'app.rs destroy_surfaces not found'
t = t.replace(OLD_DS, NEW_DS)
open(fa2, 'w').write(t)

# ===========================================================================
# Android-only cleanup: drop dead desktop cfg branches (not compiled on Android)
# ===========================================================================

# [cfg-cleanup-1] lapce-app/src/proxy.rs: windows-only creation_flags
p1 = 'lapce/lapce-app/src/proxy.rs'
t = open(p1).read()
OLD = ('pub fn new_command(program: &str) -> Command {\n'
       '    #[allow(unused_mut)]\n'
       '    let mut cmd = Command::new(program);\n'
       '    #[cfg(target_os = "windows")]\n'
       '    use std::os::windows::process::CommandExt;\n'
       '    #[cfg(target_os = "windows")]\n'
       '    cmd.creation_flags(0x08000000);\n'
       '    cmd\n'
       '}')
NEW = ('pub fn new_command(program: &str) -> Command {\n'
       '    Command::new(program)\n'
       '}')
assert OLD in t, 'proxy.rs new_command not found'
open(p1, 'w').write(t.replace(OLD, NEW))

# [cfg-cleanup-2] lapce-app/src/command.rs: macos-only command variants
p2 = 'lapce/lapce-app/src/command.rs'
t = open(p2).read()
OLD_A = ('    #[cfg(target_os = "macos")]\n'
         '    #[strum(serialize = "reveal_in_file_explorer")]\n'
         '    #[strum(message = "Reveal in Finder")]\n'
         '    RevealInFileExplorer,\n'
         '\n')
OLD_B = ('    #[cfg(target_os = "macos")]\n'
         '    #[strum(message = "Install Lapce to PATH")]\n'
         '    #[strum(serialize = "install_to_path")]\n'
         '    InstallToPATH,\n'
         '\n'
         '    #[cfg(target_os = "macos")]\n'
         '    #[strum(message = "Uninstall Lapce from PATH")]\n'
         '    #[strum(serialize = "uninstall_from_path")]\n'
         '    UninstallFromPATH,\n'
         '\n')
assert OLD_A in t and OLD_B in t, 'command.rs macos variants not found'
t = t.replace(OLD_A, '').replace(OLD_B, '')
open(p2, 'w').write(t)

# [cfg-cleanup-3] lapce-app/src/window_tab.rs: macos-only command arms (osascript)
p3 = 'lapce/lapce-app/src/window_tab.rs'
t = open(p3).read()
OLD_WT = ('            #[cfg(target_os = "macos")]\n'
          '            InstallToPATH => {\n'
          '                self.common.internal_command.send(\n'
          '                    InternalCommand::ExecuteProcess {\n'
          '                        program: String::from("osascript"),\n'
          '                        arguments: vec![String::from("-e"), format!(r#"do shell script "ln -sf \'{}\' /usr/local/bin/lapce" with administrator privileges"#, std::env::args().next().unwrap())],\n'
          '                    }\n'
          '                )\n'
          '            }\n'
          '            #[cfg(target_os = "macos")]\n'
          '            UninstallFromPATH => {\n'
          '                self.common.internal_command.send(\n'
          '                    InternalCommand::ExecuteProcess {\n'
          '                        program: String::from("osascript"),\n'
          '                        arguments: vec![String::from("-e"), String::from(r#"do shell script "rm /usr/local/bin/lapce" with administrator privileges"#)],\n'
          '                    }\n'
          '                )\n'
          '            }\n')
assert OLD_WT in t, 'window_tab.rs macos arms not found'
open(p3, 'w').write(t.replace(OLD_WT, ''))

# [cfg-cleanup-4] lapce-app/src/update.rs: desktop extract/restart impls
p4 = 'lapce/lapce-app/src/update.rs'
t = open(p4).read()
M1 = '#[cfg(target_os = "macos")]\npub fn extract(src: &Path, process_path: &Path) -> Result<PathBuf> {'
M2 = '#[cfg(all(target_os = "windows", feature = "portable"))]\npub fn cleanup() {'
i = t.find(M1); j = t.find(M2)
assert i != -1 and j != -1 and i < j, 'update.rs desktop extract/restart block not found'
open(p4, 'w').write(t[:i] + t[j:])

# [cfg-cleanup-5] floem/src/window_handle.rs: macos/windows muda show_context_menu fns
wh3 = 'floem/src/window_handle.rs'
t = open(wh3).read()
M1 = '    #[cfg(target_os = "macos")]\n    fn show_context_menu(&self, menu: muda::Menu, pos: Option<Point>) {'
M2 = '    #[cfg(any(target_os = "linux", target_os = "freebsd", target_os = "android"))]\n    fn show_context_menu(&self, menu: Menu, pos: Option<Point>) {'
i = t.find(M1); j = t.find(M2)
if i != -1 and j != -1 and i < j:
    open(wh3, 'w').write(t[:i] + t[j:])

# [cfg-cleanup-6] lapce-proxy/src/dispatch.rs: windows child_watcher branch
p6 = 'lapce/lapce-proxy/src/dispatch.rs'
t = open(p6).read()
OLD6 = ('                #[allow(unused)]\n'
        '                let mut child_id = None;\n'
        '\n'
        '                #[cfg(target_os = "windows")]\n'
        '                {\n'
        '                    child_id = terminal.pty.child_watcher().pid().map(|x| x.get());\n'
        '                }\n'
        '                #[cfg(not(target_os = "windows"))]\n'
        '                {\n'
        '                    child_id = Some(terminal.pty.child().id());\n'
        '                }\n')
NEW6 = '                let child_id = Some(terminal.pty.child().id());\n'
assert OLD6 in t, 'dispatch.rs windows child_id block not found'
open(p6, 'w').write(t.replace(OLD6, NEW6))

# [cfg-cleanup-7] lapce-proxy/src/plugin/lsp.rs: windows CommandExt
p7 = 'lapce/lapce-proxy/src/plugin/lsp.rs'
t = open(p7).read()
OLD7A = '#[cfg(target_os = "windows")]\nuse std::os::windows::process::CommandExt;\n'
OLD7B = '        #[cfg(target_os = "windows")]\n        let process = process.creation_flags(0x08000000);\n'
assert OLD7A in t and OLD7B in t, 'lsp.rs windows cfg not found'
open(p7, 'w').write(t.replace(OLD7A, '').replace(OLD7B, ''))

# [cfg-cleanup-8] lapce-proxy/src/plugin/dap.rs: windows creation_flags
p8 = 'lapce/lapce-proxy/src/plugin/dap.rs'
t = open(p8).read()
OLD8 = ('        // CREATE_NO_WINDOW\n'
        '        // (https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags)\n'
        '        // TODO: We set this because\n'
        '        #[cfg(target_os = "windows")]\n'
        '        std::os::windows::process::CommandExt::creation_flags(\n'
        '            &mut process,\n'
        '            0x08000000,\n'
        '        );\n')
assert OLD8 in t, 'dap.rs windows creation_flags not found'
open(p8, 'w').write(t.replace(OLD8, ''))

# [cfg-cleanup-9] lapce-proxy/src/plugin/wasi.rs: linux ldd volt_libc probe
p9 = 'lapce/lapce-proxy/src/plugin/wasi.rs'
t = open(p9).read()
OLD9 = ('    #[cfg(target_os = "linux")]\n'
        '    let volt_libc = {\n'
        '        match std::process::Command::new("ldd").arg("--version").output() {\n'
        '            Ok(cmd) => {\n'
        '                if String::from_utf8_lossy(&cmd.stdout)\n'
        '                    .to_lowercase()\n'
        '                    .split_terminator(\'\\n\')\n'
        '                    .next()\n'
        '                    .unwrap_or("")\n'
        '                    .contains("musl")\n'
        '                {\n'
        '                    "musl"\n'
        '                } else {\n'
        '                    "glibc"\n'
        '                }\n'
        '            }\n'
        '            _ => "glibc",\n'
        '        }\n'
        '    };\n'
        '\n'
        '    #[cfg(not(target_os = "linux"))]\n'
        '    let volt_libc = "";\n')
NEW9 = '    let volt_libc = "";\n'
assert OLD9 in t, 'wasi.rs linux volt_libc block not found'
open(p9, 'w').write(t.replace(OLD9, NEW9))

print('=== patched lapce-app/core (keyboard, file_action, no-respawn, Directory, IME no-op, update stub, gpu adapter limits, touch pointer pos, android context menu, resume surface reinit, cfg-cleanup 1-9) ===')

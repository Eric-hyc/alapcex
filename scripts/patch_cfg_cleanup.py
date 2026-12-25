#!/usr/bin/env python3
"""Android-only cfg cleanup (floem + winit) + touch tweaks.

Runs after patch_lapce.py / patch_lapce_app.py (sees their edits, e.g.
window_handle.rs linux/freebsd cfgs already include android).
Each deletion is logged in /workspace/change.txt.
"""


def rep(path, old, new, must=True):
    t = open(path).read()
    if old not in t:
        if must:
            raise AssertionError(f'{path}: pattern not found: {old[:80]!r}')
        return
    open(path, 'w').write(t.replace(old, new, 1))


def cut(path, start, end, must=True):
    t = open(path).read()
    i = t.find(start)
    j = t.find(end)
    if i == -1 or j == -1 or i >= j:
        if must:
            raise AssertionError(f'{path}: cut markers not found: {start[:60]!r} .. {end[:60]!r}')
        return
    open(path, 'w').write(t[:i] + t[j:])


# [cfg-cleanup-10] floem/src/lib.rs: macos-only app_delegate module
rep('floem/src/lib.rs', '#[cfg(target_os = "macos")]\nmod app_delegate;\n', '')

# [cfg-cleanup-11] floem/src/app.rs: macos app_delegate call, muda menu event handler, exit_on_close
rep('floem/src/app.rs',
    '        #[cfg(target_os = "macos")]\n        crate::app_delegate::set_app_delegate();\n\n',
    '')
rep('floem/src/app.rs',
    '        #[cfg(any(target_os = "windows", target_os = "macos"))]\n'
    '        muda::MenuEvent::set_event_handler(Some(move |event: muda::MenuEvent| {\n'
    '            add_app_update_event(AppUpdateEvent::MenuAction {\n'
    '                action_id: event.id.0,\n'
    '            });\n'
    '        }));\n\n',
    '')
rep('floem/src/app.rs',
    'exit_on_close: !cfg!(target_os = "macos"),',
    'exit_on_close: true,')

# [cfg-cleanup-12] floem/src/app_handle.rs: windows shadow block + 3 macos window-config blocks
rep('floem/src/app_handle.rs',
    '        #[cfg(target_os = "windows")]\n'
    '        {\n'
    '            use winit::platform::windows::WindowAttributesExtWindows;\n'
    '            window_attributes = window_attributes.with_undecorated_shadow(undecorated_shadow);\n'
    '        }\n\n',
    '')
cut('floem/src/app_handle.rs',
    '        #[cfg(target_os = "macos")]\n        if !show_titlebar {',
    '        let Ok(window) = event_loop.create_window(window_attributes) else {')
rep('floem/src/app_handle.rs',
    '        #[cfg(not(target_os = "macos"))]\n        if !show_titlebar {',
    '        if !show_titlebar {')

# [cfg-cleanup-13] floem/src/views/scroll.rs: macOS default for rounded scrollbars
rep('floem/src/views/scroll.rs',
    'pub Rounded: bool {} = cfg!(target_os = "macos")',
    'pub Rounded: bool {} = false')

# [cfg-cleanup-14] floem/src/window.rs: font_embolden macos default + macos-only impls
rep('floem/src/window.rs',
    'font_embolden: if cfg!(target_os = "macos") { 0.2 } else { 0. },',
    'font_embolden: 0.,')
rep('floem/src/window.rs',
    '        #[cfg(target_os = "macos")]\n'
    '        if let Some(existing_config) = self.mac_os_config {\n'
    '            self.mac_os_config = Some(f(existing_config))\n'
    '        } else {\n'
    '            let new_config = f(MacOSWindowConfig::default());\n'
    '            self.mac_os_config = Some(new_config);\n'
    '        }\n',
    '')
rep('floem/src/window.rs',
    '#[cfg(target_os = "macos")]\n'
    'impl From<MacOsOptionAsAlt> for winit::platform::macos::OptionAsAlt {\n'
    '    fn from(opts: MacOsOptionAsAlt) -> winit::platform::macos::OptionAsAlt {\n'
    '        match opts {\n'
    '            MacOsOptionAsAlt::OnlyLeft => winit::platform::macos::OptionAsAlt::OnlyLeft,\n'
    '            MacOsOptionAsAlt::OnlyRight => winit::platform::macos::OptionAsAlt::OnlyRight,\n'
    '            MacOsOptionAsAlt::Both => winit::platform::macos::OptionAsAlt::Both,\n'
    '            MacOsOptionAsAlt::None => winit::platform::macos::OptionAsAlt::None,\n'
    '        }\n'
    '    }\n'
    '}\n',
    '')

# [cfg-cleanup-15] floem/src/menu.rs: windows/macos muda menu builders
cut('floem/src/menu.rs',
    '    #[cfg(any(target_os = "windows", target_os = "macos"))]\n    pub(crate) fn platform_menu',
    '}\n\npub struct MenuItem {')

# [cfg-cleanup-16] floem/src/views/text_input.rs: macos keybinding/motion branches
rep('floem/src/views/text_input.rs',
    '        #[cfg(target_os = "macos")]\n'
    '        match (event.modifiers, ch.as_str()) {\n'
    '            (Modifiers::META, "a") => Self::SelectAll,\n'
    '            (Modifiers::META, "c") => Self::Copy,\n'
    '            (Modifiers::META, "x") => Self::Cut,\n'
    '            (Modifiers::META, "v") => Self::Paste,\n'
    '            _ => Self::None,\n'
    '        }\n'
    '        #[cfg(not(target_os = "macos"))]\n'
    '        match (event.modifiers, ch.as_str()) {',
    '        match (event.modifiers, ch.as_str()) {')
rep('floem/src/views/text_input.rs',
    'fn get_word_based_motion(event: &KeyEvent) -> Option<Movement> {\n'
    '    #[cfg(not(target_os = "macos"))]\n'
    '    return event\n'
    '        .modifiers\n'
    '        .contains(Modifiers::CONTROL)\n'
    '        .then_some(Movement::Word);\n'
    '\n'
    '    #[cfg(target_os = "macos")]\n'
    '    return event\n'
    '        .modifiers\n'
    '        .contains(Modifiers::ALT)\n'
    '        .then_some(Movement::Word)\n'
    '        .or(event\n'
    '            .modifiers\n'
    '            .contains(Modifiers::META)\n'
    '            .then_some(Movement::Line));\n'
    '}',
    'fn get_word_based_motion(event: &KeyEvent) -> Option<Movement> {\n'
    '    event\n'
    '        .modifiers\n'
    '        .contains(Modifiers::CONTROL)\n'
    '        .then_some(Movement::Word)\n'
    '}')

# [cfg-cleanup-17] floem/src/context.rs: macos popout_menu on pointer-down
rep('floem/src/context.rs',
    '                            #[cfg(target_os = "macos")]\n'
    '                            if let Some((ep, pec)) = popout_menu() {\n'
    '                                return (ep, pec);\n'
    '                            };\n\n',
    '')
rep('floem/src/context.rs',
    '                        #[cfg(not(target_os = "macos"))]\n                        if on_view {',
    '                        if on_view {')

# [cfg-cleanup-18] floem/src/views/editor/visual_line.rs: windows test font
rep('floem/src/views/editor/visual_line.rs',
    '                #[cfg(not(target_os = "windows"))]\n'
    '                font_family: vec![FamilyOwned::SansSerif],\n'
    '                #[cfg(target_os = "windows")]\n'
    '                font_family: vec![FamilyOwned::Name("Arial".to_string())],\n',
    '                font_family: vec![FamilyOwned::SansSerif],\n')

# [cfg-cleanup-19] floem/src/views/editor/view.rs: macos ALT-clear
rep('floem/src/views/editor/view.rs',
    '                #[cfg(target_os = "macos")]\n                mods.set(Modifiers::ALT, false);\n',
    '')

# [cfg-cleanup-20] floem/src/window_handle.rs: windows/macos muda branch in ShowContextMenu
rep('floem/src/window_handle.rs',
    '                        #[cfg(any(target_os = "windows", target_os = "macos"))]\n'
    '                        {\n'
    '                            let platform_menu = menu.platform_menu();\n'
    '                            self.show_context_menu(platform_menu, pos);\n'
    '                        }\n'
    '                        #[cfg(any(target_os = "linux", target_os = "freebsd", target_os = "android"))]\n'
    '                        self.show_context_menu(menu, pos);',
    '                        self.show_context_menu(menu, pos);')

# [cfg-cleanup-21] floem/renderer/src/text/layout.rs: macos/windows default font family
rep('floem/renderer/src/text/layout.rs',
    '    #[cfg(target_os = "macos")]\n'
    '    font_system.db_mut().set_sans_serif_family("Helvetica Neue");\n'
    '    #[cfg(target_os = "windows")]\n'
    '    font_system.db_mut().set_sans_serif_family("Segoe UI");\n'
    '    #[cfg(not(any(target_os = "macos", target_os = "windows")))]\n'
    '    font_system.db_mut().set_sans_serif_family("Noto Sans");\n',
    '    font_system.db_mut().set_sans_serif_family("Noto Sans");\n')

# [cfg-cleanup-22] floem/renderer/src/swash.rs: macos hinting flag
rep('floem/renderer/src/swash.rs',
    'const IS_MACOS: bool = cfg!(target_os = "macos");',
    'const IS_MACOS: bool = false;')

# [cfg-cleanup-23] floem/src/keyboard.rs: winit modifier supplement re-export (not available on android)
rep('floem/src/keyboard.rs',
    '#[cfg(not(any(target_arch = "wasm32", target_os = "ios", target_os = "android")))]\n'
    'pub use winit::platform::modifier_supplement::KeyEventExtModifierSupplement;\n',
    '')

# [cfg-cleanup-24] floem/src/window_id.rs: macos-only document-edited + repaint workaround
rep('floem/src/window_id.rs',
    '    #[allow(unused_variables)] // edited unused on non-mac builds\n'
    '    fn set_document_edited(&self, edited: bool) {\n'
    '        #[cfg(target_os = "macos")]\n'
    '        self.add_window_update(WindowUpdate::DocumentEdited(edited))\n'
    '    }',
    '    fn set_document_edited(&self, _edited: bool) {}')
rep('floem/src/window_id.rs',
    '    #[cfg(target_os = "macos")]\n'
    '    #[allow(dead_code)]\n'
    '    fn is_document_edited(&self) -> bool {\n'
    '        use winit::platform::macos::WindowExtMacOS;\n'
    '        with_window(self, |window| window.is_document_edited()).unwrap_or(false)\n'
    '    }\n'
    '\n'
    '    #[cfg(not(target_os = "macos"))]\n'
    '    #[allow(dead_code)]\n'
    '    fn is_document_edited(&self) -> bool {\n'
    '        false\n'
    '    }',
    '    #[allow(dead_code)]\n'
    '    fn is_document_edited(&self) -> bool {\n'
    '        false\n'
    '    }')
rep('floem/src/window_id.rs',
    '                #[allow(unused_variables)] // non mac - edited is unused\n'
    '                WindowUpdate::DocumentEdited(edited) => {\n'
    '                    #[cfg(target_os = "macos")]\n'
    '                    with_window(id, |window| {\n'
    '                        use winit::platform::macos::WindowExtMacOS;\n'
    '                        window.set_document_edited(edited);\n'
    '                    });\n'
    '                }',
    '                WindowUpdate::DocumentEdited(_edited) => {}')
rep('floem/src/window_id.rs',
    '#[allow(unused_variables)] // non mac builds see `window` as unused\n'
    'fn maybe_yield_with_repaint(window: &Arc<dyn Window>) {\n'
    '    #[cfg(target_os = "macos")]\n'
    '    {\n'
    '        window.request_redraw();\n'
    '        let main = Some("main") != std::thread::current().name();\n'
    '        if !main {\n'
    '            // attempt to get out of the way of the main thread\n'
    '            std::thread::yield_now();\n'
    '        }\n'
    '    }\n'
    '}',
    'fn maybe_yield_with_repaint(_window: &Arc<dyn Window>) {}')

# ===========================================================================
# winit cfg cleanup
# ===========================================================================

# [cfg-cleanup-25] winit/winit/src/platform_impl/mod.rs: only android platform impl
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(macos_platform)]\npub(crate) use winit_appkit as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(any(x11_platform, wayland_platform))]\nmod linux;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(orbital_platform)]\npub(crate) use winit_orbital as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(ios_platform)]\npub(crate) use winit_uikit as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(web_platform)]\npub(crate) use winit_web as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(windows_platform)]\npub(crate) use winit_win32 as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(any(x11_platform, wayland_platform))]\nuse self::linux as platform;\n', '')
rep('winit/winit/src/platform_impl/mod.rs',
    '#[cfg(all(\n'
    '    not(ios_platform),\n'
    '    not(windows_platform),\n'
    '    not(macos_platform),\n'
    '    not(android_platform),\n'
    '    not(x11_platform),\n'
    '    not(wayland_platform),\n'
    '    not(web_platform),\n'
    '    not(orbital_platform),\n'
    '))]\n'
    'compile_error!("The platform you\'re compiling for is not supported by winit");\n',
    '')

# [cfg-cleanup-26] winit/winit/src/platform/mod.rs: drop non-android platform re-exports
for line in (
    '#[cfg(macos_platform)]\npub use winit_appkit as macos;\n',
    '#[cfg(orbital_platform)]\npub use winit_orbital as orbital;\n',
    '#[cfg(ios_platform)]\npub use winit_uikit as ios;\n',
    '#[cfg(wayland_platform)]\npub use winit_wayland as wayland;\n',
    '#[cfg(web_platform)]\npub use winit_web as web;\n',
    '#[cfg(windows_platform)]\npub use winit_win32 as windows;\n',
    '#[cfg(x11_platform)]\npub use winit_x11 as x11;\n',
):
    rep('winit/winit/src/platform/mod.rs', line, '')

# [cfg-cleanup-27] winit/winit/build.rs: only keep android_platform alias
rep('winit/winit/build.rs',
    '        // Systems.\n'
    '        android_platform: { target_os = "android" },\n'
    '        web_platform: { all(target_family = "wasm", target_os = "unknown") },\n'
    '        macos_platform: { target_os = "macos" },\n'
    '        ios_platform: { all(target_vendor = "apple", not(target_os = "macos")) },\n'
    '        windows_platform: { target_os = "windows" },\n'
    '        free_unix: { all(unix, not(target_vendor = "apple"), not(android_platform), not(target_os = "emscripten")) },\n'
    '        redox: { target_os = "redox" },\n'
    '\n'
    '        // Native displays.\n'
    '        x11_platform: { all(feature = "x11", free_unix, not(redox)) },\n'
    '        wayland_platform: { all(feature = "wayland", free_unix, not(redox)) },\n'
    '        orbital_platform: { redox },\n',
    '        // Systems (Android-only fork).\n'
    '        android_platform: { target_os = "android" },\n')

# ===========================================================================
# lapce-proxy terminal.rs PTY token constants (undefined on android -> the match
# arms degraded into variable bindings)
# ===========================================================================

# [cfg-cleanup-28] terminal.rs PTY token constants
rep('lapce/lapce-proxy/src/terminal.rs',
    '#[cfg(any(target_os = "linux", target_os = "macos"))]\n'
    'const PTY_READ_WRITE_TOKEN: usize = 0;\n'
    '#[cfg(any(target_os = "linux", target_os = "macos"))]\n'
    'const PTY_CHILD_EVENT_TOKEN: usize = 1;\n'
    '\n'
    '#[cfg(target_os = "windows")]\n'
    'const PTY_READ_WRITE_TOKEN: usize = 2;\n'
    '#[cfg(target_os = "windows")]\n'
    'const PTY_CHILD_EVENT_TOKEN: usize = 1;\n',
    '#[cfg(any(target_os = "linux", target_os = "macos", target_os = "android"))]\n'
    'const PTY_READ_WRITE_TOKEN: usize = 0;\n'
    '#[cfg(any(target_os = "linux", target_os = "macos", target_os = "android"))]\n'
    'const PTY_CHILD_EVENT_TOKEN: usize = 1;\n')

# [cfg-cleanup-29] terminal.rs: macos locale fn + call; EIO check also on android
rep('lapce/lapce-proxy/src/terminal.rs',
    '        #[cfg(target_os = "macos")]\n        set_locale_environment();\n\n',
    '')
rep('lapce/lapce-proxy/src/terminal.rs',
    '#[cfg(target_os = "macos")]\n'
    'fn set_locale_environment() {\n'
    '    let locale = locale_config::Locale::global_default()\n'
    '        .to_string()\n'
    '        .replace(\'-\', "_");\n'
    '    unsafe {\n'
    '        std::env::set_var("LC_ALL", locale + ".UTF-8");\n'
    '    }\n'
    '}\n',
    '')
rep('lapce/lapce-proxy/src/terminal.rs',
    '                                #[cfg(target_os = "linux")]\n'
    '                                if err.raw_os_error() == Some(libc::EIO) {',
    '                                #[cfg(any(target_os = "linux", target_os = "android"))]\n'
    '                                if err.raw_os_error() == Some(libc::EIO) {')

# ===========================================================================
# touch-as-mouse tweaks
# ===========================================================================

# [cfg-cleanup-30] winit-android: do NOT send PointerLeft on ACTION_UP.
# Touch has no hover; sending PointerLeft right after PointerButton(Released)
# closed hover-opened submenus immediately (and cleared hover state on every tap).
# Keep PointerLeft for ACTION_CANCEL only.
rep('winit/winit-android/src/event_loop.rs',
    '                            let event = event::WindowEvent::PointerLeft {\n'
    '                                device_id,\n'
    '                                primary,\n'
    '                                position: Some(position),\n'
    '                                kind: match tool_type {\n'
    '                                    android_activity::input::ToolType::Finger => {\n'
    '                                        event::PointerKind::Touch(finger_id)\n'
    '                                    },\n'
    '                                    // TODO mouse events\n'
    '                                    android_activity::input::ToolType::Mouse => continue,\n'
    '                                    _ => event::PointerKind::Unknown,\n'
    '                                },\n'
    '                            };\n'
    '                            app.window_event(&self.window_target, GLOBAL_WINDOW, event);\n'
    '                        },',
    '                            if let MotionAction::Cancel = action {\n'
    '                                let event = event::WindowEvent::PointerLeft {\n'
    '                                    device_id,\n'
    '                                    primary,\n'
    '                                    position: Some(position),\n'
    '                                    kind: match tool_type {\n'
    '                                        android_activity::input::ToolType::Finger => {\n'
    '                                            event::PointerKind::Touch(finger_id)\n'
    '                                        },\n'
    '                                        // TODO mouse events\n'
    '                                        android_activity::input::ToolType::Mouse => continue,\n'
    '                                        _ => event::PointerKind::Unknown,\n'
    '                                    },\n'
    '                                };\n'
    '                                app.window_event(&self.window_target, GLOBAL_WINDOW, event);\n'
    '                            }\n'
    '                        },')

# [cfg-cleanup-31] floem context_menu_view: tapping a submenu parent opens the submenu
rep('floem/src/window_handle.rs',
    '                        .on_event_stop(EventListener::PointerDown, move |_| {\n'
    '                            context_menu.update(|context_menu| {\n'
    '                                if let Some((_, _, had_pointer_down)) = context_menu.as_mut() {\n'
    '                                    *had_pointer_down = true;\n'
    '                                }\n'
    '                            });\n'
    '                        })',
    '                        .on_event_stop(EventListener::PointerDown, move |_| {\n'
    '                            if has_submenu {\n'
    '                                show_submenu.set(true);\n'
    '                            }\n'
    '                            context_menu.update(|context_menu| {\n'
    '                                if let Some((_, _, had_pointer_down)) = context_menu.as_mut() {\n'
    '                                    *had_pointer_down = true;\n'
    '                                }\n'
    '                            });\n'
    '                        })')

print('=== cfg cleanup done: cfg-cleanup-10..31 (floem + winit + terminal.rs + touch) ===')

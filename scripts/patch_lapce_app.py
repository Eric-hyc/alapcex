#!/usr/bin/env python3
"""Android adaptation for lapce-app + floem action exports.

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
print('=== patched lapce-app (keyboard renames, file_action, no-respawn, update stub) ===')
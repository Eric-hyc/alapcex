//! Lapce Android Entry Point
//! cdylib glue between Android NativeActivity and the real Lapce UI.
//!
//! Android's NativeActivity calls `android_main`; we hand the `AndroidApp`
//! to floem (winit android backend) and then start Lapce's own main loop.
//! Lapce's proxy runs in-process here (`LapceWorkspaceType::Local` uses a
//! thread-based Dispatcher, no separate binary), which is what makes this
//! work on Android.

#[cfg(target_os = "android")]
use floem::android::AndroidApp;

#[cfg(target_os = "android")]
#[no_mangle]
fn android_main(app: AndroidApp) {
    // The `directories` crate (used by lapce-core's Directory) has no Android
    // backend and returns None, which made LapceDb::new() abort with
    // "can't get config directory". Point it at the app's own storage.
    // Note: LAPCE_HOME must be set before lapce_app::app::launch().
    if let Some(data_dir) = app.internal_data_path() {
        let data_dir = data_dir.to_string_lossy().into_owned();
        std::env::set_var("LAPCE_HOME", &data_dir);
        std::env::set_var("HOME", &data_dir);
    }

    floem::android::set_android_app(app);
    lapce_app::app::launch();
}

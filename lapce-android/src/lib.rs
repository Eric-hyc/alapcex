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
    floem::android::set_android_app(app);
    lapce_app::app::launch();
}

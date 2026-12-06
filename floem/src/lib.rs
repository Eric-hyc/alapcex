pub mod action;
pub mod animate;
mod app;
#[cfg(target_os = "macos")]
mod app_delegate;
mod app_handle;
pub(crate) mod app_state;
#[cfg(feature = "vello")]
mod border_path_iter;
mod clipboard;
pub mod context;
pub mod dropped_file;
pub mod easing;
pub mod event;
pub mod ext_event;
pub mod file;
#[cfg(any(feature = "rfd-async-std", feature = "rfd-tokio"))]
pub mod file_action;
pub(crate) mod id;
mod inspector;
pub mod keyboard;
pub mod menu;
mod nav;
pub mod pointer;
mod profiler;
mod renderer;
pub mod responsive;
mod screen_layout;
pub mod style;
pub(crate) mod theme;
pub mod touchpad;
pub mod unit;
mod update;
pub(crate) mod view;
pub(crate) mod view_state;
pub(crate) mod view_storage;
pub mod view_tuple;
pub mod views;
pub mod window;
mod window_handle;
mod window_id;
mod window_tracking;

// Android startup glue (AndroidApp bridge + set/take).
#[cfg(target_os = "android")]
pub mod android;

pub use app::{launch, quit_app, AppConfig, AppEvent, Application};
pub use app_state::AppState;
pub use clipboard::{Clipboard, ClipboardError};
pub use floem_reactive as reactive;
pub use floem_renderer::gpu_resources::GpuResources;
pub use floem_renderer::text;
pub use floem_renderer::Renderer;
pub use floem_renderer::Svg as RendererSvg;
pub use id::ViewId;
pub use peniko;
pub use peniko::kurbo;
pub use screen_layout::ScreenLayout;
pub use taffy;
pub use view::{recursively_layout_view, AnyView, IntoView, View};
pub use window::{close_window, new_window};
pub use window_id::{Urgency, WindowIdExt};

pub mod prelude {
    pub use crate::unit::{DurationUnitExt, UnitExt};
    pub use crate::view_tuple::ViewTuple;
    pub use crate::views::*;
    pub use crate::Renderer;
    pub use crate::{IntoView, View};
    pub use floem_reactive::{
        create_rw_signal, create_signal, RwSignal, SignalGet, SignalTrack, SignalUpdate, SignalWith,
    };
    pub use peniko::color::palette;
    pub use peniko::Color;
}

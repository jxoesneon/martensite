//! Core memory arena, widget traits, and scene graph for Martensite.
//!
//! # Examples
//!
//! Building a small scene graph from hot/cold nodes and traversing it:
//!
//! ```
//! use martensite_core::{ColdNode, DummyWidget, HotNode, WidgetArena};
//!
//! let mut arena = WidgetArena::new();
//! let parent = arena.insert_with_widget(HotNode::default(), Box::new(DummyWidget));
//! let child = arena.insert_with_widget(HotNode::default(), Box::new(DummyWidget));
//! arena.append_child(parent, child).unwrap();
//!
//! assert_eq!(arena.len(), 2);
//! assert!(arena.is_alive(parent));
//! assert_eq!(arena.children(parent).count(), 1);
//! ```
#![forbid(unsafe_code)]
#![deny(missing_docs)]
#![cfg_attr(not(doc), allow(rustdoc::broken_intra_doc_links))]

/// Generational slot-map arena for widget storage.
pub mod arena;
/// Frame synchronization fences for double-buffered rendering.
pub mod fence;
/// Opaque, niche-optimized widget identifier type.
pub mod id;
/// Ambient layout direction and locale published to widgets during
/// layout, paint, and event passes.
pub mod intl;
/// Shared skeleton/shimmer painter for loading placeholders —
/// the single paint path behind `Widget::is_loading`/
/// `Widget::paint_loading` and the facade `Skeleton` widget.
pub mod loading;
/// Hot and cold node representations for cache-friendly scene graph storage.
pub mod node;
/// In-window overlay (popup) layer: z-ordered popups painted above
/// content, with anchor placement, viewport clamping, and
/// outside-click/`Escape` dismissal.
pub mod overlay;
/// The [`PaintList`] command stream vocabulary produced by
/// the widget paint pass and consumed by render backends.
pub mod paint;
pub mod shape;
/// Arena state snapshots and fingerprints for time-travel debugging.
#[cfg(feature = "devtools-timemachine")]
pub mod snapshot;
/// Widget trait and rendering/layout/event context types.
pub mod widget;

pub use arena::{ArenaError, BreadthFirstIter, Children, DepthFirstIter, SubtreeIter, WidgetArena};
pub use fence::{FrameFence, FrameGuard, DEFAULT_LEASE_TIMEOUT};
pub use id::{SurfaceId, WidgetId};
pub use intl::{LayoutDirection, Locale};
pub use martensite_theme::{Theme, ThemeToken, TokenKey};
pub use node::{ColdNode, HotNode, InlineTextCache, NodeFlags, Rect};
pub use overlay::{OverlayAnchor, OverlayEntry, OverlayLayer};
pub use paint::{
    FontResource, FontWeight, GlyphInstance, GlyphRun, GradientStop, GradientStops, ImageData,
    PaintCommand, PaintList, PaintSegment, PathBuilder, TextStyle,
};
#[cfg(feature = "devtools-timemachine")]
pub use snapshot::{ArenaRestoreError, ArenaState, TimemachineState};
pub use widget::{
    A11yEmittedNode, AccessibilityContext, DropPayload, DummyWidget, EventContext, EventResponse,
    LayoutConstraints, LayoutContext, OverlayA11yRef, PaintContext, PointerButton, RenderMinimum,
    SemanticAction, UnderflowPolicy, Widget, WidgetEvent,
};

#[cfg(test)]
mod tests;

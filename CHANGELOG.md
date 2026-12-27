# Changelog

All notable changes to Martensite are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.23.0] - 2026-12-27

### Added — Runner Accessibility, DnD Ledger, Converged Drops & Pinch Routing

- **AccessKit adapter in the canonical runner** — `martensite::runner`
  now wires the platform `accesskit_winit` adapter: the window is
  created invisible, the initial tree is staged before reveal, AT
  action requests are queued and dispatched through `decode_action` +
  `dispatch_a11y_action`, and tree updates are emitted at most 10 Hz
  (forced immediately on action dispatch or focus change). Queued AT
  actions wake the event loop, so `ControlFlow::Wait` applies them
  promptly. The adapter is one-shot with the window and survives GPU
  suspend/resume. Runner-hosted applications are now exposed to
  assistive technology.

- **`EventKind::Dnd` ledger records** — `EventRouter::dispatch_drop_event`
  and `dispatch_drop_payload` record drag hover, drop, leave, and
  payload deliveries in the devtools event ledger (hit paths,
  positions, `Handled`/`BubbledTo`/`Ignored` dispositions, and
  `HitRejection` on misses) behind the `devtools` feature, matching the
  pointer/scroll/keyboard paths.

- **Converged drop delivery** — `martensite_dnd::DropSink` (implemented
  for `WidgetArena` and `FnMut(WidgetId, &WidgetEvent) -> EventResponse`,
  plus a no-op `NoSink`), `DropBridge::handle_with(input, sink)`,
  `DropBridge::deliver_payload(payload, sink)`, and
  `DropBridge::pending_drop_target()`. The bridge now delivers
  `WidgetEvent::{DropHover, DropHoverLeave, Dropped}` to registered
  targets during negotiation, so widgets see the same event API whether
  the target came from arena hit-testing or registry negotiation.
  `DropBridge::handle` keeps its existing semantics (no delivery).

- **`WidgetEvent::Pinch` & hover-routed touchpad magnification** —
  `WidgetEvent` gains a `Pinch { position, delta }` variant for
  two-finger touchpad magnification (`winit::event::WindowEvent::PinchGesture`
  on macOS, iOS, and Wayland), and `EventRouter::dispatch_pinch_event`
  routes it at the tracked pointer position using the same overlay-first,
  hover-targeted delivery path as scroll events.

- **`ContextMenu` trigger gating & headless activation seam** —
  `ContextMenu::set_enabled` lets hosts disable secondary-click and
  programmatic (`open`/`open_at`) triggers in place without unwrapping
  the child widget, and `ContextMenu::activate_for_test` drives a
  root-row activation through `MenuState` so callers can unit-test
  activation drains without a full `WidgetArena`.

- **`martensite_window::surface_to_layout_scale`** — Per-axis factor
  mapping raw surface pixels onto the clamped layout extent when the
  surface was clamped to `max_texture_dimension_2d` (identity otherwise).

- **`WebA11yBridge::set_css_scale`** — Layout-pixels→CSS-pixels factor
  applied to mirror geometry, so the web a11y DOM positions correctly
  at `devicePixelRatio != 1` and under surface clamping. The catalog
  syncs it every frame.

### Changed — Wayland D-Bus Stack & Supply-Chain Refresh

- **Wayland shell `zbus` 6 migration & dependency refresh** — Migrated
  `martensite-shell`'s `StatusNotifierItem` Wayland tray backend from
  frozen `zbus` 5 (`RUSTSEC-2026-0370`, `RUSTSEC-2026-0371`,
  `RUSTSEC-2026-0372`) to `zbus` 6, refreshed workspace dependencies
  (`wasmtime` 48, `ed25519-dalek` 3, `accesskit` 0.25 / consumer 0.39) to
  maintain a zero-advisory supply chain under `cargo-audit` and
  `cargo-deny`, and updated `cargo-vet` exemptions accordingly.

### Fixed — Clamped-Surface Input, DnD Edge Cases, MCP & Rust 1.101 Lints

- **Pointer/drop offset under surface clamping** — When an adapter caps
  `max_texture_dimension_2d` below the canvas/window size, the arena
  lays out at the clamped extent while pointer and drag positions
  arrive in raw surface pixels, so hits were offset. The catalog and
  the native runner now scale positions by `surface_to_layout_scale`.
- **Web a11y mirror mispositioned** — Node bounds were written
  verbatim as CSS pixels, wrong at `devicePixelRatio != 1` and under
  clamping; the mirror is now canvas-relative and scaled via
  `set_css_scale`.
- **Browser gate coverage** — A new `web_clamped_surface_pointer_gate`
  test loads the catalog with `?clamp_limit=1024` on the oversize
  canvas and asserts a click reaches the widget under it and that the
  a11y mirror rect contains the click point. The override is a
  test-only hook compiled in by the catalog's `clamp-override-test`
  cargo feature — off by default and not shipped in the deployed
  bundle, so the URL parameter is inert there.
- **Positionless drag enter & pending drop cleanup** — `DropBridge` no
  longer hit-tests a stale `(0, 0)` origin on a positionless enter,
  rejects drops when no pointer position was ever reported, and clears
  any pending drop target on `DragLeft`.
- **MCP pagination `next_offset` serialization** — Removed
  `skip_serializing_if = "Option::is_none"` from
  `martensite_mcp::Pagination::next_offset` so exhausted pages serialize
  an explicit `"next_offset": null`, matching the generated JSON Schema's
  required properties for strict MCP clients.
- **4K120 hardware decode conformance diagnostics** — Clarified the
  three strict-inequality (`<`) failure messages in
  `martensite-media-test`'s `gate_4k120::report` (`is not less than`
  instead of `exceeds` for frame-drop rate, combined loss, and CPU
  utilization) so boundary failures accurately reflect the `< 0.1%` /
  `< 1.0%` predicates (#1, thanks @YichiZhang0613).
- **Morph viewer ambient idle cycling** — Advancing past the current
  hero icon when the random idle pick lands on it prevents invisible
  self-morphs and removes the process-seeded flake in the all-features
  `idle_morphs_when_no_selection` test.
- **Exact winit pre-release pin** — The workspace, examples, and
  user-facing setup guidance now require `winit = "=0.31.0-beta.3"`.
  Cargo otherwise treats the bare pre-release requirement as a range and
  lockfile-less downstream or semver-baseline builds can resolve the
  incompatible `0.31.0-beta.5` API, breaking the vendored AccessKit
  adapter and the winit-backed DnD/window code before compilation.
- **Lockfile-pinned semver baselines** — The semver CI matrix now exports
  the prior release tag and generates both rustdoc arms with each tree's
  committed `Cargo.lock` before invoking `cargo-semver-checks`, instead of
  letting its placeholder project re-resolve transitive dependencies. This
  keeps API comparison aligned with the dependency versions actually tested
  and published when a pre-release dependency itself introduces breaking
  changes.
- **Rust 1.101 `clippy` & `rustdoc` compliance** — Resolved new Rust
  1.101 `clippy` lints (`field_reassign_with_default`,
  `needless_range_loop`, `needless_bool`) and intra-doc link warnings
  under `RUSTDOCFLAGS="-D warnings"` across workspace crates.

**MSRV:** 1.89.0

## [0.22.0] - 2026-10-10

### Added — Canonical Runner & Widget Drop Delivery

- **`martensite::runner` — canonical native app runner** — Composes the
  winit `ApplicationHandler` → `GpuContext` + `SurfaceWrapper` +
  `RenderOrchestrator` → `WidgetArena` + `EventRouter` pipeline behind
  `RunnerConfig` (native-only), so applications provide a root widget
  instead of re-implementing ~500 lines of event-loop plumbing.
  Includes custom GPU factory and instance-descriptor hooks, per-frame
  drains, a startup callback, accepted-drop actions, and a
  `LaunchError` distinguishing GPU-init failure from window/event-loop
  failure. `examples/runner_smoke` is the in-tree reference consumer.

- **Widget drop delivery** — `WidgetEvent` gains `DropHover`,
  `DropHoverLeave`, and `Dropped` carrying a `DropPayload` (files,
  URIs, text, bytes); `EventRouter` gains `dispatch_drop_event` and
  `dispatch_drop_payload` with hover hit-testing, target transitions,
  per-window drag state, and root-widget fallback for positionless
  drops. Drop dispatch does not yet record `EventKind::Dnd` ledger
  events; the devtools ledger variant exists but has no producer. Also:
  facade `vello` feature passthrough and a shared `event::key_name`
  helper.

- **`Widget::is_orphaned`** — A default `false` trait method that lets a
  popup's content report a defunct controller. Overlays sweep orphaned
  entries on the next layout pass instead of leaving them painted and
  hit-testable. Ordinary widgets never report orphaned.

- **Tool palette multi-click seam** — A press with a click count of two
  or more over a tool cell parks its index on `take_double_clicked`, a
  drainable seam, while the release still selects the tool. Hosts can
  bind a double-click action to a tool without losing selection.

### Fixed — Runner Hardening & Drop Delivery

- **Runner coordinate space** — Pointer and drag positions were divided
  by the window scale factor, but arena bounds are laid out in physical
  pixels, so hits on HiDPI displays landed at scale-reduced coordinates.
  The runner now converts pointer and drop events at unit scale.

- **Runner drop fetch** — `DragDropped` tries URI list, then plain text,
  then the first remaining advertised type, and dispatches a leave when
  the platform accepts no fetch. Payload reads that report `WouldBlock`
  or `Deadlock` wait for the next `DataTransferReceived`; a final read
  error dispatches a leave instead of delivering empty bytes. Drop
  payloads over 64 MiB are rejected and dispatched as a leave; text and
  bytes are read through a capped stream. At most eight drop fetches
  are in flight; the oldest is evicted beyond that. Accepted drop
  actions are registered on enter and when the transfer changes, not on
  every drag move.

- **Runner lifecycle and rendering** — The window, arena, and root widget
  persist across suspend and resume (only the GPU stack is rebuilt);
  `LaunchError` distinguishes GPU init from window and surface failures;
  surface extents clamp to `max_texture_dimension_2d` on create, resize,
  and reconfigure; manual layout installs the ambient intl and measurer
  guards and measures before laying out; the paint list is reused across
  frames; `on_started` fires only after a frame presents; and
  `RunnerConfig` is `#[non_exhaustive]`.

### Known limitations

- The canonical runner has no accessibility adapter yet; the widget
  catalog path does. Runner-hosted applications are not exposed to
  assistive technology in this release.
- OS drag-and-drop reaches widgets through `EventRouter` hit-testing.
  The `martensite-dnd` `DropBridge` negotiation model is separate;
  convergence is planned before the API freeze (see cookbook 09).
- Drop hit-testing ignores open overlay popups; a drop over a popup
  lands on the widget beneath it.
- `RunnerConfig::control_flow = Wait` repaints only in response to
  window events, so animations and `drains` advance only on events.
  The default `Poll` is unaffected.

### Fixed — Menu Popups & Web Surface Extents

- **Orphaned menu popups** — Replacing or dropping a menu-bar owner
  left popup entries painted and hit-testable with no live controller;
  the layout pass now sweeps orphaned popups, `MenuBar` refreshes its
  items in place without collapsing the open stack, and activated-item
  paths are bar-rooted so they survive popup dismissal before the
  drain.

- **WebGL2 oversize-surface crash** — `Surface::configure` validates the
  requested extent against the device's `max_texture_dimension_2d`, but
  reports failure only through wgpu's uncaptured-error sink: the surface
  stayed unconfigured and the next `get_current_texture` panicked,
  cascading into a winit-web `RefCell` borrow panic. Downlevel WebGL2
  adapters can cap the extent at 2048 while a HiDPI canvas's CSS×DPR box
  exceeds it (observed: 2520×1320 at DPR 2). `SurfaceWrapper::configure`
  and `resize` now clamp the extent proportionally via the new public
  `clamp_extent` helper, `acquire_frame` returns the transient
  `Outdated` surface error when unconfigured so the recovery path
  reconfigures instead of panicking, and the WebGL2 device descriptor
  raises its texture-extent request to `min(adapter limit, 8192)` — the
  downlevel default only knows the backend floor and undersold real GL
  contexts. The canvas backing store is clamped to the WebGL2 mandatory
  floor before a device exists; CSS size is untouched, so the browser
  upscales the smaller bitmap to the layout box (the only cost is
  softness on capped adapters). The widget catalog's browser gate now
  exercises an oversize canvas (2200×1300) and asserts the absence of
  the validation/panic markers. The `examples/web` showcase, which
  configures a raw `wgpu::Surface` outside `SurfaceWrapper`, applies
  the same `clamp_extent` at its initial-configure and resize sites
  (reachable via the new `martensite_web::surface` re-export).

  Known limitation: when a canvas's CSS×DPR extent is genuinely clamped
  (adapter limit below the canvas size — rare, since the descriptor now
  requests up to `min(adapter, 8192)`), winit still reports pointer
  positions and `surface_size` in the unclamped coordinate space, so
  hit targets are offset by the clamp ratio on such adapters. Pointer
  and scale-factor scaling for the clamped regime is tracked as a
  follow-up.

## [0.21.0] - 2026-10-07

### Added — Widget Catalog, Dev Channel, Icons & Internationalization

- **`widget_catalog` example** — A per-widget showcase and inspection
  tool covering all 275 registered pages: rail navigation with search
  and aliases, a staged widget viewport, a properties panel exposing
  every widget option, a structured reference panel, and an event log
  scoped to the staged subtree. Compact widths switch to a two-tier
  layout; `--png`, `--stage-png`, `--zoom`, `--rtl`, and `--locale`
  drive headless verification renders.

- **Dev session runtime & MCP server (ADR-0038, ADR-0039)** —
  `martensite-devtools::dev_session` serves a live `WidgetArena` over a
  Unix-socket dev channel (`MARTENSITE_DEV_CHANNEL=1`), and
  `martensite-mcp` plus `cargo martensite mcp` expose inspection, lint,
  event, layout, and tweak tools over stdio for AI-assisted development.
  Tool schemas emit through a `format`-stripping layer so they validate
  under Ajv-based MCP clients.

- **MorphIcon & ambient icon sets (ADR-0041)** — A path-morphing icon
  widget, five upstream icon packs in the morph viewer, native
  named-icon resolution for widget chrome, and
  `icons::install_ambient_icons`/`ambient_icons` — a thread-local
  `IconSet` chain that lets overlay packs (morph packs, app-private
  families) shadow the builtin set as the default icon family.

- **Ambient layout direction & locale** — `intl::install_ambient_intl`,
  `ambient_direction`, and `ambient_locale` thread direction and locale
  through layout, paint, and event contexts; `WidgetArena` and
  `LayoutEngine` install them automatically around their passes.

- **Input sanitization engine** — A configurable `sanitize` surface on
  editable widgets, backed by `martensite-sanitize` with aggressive,
  baseline, and raw profiles applied on insertion and commit paths.

- **VirtualRows shared virtualization**, **horizontal zoom controls**,
  **rotated/vertical text labels** (glyph-outline path painting),
  **native loading states with skeleton placeholders (ADR-0040)**,
  **OS `prefers-reduced-motion` detection** (platform probes plus
  `MARTENSITE_REDUCED_MOTION` override; `apply_platform_preferences`
  installs the result in one startup call), **modal overlay
  light-dismiss** (`persistent()` opts out), and **visible focus rings**
  on every focusable widget (WCAG 2.4.7/2.4.13).

- **`martensite-web` crate + `examples/web`** — the workspace now builds
  for `wasm32-unknown-unknown`; host-only surfaces (dev channel, plugin
  runtime, text reference, benches) compile to empty libraries on wasm
  with target-gated dependencies, and the wasm CI leg covers the new
  crates.

- **Prop-effect audit gate** — `--audit-props`/`--audit-gate` re-render
  every catalog page with each property flipped and fail on unexplained
  dead props, stale baseline entries, or render panics; classified dead
  props live in `audit_baseline.tsv`. Runs as the `prop-audit` CI job.

- **`Widget::child_paint_scale` hook** — containers that lay a child out
  at a different context scale (zoom canvases) declare the scale that
  child's paint pass runs at, so text and strokes magnify with geometry.
  `paint_overlay` now emits for widget-internal children too.

### Added — Web Platform Showcase

- **Dual-target `widget_catalog` for the browser** — the catalog now
  compiles to `wasm32-unknown-unknown` and runs in a real `<canvas>` via
  `martensite-web` with the same rail/stage/properties UI as the desktop
  build: browser event-loop semantics, bundled font assets, and the
  `WebBackend` decision boundary (WebGPU → WebGL2 → TinySkia CPU raster).
  A headless-Chromium `browser_gate` keeps the wasm entry honest.
- **Flutter-grade web accessibility bridge** — `martensite-access::web`
  projects the AccessKit tree into a positioned, diffed DOM mirror:
  real `<input>`/`<textarea>` elements for editable text (password
  inputs never expose values), `aria-owns`/`aria-activedescendant`
  composites, roving tabindex, trusted-event gating, and opt-in
  activation.
- **Authenticated loopback dev-channel bridge (ADR-0042)** —
  `martensite-devtools::web_channel` (behind `web-dev-channel`) and
  `cargo martensite dev-web` give wasm apps a WebSocket transport into
  the Unix-socket dev channel: loopback-only bind, Origin allowlist,
  per-session bearer token, and read-only method classification with an
  explicit `--allow-mutations` opt-in. The transport compiles out of
  public builds.
- **GitHub Pages showcase site** — `deploy-catalog-pages.yml` renders
  the `docs/` corpus to `/docs/` via Jekyll behind a landing page at the
  site root, and serves the catalog bundle byte-identical under
  `/catalog/`.

### Changed

- **Quench theme identity** — iris accent, tinted-steel neutrals, and
  squircle geometry across the theme.
- **Text-editing parity** — focus-routed internal children, grapheme-safe
  deletion, and editing-behavior coverage across the text widgets.
- **RTL mirroring for navigation widgets** — Breadcrumb mirrors its full
  trail (leaf leftmost, trailing ellipsis, direction-aware hit-testing
  and keyboard order); Segmented mirrors option geometry to match its
  direction-aware keys; PageHeader mirrors title alignment and affordances.
- **Optically centered labels** — shared `text_paint` helpers
  (`paint_label_vcenter`, `paint_label_clipped`, `estimate_text_width_px`)
  replace hand-rolled centering and the duplicated `chars×size` fallback
  across ~97 sites.
- **Inspector node badges** — glyph indicators (⚠ ↻ ⛔) replaced with
  text tokens (`lint`, `signal`, `suppressed`).
- **ListView section headers** — catalog rail and ListView render real
  labeled-rule dividers.

### Fixed

- **Scale-blind measurements** — `measure()` implementations returning
  logical points as device pixels now honor `cx.scale` (QrCode,
  NavStack, HeaderBar, PageHeader, Ribbon, Grid, BarChart, ScrollView,
  and `EdgeInsets` padding on Container/Card/GroupBox).
- **Zoom magnified geometry but not text** — internal children painted
  at the parent's scale; fixed via `child_paint_scale`.
- **Kbd** content-blind measurement clipped long legends; measured via
  real font metrics and painted clipped.
- **Pagination** painted its ellipsis off-widget; **HexView**
  under-declared width and mis-hit bytes; **Venn** circles overflowed
  bounds; **CheckBox** rows were below the 24pt WCAG target; **MindMap**
  lacked fit-scaling; **DiffView** washed identical ink over its tint;
  **Ticket** painted its STUB label over barcode ink; and several
  widgets painted text outside their owning surface — all corrected.
- **Menu separators/headings** classified as interactive targets.
- **Wasm-safe clocks** — `ClickTracker` and `RecoveryMachine` now stamp
  with `web-time`'s `Instant` (a `std::time` re-export on native),
  removing `Instant::now()` panics on wasm32 without changing native
  behavior; the wasm catalog arm runs the production dispatch and
  surface-error paths.
- **Weather and GraphView catalog rendering**, the Godot adapter's
  `INode::init`, and platform lint regressions corrected.
- **CI** — `ci-gate` JSON escaping, update-test downgrade assertion,
  packaging workflow issues, and opt-in VA-API decoding.

**MSRV:** 1.89.0

## [0.20.1] - 2026-09-26

### Added — CI/CD Pipeline Hardening & Stability Refinements

- **Unified Status Gate (`ci-gate`)** — Aggregates all 22 matrix, architecture,
  and policy verification jobs into a terminal aggregator running under
  `if: always()`. Programmatically evaluates upstream results to provide an
  unambiguous status check for branch protection rules and automated releases.
- **Monorepo Blast-Radius Closure** — Computes the reverse-dependency closure of
  changed crates using Breadth-First Search (BFS) over `cargo metadata` in
  `scripts/workspace-matrix.py`. Implements a 35% saturation fallback threshold
  and global root triggers (`Cargo.lock`, `Cargo.toml`, `.cargo/*`, `.github/*`,
  `scripts/*`, `benches/*`, `crates/martensite/*`) to optimize runner minutes while
  retaining complete safety.
- **Supply-Chain Code Ownership** — Added `.github/CODEOWNERS` mandating maintainer
  approval for critical supply-chain surfaces, including `/supply-chain/`,
  `/.cargo/audit.toml`, `/deny.toml`, `/.github/workflows/`, and
  `/scripts/workspace-matrix.py`.
- **Hermetic Debug Symbols & Linker Profiles** — Added `[profile.test]` and
  `[profile.ci]` with `debug = 1` and `split-debuginfo = "off"` to preserve
  symbolicated panic backtraces across distributed nextest execution shards without
  detached `.o` trees. Configured `codegen-units = 32` and `opt-level = 2` for
  workspace dependencies.
- **Vello Bump Buffer & Software Adapter Assertions** — Hardened
  `gpu_cpu_dssim_parity` tests in `crates/martensite-render-test/tests/parity.rs`
  with non-zero pixel entropy assertions (`assert!(non_zero_gpu > 100)`) to guard
  against silent Vello bump allocator overflows under Mesa Lavapipe emulation.
- **Draft-Verify-Publish Release Gating** — GitHub Releases are staged initially
  with `draft: true` and only converted to public releases upon 100% cryptographic
  asset and binary package verification in `verify-release-assets`.

## [0.20.0] - 2026-09-26

### Added — Developer Experience & Diagnostics (W1–W5)

- **In-App Inspector (`martensite-devtools`)** — Full runtime visual inspector
  compiled into debug builds behind the `devtools` feature with hot-path
  overhead < 0.1 ms/frame and zero cost in release.
  - **HUD & Inspector Tabs**: `Tree`, `Layout`, `Properties`, `Lint`, `Events`,
    `Errors`, and `Tweaks` panel tabs.
  - **Select-Mode Hit Testing**: Activated via `Ctrl+Shift+C` or F12 toggle;
    resolves identical `WidgetId`s as production routing and captures the
    complete ancestry chain.
  - **Lazy Widget Tree**: Scalable representation reporting `debug_name`,
    local/screen bounds, kind, active signal subscriptions, and diagnostic badges.
  - **Layout & Property Inspector**: Visualizes constraint cascades (parent
    constraint -> widget measure -> allocated bounds) and extracts inline
    markers (`@level`, `@lint`, `@alarm`), AccessKit roles, and reactive signals.
- **Runtime Design-Lint Bridge** — `martensite-devtools::lint_bridge` integrates
  `martensite-design-lint` directly into running applications. Replays paint
  streams into `LintScene`s with fast scene fingerprinting to skip relinting on
  unmodified frames, real-time node finding queries, and offline dump/IPC query
  capabilities.
- **Event Ledger & Dispatch Observability** — High-performance ring buffer
  recording complete input lifecycles (Pointer, Key, Scroll, Ime, Focus, Dnd)
  with zero hot-path heap allocation. Captures hit rejection reasons
  (`OutsideBounds`, `OccludedBy`, `HitTestDisabled`, `UnderModal`, `CapturedByOther`)
  and dispositions (`Handled`, `Ignored`, `BubbledTo`, `Captured`). Supports
  grep-friendly single-line diagnostic output via `MARTENSITE_DEBUG_EVENTS=1`.
- **Developer Error Surface** — Three-tier diagnostic hierarchy:
  - *Tier 1 (Inline)*: Hatch tape and overflow delta annotations on offending widgets.
  - *Tier 2 (Overlay)*: Frame-level diagnostic badges and inspector error tab.
  - *Tier 3 (Structured Panic)*: In-app crash bundle with widget path, breadcrumbs,
    and formatted copy-ready GitHub issue report.
- **Live Tweaks & Source Writeback** — `#[tweak]` procedural macro in
  `martensite-macros` backed by `martensite-devtools::tweak` registry. Allows
  interactive runtime tweaking of numeric values, booleans, colors, and strings
  via the HUD panel or CLI, with automated AST source patch generation and
  writeback via `cargo martensite tweak apply`. Expands to zero-cost literals in
  release builds with full compile-time verification.
- **Cross-Platform Dev Channel (ADR-0038)** — IPC dev channel for external tooling
  attach. Full cross-platform parity supporting Windows Named Pipes
  (`\\.\pipe\martensite-<build_id>`) and Unix Domain Sockets
  (`$XDG_RUNTIME_DIR/martensite/<build_id>.sock`), featuring strict protocol
  handshake and bi-directional RPC.

### Added — CLI Expansion & Scaffolding (W6–W7)

- **`cargo-martensite` CLI Suite** — Expanded developer CLI tool:
  - `doctor`: Comprehensive environment diagnostics verifying Rust toolchain,
    wgpu GPU adapter limits, fontdb/system fonts, IME subsystems, accessibility
    daemons (Windows UIA, macOS NSAccessibility, Linux AT-SPI), and `design-lint.toml`.
  - `check`: Unified quality gate running formatting, clippy warnings check,
    and design-lint rules in a single pass.
  - `inspect` & `lint`: Connects to running applications over the dev channel to
    extract live widget trees and design-lint reports.
  - `tweak`: Dumps active tweaks and applies patch hunks back into source code.
  - `self-update`: Cryptographically verified binary updates.
- **Agent-Native Project Scaffolding** — `cargo martensite new` and `init` with
  three optimized templates: `app` (standard desktop app), `bare` (minimal compiling
  main), and `dashboard` (HMI industrial control skeleton). Scaffolds include
  ready-to-use `design-lint.toml`, `martensite.toml`, `llms.txt`, and
  standardized `AGENTS.md` guardrails.
- **First-Run Funnel CI Gate (`scaffold_smoke`)** — End-to-end integration test
  verifying template scaffolding, TOML validity, markdown parsing, and doctor
  execution within a 60-second budget on push and PR.

### Added — Onboarding Cookbook, Migration Guides & Showcase (W8)

- **12-Recipe Onboarding Task Cookbook (`docs/cookbook/`)**:
  - `01-responsive-layout.md`: Flex, Container, Stack, and underflow policies.
  - `02-data-binding.md`: Fine-grained reactivity, signals, memos, batching.
  - `03-custom-painting.md`: Custom `Widget` painting, `PaintList`, hit/clip shapes.
  - `04-form-validation.md`: Field and form-level reactive validation and AccessKit.
  - `05-virtualized-lists.md`: Million-row virtualized scrolling and recycling pools.
  - `06-async-data.md`: Async `Resource<T>`, loading/error states, channel bridging.
  - `07-theming-tokens.md`: Three-tier tokens, Oklab perceptual color space, dark mode.
  - `08-keyboard-focus.md`: 2D spatial focus beam, focus trapping, shortcut routing.
  - `09-dnd-clipboard.md`: MIME clipboard, drag payloads, external DnD sessions.
  - `10-headless-testing.md`: `VirtualClock` deterministic time, golden frame diffs.
  - `11-localization-bidi.md`: Fluent integration, BiDi mirroring, vertical text.
  - `12-ci-design-lint.md`: CI pipeline lint gating and autofix workflows.
- **4 Comprehensive Framework Migration Guides (`docs/migration/`)**:
  - `from-egui.md`: Immediate-mode to retained-mode reactive arena migration.
  - `from-iced.md`: Elm-architecture message loops to fine-grained signals.
  - `from-druid.md`: Lens-based state and widget trees to reactive arenas.
  - `from-slint.md`: Domain-specific markup languages to pure-Rust reactive widgets.
- **Widget Catalog Showcase (`examples/widget_catalog`)** — Standalone reference
  application demonstrating all standard widgets, themes, and inspector features.

### Added — Distribution & Packaging (W9)

- **Native Installers & Packages**:
  - **Windows WiX 3/4 MSI (`packaging/windows/wix/main.wxs`)**: Full installation
    package with Start Menu shortcuts and automatic PATH registration.
  - **macOS DMG (`packaging/macos/build-dmg.sh`)**: Multi-architecture application
    bundle packaging.
  - **Linux Flatpak (`packaging/linux/flatpak/org.martensite.WidgetCatalog.yaml`)**:
    Flatpak manifest targeting Freedesktop SDK 24.08.
- **Multi-Platform Release Distribution (`.github/workflows/release-distribution.yml`)**:
  - Automated build matrix for Windows (`x86_64-pc-windows-msvc`), macOS
    (`x86_64-apple-darwin`, `aarch64-apple-darwin`), and Linux
    (`x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`).
  - Automated SHA-256 checksum digest emission (`SHA256SUMS.txt`).
  - SLSA Level 3 build provenance attestation via GitHub Actions.
- **Cryptographically Signed Updates & Self-Update**:
  - `UpdateManifest` schema with SHA-256 asset checksums and Ed25519 digital signatures.
  - Pure-Rust signature verification (`ed25519-dalek` v2) rejecting untrusted or
    tampered release manifests.
  - `cargo martensite self-update` with atomic binary replacement and rollback.

### Added — Design-Lint Standards

- **Two new lint standards** — `nureg-0700` (NRC Human-System Interface
  Design Review Guidelines; the most quantified HSI standard in print)
  and `faa-hfds` (FAA Human Factors Design Standard / FAA-CT-96-1).
  The catalog is now nine selectable standards.
- **`packing-density` rule** — element-footprint union share of a
  display scope vs. NUREG-0700's caps: 50% general, 25% for
  alphanumeric-dominant displays, 35% inside `@level:1`
  critical-information lineages. Union (not sum) of leaf bounds, so
  background fills and overlap don't inflate the measure; outermost
  offender reported.
- **`text-density` rule** — character-cell coverage of
  alphanumeric-dominant scopes vs. FAA §8.1.1.3's 60%
  character-to-blank cap; estimated advance × em per run.
- **`simultaneous-channels` rule** — count of distinct live data
  displays concurrently visible per surface (topmost display scopes
  only; a chart's internals aren't channels) vs. a working-memory
  budget, citing FAA §8.1.1.2's "essential at a given time" norm and
  ISA-101's display hierarchy.
- **`level-purity`** now also cites `nureg-0700` (density minimized
  for critical-information displays) alongside ISA-101.
- Standards docs at `docs/design-standards/standards/{nureg-0700,
  faa-hfds}.md` and rule docs under `docs/design-standards/rules/`.

### Changed — CI Hardening & Dependency Health

- **Zero-vulnerability policy enforced** — `.cargo/audit.toml` and
  `deny.toml` advisory ignore lists are now empty; CI runs `cargo audit
  --deny warnings` and `cargo deny check advisories -D warnings`, so
  unmaintained/unsound/yanked advisories are hard failures rather than
  documented exceptions. The former ignores were eliminated at the
  source: `martensite-text-reference` moved to the gtk-rs **0.22** stack
  (removing the `glib 0.18` unsoundness and `proc-macro-error`), and the
  vendored `martensite-cosmic-text` fork's unused `vi` feature
  (`modit` + `syntect` + `cosmic_undo_2`) was amputated, dropping
  `bincode`, `yaml-rust`, `derivative`, `onig`, and `plist` from the
  lockfile. The fork is bumped to `0.19.0-martensite.2`; the divergence
  is documented in `docs/VENDORED_FORKS.md` and the crate README.
- **CI correctness** — the all-features test archive parity check now
  appends `--all-features` to `--bins --lib --tests` instead of
  replacing them (libtest previously counted benches/examples the
  archive never contained). `test-suite` and `ignored-tests` use
  `if: ${{ !cancelled() }}` so one failed archive leg cannot silently
  skip the whole test surface; the missing artifact fails that leg's
  shards loudly. Ignored GPU/hardware tests now consume the prebuilt
  default-features archive (`--run-ignored ignored-only`) instead of
  recompiling.
- **Doctest sharding** — the `martensite` facade's ~4,000 doctests (a
  61-minute single rustdoc invocation) are split across 8 file-granular
  shards via `workspace-matrix.py facade-doctest-group`; remaining
  crates keep 4 package-granular shards, now including `proc-macro`
  crates (`martensite-macros` doctests were previously uncovered).
- **D-Bus tests made honest** — the two `status_notifier_item` tests no
  longer hide behind `continue-on-error`: when no real
  `org.kde.StatusNotifierWatcher` exists, a minimal in-process zbus stub
  serves the interface for the whole test process, so the registration
  round-trip genuinely executes; only a missing session bus skips them.
- **Toolchain/cache hygiene** — metadata-only steps bypass the
  `rust-toolchain.toml` shim via `RUSTUP_TOOLCHAIN=stable` (kills the
  racy on-demand `rust-src`/target fetch); doc-test shards share cache
  keys with a single saving shard (`save-if`) instead of racing
  reservations; `actions/upload-artifact` → v7 and
  `actions/download-artifact` → v8; cargo-deny/audit run from prebuilt
  binaries instead of the containerized action or source builds.

## [0.19.0] - 2026-09-23

### Added — v0.19.0: Widget Breadth & Developer Experience

- **martensite-design-lint** — standards-backed design linting over
  `PaintList` `PushScope` provenance: replays the paint stream into a
  `LintScene` (widget tree, geometry, text runs, fills, colors) and
  evaluates 51 evidence-backed rules across 7 selectable standard
  bundles (WCAG 2.2, ISA-101, ISA-18.2, Hick/Fitts, Tufte/Few/Gestalt,
  perception metrics, consistency). Every finding cites its standard
  and links `docs/design-standards/rules/<id>.md`. Fully
  developer-controllable: `design-lint.toml` for standard sets,
  per-rule severity (`off|info|warn|error|forbid`) and thresholds,
  `[classify]` overrides, `[[allow]]` path globs, and inline
  `@lint:`/`@level:`/`@alarm`/`@priority:`/`@kpi`/`@destructive`
  `debug_name` markers; suppressed findings are reported with
  provenance and stale allows self-report. **Autofix**: findings carry
  `LintFix` ops (`Safe` spacing/alignment applied immediately; `Risky`
  recolor/font/bounds gated on `--force`) — `autofix` loops
  lint→fix→re-lint until convergence with `recursive`/`max_depth`
  controls. Facade: `martensite::design_lint`. Dashboard harness:
  `cargo test -p industrial_dashboard dump_design_lints`, plus the
  `design-lint` CLI bin (`--fix`, `--force`, `--no-recursive`,
  `--max-recursiveness`, `--list-rules`) exiting nonzero on Warn+
  findings (Info never gates CI). Autofix hardening: fixes apply to
  all same-path siblings, spacing/alignment ops respect band
  adjacency (off-row/grid children untouched), recolor keeps
  still-used colors, scene-state signatures stop oscillating fix
  loops, and risky-gated runs report honestly instead of claiming
  convergence.
- **Ambient theme resolution** — `PaintContext::theme` carries the
  arena's `martensite_theme::Theme` to every widget; `WidgetArena::
  {theme, set_theme}` owns it, and `PaintContext::color(TokenKey,
  fallback)` resolves a token with a baked-default fallback so unthemed
  arenas reproduce each widget's original appearance. All facade
  widgets resolve their chrome colors this way. `martensite-core` now
  depends on `martensite-theme` (token set is dependency-free) and
  re-exports `Theme`/`TokenKey`/`ThemeToken`. Animated switching rides
  the normal paint path: interpolate with `ThemeDiff` and call
  `set_theme` per frame.
- **HiDPI scale propagation** — `WidgetArena::{scale_factor,
  set_scale_factor}` (sanitizes non-finite/non-positive to `1.0`),
  forwarded into `LayoutContext::scale`, `PaintContext::scale`, and the
  arena's `OverlayLayer`. `LayoutContext::pt` / `PaintContext::{pt,
  ptf}` convert baked logical-point constants (font sizes, paddings,
  hit targets, radii) to device pixels; all facade widgets' measure,
  layout, paint, and hit-test math use them, so measurement and paint
  agree at 2x. `martensite-layout` feeds the arena factor into widget
  measurement; `OverlayLayer::set_scale_factor` re-marks open popups
  for relayout.
- **Shaped facade-widget text** — new `martensite_core::paint::
  TextShaper` seam (core cannot depend on a shaper), carried ambiently
  by `PaintContext::text_painter` and installed once via
  `WidgetArena::set_text_painter`. `martensite::text_paint` provides
  `TextPainter` (lazy `FontManager`, `shape_text`, per-font run
  splitting, `DrawGlyphRun` emission) and `SharedTextPainter`
  (`Arc<Mutex<…>>`, implements `TextShaper`). Every facade widget emits
  real glyph runs for its labels — an explicitly injected painter wins
  over the ambient one, and `DrawText` placeholder boxes remain the
  fallback when neither exists. `parking_lot` promoted to a regular
  `martensite` dependency for the poison-free shared painter.
  `OverlayLayer::paint` takes the painter as a fourth argument
  (**breaking**); `build_paint_list` forwards the arena's.
- **`industrial_dashboard` toolbar** — a `Toolbar` widget under the
  header hosting real facade controls wired to shared `Signal`s:
  `Button` pausing telemetry, `CheckBox` toggling the chart glow,
  `Slider` driving the sample period, `Dropdown` switching
  Dark/Light/System through `ThemeDiff`-animated transitions (with a
  working listbox popup through the arena `OverlayLayer`), and
  `TextInput` feeding the grid's `RowFilter`. `--theme <dark|light|
  system>` boot flag plus a `T` key cycle.
- **`industrial_dashboard` status-bar locale dropdown** — a `StatusBar`
  widget in the bottom chrome strip hosting a `Dropdown` of locales
  (en/es/fr/de) that publishes `Signal<usize>`; `martensite-l10n`
  Fluent bundles compiled in via `include_str!` localize the status
  hints, the focused-widget readout (`{ $name }` arg), and the header
  KPI chips at runtime, with English literals as fallbacks.
- **`LayoutContext::layout_child`** — lays out an internal child while
  preserving the parent's `FOCUSABLE` flag. Internal children share
  `cx.hot`; a disabled child clearing the flag would otherwise clobber
  a flag the parent or an earlier sibling set. All container forwards
  route through it.
- **Theme conformance test** — `martensite-theme` asserts WCAG contrast
  for the token pairs both shipped themes actually get painted
  against: text tokens on surface *and* background (4.5), border
  strokes on surface/background/raised (3), inverse ink on the accent
  fill (4.5), and accent/muted marks on raised bands (3).
- **`industrial_dashboard` grid context menu** — a `ContextMenu` popup
  widget opened by `GridPanel` on secondary-button row presses through
  the arena `OverlayLayer` (`OverlayAnchor::Pointer`), reconciled via
  `sync_overlay` like `Dropdown`'s listbox: hover highlight, keyboard
  navigation (`Up`/`Down`/`Enter`), outside-press/`Escape` dismissal,
  and committed actions drained into clipboard payloads. "Copy PID"
  and "Copy row (CSV)" write the row snapshot to the OS clipboard via
  `martensite-clipboard-platform::native_backend` — the backend isn't
  `Send`, so it lives app-side and the widget publishes payloads
  through a `Signal<Option<String>>`. A brief "· copied" marker in the
  grid title confirms the write.
- **On-screen paint-compliance audit** (`martensite-access::paint_audit`)
  — inspects the recorded `PaintList` each frame and reports WCAG 2.2
  violations via `tracing`: undersized text (scale-factor corrected),
  insufficient text contrast against the resolved painted backdrop
  (1.4.3), non-text stroke contrast (1.4.11, 3:1), text painted fully
  outside its clip region or occluded by a later opaque fill, and
  overlapping text runs. Wired into `RenderOrchestrator::render`; on by
  default in debug builds, zero-cost in release, opt-out via
  `disable_paint_audit` / per-check `PaintAuditConfig` flags. Adds a
  `martensite-wgpu → martensite-access` dependency edge (publish order
  updated accordingly).
- **Paint provenance scopes** — new `PaintCommand::PushScope { id, name,
  bounds }` / `PopScope` markers emitted by the arena paint walker
  around every widget's commands (arena children nest inside their
  parent's scope; widget-internal children get their own; overlays get
  `id: None`). `Widget::debug_name()` (default `type_name`) supplies
  the fallback label; an explicit `ColdNode::debug_name` wins when set.
  Backends ignore the markers; the audit tracks them so every
  `PaintLint` names the emitting widget (`PaintLint::scope`,
  `PaintLint::widget` for arena-id correlation, `in <name>` in
  details). `OverlayLayer::paint` wraps all popup content in a named
  `"Overlay"` scope; the audit treats cross-layer collisions as
  intentional (a popup legitimately covers page content) while
  same-layer occlusion and overlap still lint. **Breaking change** to
  the public `PaintCommand` enum.
- **Audit: container-overflow, focus-indicator, target-size, JSON** —
  `PaintLintKind::WidgetOverflow` flags text whose visible region
  escapes its own widget's scope bounds (a real paint leak, distinct
  from intentional clipping); `MissingFocusIndicator` (WCAG 2.4.7)
  requires a *visible* (not clipped-away) stroke intersecting
  `PaintAuditConfig::focus_rect`, attributed to the deepest scope
  containing the focus rect
  (`RenderOrchestrator::set_audit_focus_rect`); `audit_target_sizes`
  walks the arena for sub-24×24pt interactive nodes (WCAG 2.5.8,
  skipping invisible/inert subtrees, surfaced via
  `RenderOrchestrator::audit_target_sizes`); `PaintLint::to_json`
  serializes findings for CI tooling (non-finite values become
  `null`).
- **`industrial_dashboard` telemetry depth** — `TelemetryPanel` now
  exercises the full blessed `Chart` series model: the cpu under-fill
  is an `AreaSeries` (baseline 0, still gated by the toolbar's glow
  toggle) painted ahead of the strokes, and cpu samples beyond mean +
  2σ of the visible history render as `ScatterSeries` markers — warn
  colored, escalating to error past the 90% alert line — with a
  matching "outliers" legend chip.
- **`industrial_dashboard` motion dogfood** — `GridPanel` drives a
  `martensite-motion` `RubberBandScroller` (vertical, device px) for
  iOS-style wheel overscroll: `drag`+`release` per `Scroll` event
  accumulates stretch past the boundaries and re-arms the critically-
  damped spring-back, the row window renders at `visible_offset` while
  the table keeps the authoritative clamped offset, and `tick`
  advances the spring. The `ContextMenu` popup gets a lightly
  under-damped `SpringSolver` entrance (~180ms, 4px translate at full
  opacity — an alpha fade would emit sub-threshold-contrast text every
  frame and spam the paint audit) —
  overlay entries never tick, so the owning panel advances the shared
  solver from `GridPanel::tick`. New `martensite-motion` dependency in
  the example.
- **`industrial_dashboard` editor depth** — `EditorPanel` now hosts a
  real document set: three sources (`workstation.toml`,
  `pipeline.toml`, `hot_path.rs`) baked into the binary and served
  through `martensite-assets`' `EmbeddedVfs`, one tab per VFS path. A
  tab strip under the title bar paints chips with dirty dots (buffer
  vs. VFS bytes) and an accent underline on the active tab; clicks
  switch documents. Per-tab undo/redo stacks (capped at 100
  snapshots, consecutive `ImeCommitted` inserts coalesced into one
  step) restore via `CodeEditor::new` + `set_cursors` — the model has
  no `set_text` (F24). Cmd/Ctrl+Z and +Shift / Ctrl+Y are synthesized
  as framework `Undo`/`Redo` key names in `app.rs` and routed through
  the normal dispatch so any focused widget can consume or ignore
  them. New `martensite-assets` dependency in the example.
- **`industrial_dashboard` drag-to-dock** — pressing a panel's title
  bar and dragging past a 4pt dead-zone starts a BSP rearrange gesture
  backed by `blessed::DockDragSession`: a translucent drop-zone preview
  (`DockDropZone::{Left,Right,Top,Bottom}` edge quarters, `Center`
  interior) follows the pointer over target leaves, and a ghost chip
  with the panel title rides the cursor. Releasing applies the move
  to the `DockTree` — `Center`/`Tab` swap the two leaves' panels via
  `node_mut`, directional zones `remove` the source leaf and
  `split_leaf` the target at 0.5 (re-resolving the target by widget id
  since sibling promotion invalidates its `NodeId`, and swapping the
  new split's children for `Left`/`Top` so the dragged panel leads).
  Releasing re-hit-tests the release position and applies the drop;
  over empty space or the source leaf it cancels. Presses that land
  inside an open overlay popup (context menus, dropdown lists — the
  overlay hit-tests before window content) never seed a drag. The
  dock-area computation is factored into a shared `dock_area()` used
  by both `apply_dock_layout` and the hit-tests.
- **`TextInput` editing model + shaped caret** — a real cursor model
  replaces the flat 7pt/char caret estimate: byte-index caret plus
  selection anchor with click/drag, shift-click and shift-arrow
  extension, `Home`/`End`, `Backspace`/`Delete` over selections,
  newline-stripped paste, and the SelectAll/Cut/Copy/Paste chords
  (clipboard via a transient `default_platform_clipboard` — platform
  backends aren't `Send`, so they can't live on the widget).
  `TextPainter` gains `caret_x`/`byte_at` derived from one shape pass
  over the full text so kerning and ligature context agree with
  `push`; `TextShaper` gains a defaulted `measure_text` so widgets
  can measure through the ambient painter without downcasting; the
  facade enables `martensite-clipboard`'s `platform` feature.
- **`industrial_dashboard` H.264 decode** — `MediaPanel` attaches the
  platform decoder (`VideoToolboxDecoder` on macOS, Media Foundation
  on Windows, VAAPI on Linux — each feature is a no-op off its
  target), packetizes the checked-in 320x240@30fps Annex-B fixture
  into avcC access units, and feeds them paced at the stream cadence
  so the decoder's bounded output queue never drops. The clip loops
  via `end_of_stream` → drain → `flush`; overlay text reports the
  real backend/format during warm-up and hides once frames flow.
- **Opt-in `MissingLocale` audit lint** — `PaintAuditConfig::
  locale_probe` installs a `(text, scope)` predicate; every visible
  `DrawText` string it rejects is reported as `MissingLocale`
  (advisory Info). `DrawGlyphRun` carries no source text and is
  skipped, as are empty/whitespace strings and fully clipped text.
  `RenderOrchestrator::set_audit_locale_probe` wires it; the
  dashboard builds the probe from the shipped FTL resources behind
  `--audit-locale`, exempting endonyms, non-alphabetic data, and the
  live filter-field content.
- **Headless VoiceOver verification** — a dashboard test runs
  `AccessKitAdapter::build_update` over the real app arena and
  asserts the semantic tree VoiceOver consumes: `Role::Table`,
  `Image`, and `MultilineTextInput` for the panels, live labels for
  each, and the editor publishing its buffer as its value.
- **Minimum render-area contract** — `Widget::min_render` declares a
  minimum useful render size (logical points), overridable per node
  with `ColdNode::with_render_minimum`. When allocated bounds
  underflow the floor, an `#[non_exhaustive] UnderflowPolicy`
  decides behavior: `Allow`/`Lint` (advisory — the new
  `audit_underflow` pass reports the violation, `Lint` marking it a
  hard requirement), `Clip`, `Hide` (Android INVISIBLE semantics),
  `Scrim` (a frosted veil that still covers input), `Fallback`
  (`Widget::paint_underflow` draws a degraded badge), and `Collapse`
  (Taffy `display:none` frees the slot and reflows siblings).
- **Multi-click word/line selection** — `WidgetEvent::PointerPressed`
  gains `count` (1 = single, 2 = double, 3 = triple) computed by an
  `EventRouter` `ClickTracker`: same pointer and button, within
  500 ms and a 4 px slop radius — matching macOS `clickCount`, GTK
  `n_press`, and the web's `MouseEvent.detail`. `TextInput`
  double-click selects the UAX#29 word segment under the pointer,
  triple-click selects the whole value, and double-click-drag
  extends by whole words; `CodeEditor` gains a real selection model
  (it previously had carets only).
- **Shape vocabulary** — competitor-level shape support:
  `CornerStyle` (`Round`/`Cut`/`Notch`/`Scoop`/`Squircle`),
  per-corner `CornerRadii` with CSS-style scaling, per-corner
  `CornerStyles`, and a `Shape` enum
  (rect/pill/ellipse/circle/rounded/styled/path) with
  `to_path`/`contains`/`flatten` so render and hit-test geometry can
  never diverge. The paint layer gains `ClipPath`, linear/radial
  gradient path fills, and `Shape`-aware helpers that fast-path
  rects and uniform rounds to existing primitives; both backends
  implement the new commands and the paint audit tracks `ClipPath`
  in the clip stack. `Widget::hit_shape`/`clip_shape` route painted
  silhouettes into the hit-test narrow phase and child clipping.
- **`industrial_dashboard` grid column resize** — column separators
  paint through the header band and faintly through the rows, plus
  hairline row separators. Header-band presses inside a divider's
  grab zone start a `CapturePointer` resize drag clamped to a 40pt
  floor and the panel edge; a divider press no longer toggles sort,
  and double-click resets to the shipped width.
- **Modal overlay system + secondary window** — `OverlayLayer` gains
  true modality: modal entries paint a `ScrimColor` scrim, block
  positional input beneath the topmost modal, and gate popups below
  them. New anchors cover `Center` (dialogs), `Edge{Left,Right,
  Top,Bottom}` (drawers/sheets), and `Viewport{h,v,margin}` (toast
  stacks); `OverlayOptions` adds `modal`/`scrim`/`scrim_dismiss`/
  `passthrough` — passthrough lets toast strips ignore clicks
  between cards, survive blanket outside-press dismissal, and never
  become the `Escape` target. The example app opens a real secondary
  OS window — its own arena, router, focus manager, surface, and
  orchestrator sharing the primary window's `GpuContext`, with theme
  changes propagated live.
- **Facade widget library (~250 new widgets)** — the largest single
  expansion of the widget set, all with AccessKit roles, shaped
  text, theme-token chrome, and HiDPI-aware measure/paint:
  - Charts & data viz — `LineChart`, `PieChart`, `BarChart`,
    `ScatterChart`, `Candlestick`, `RadarChart`, `PolarArea`,
    `Treemap`, `Sunburst`, `StreamGraph`, `Waterfall`, `FunnelChart`,
    `BulletChart`, `BoxPlot`, `Violin`, `Histogram`, `HeatMap`,
    `Sparkline`, `ActivityRing`, `Gantt`, `Burndown`, `Sankey`,
    `Venn`, `WordCloud`, `Spectrum`, `Waveform`, `StripChart`,
    `Legend`.
  - Data display, documents & diagrams — `Table`, `ListView`
    (drag-reorder), `Grid`, `PropertyGrid`, `Descriptions`,
    `Inspector`, `GraphView`, `OrgChart`, `MindMap`, `Fishbone`,
    `JsonView`, `TreeView`, `Timeline`, `FlowBox`, `Masonry`,
    `MergeView`, `DiffView`, `HexView`, `CodeView`, `LogView`,
    `Markdown`, `Terminal`.
  - Navigation & window chrome — `NavRail`, `NavStack`, `Breadcrumb`,
    `Pagination`, `Steps`, `MenuBar`, `MenuButton`, `ContextMenu`,
    `CommandPalette`, `Toolbar`, `ToolbarOverflow`, `StatusBar`,
    `HeaderBar`, `PageHeader`, `Ribbon`, `TaskSwitcher`,
    `WindowControls`, `Dock`, `AppGrid`, `ControlCenter`,
    `AddressBar`.
  - Forms, input & pickers — `FormField`, `SearchBar`, `SearchField`,
    `TokenField`, `AutoComplete`, `InlineEdit`, `TextArea`,
    `OtpInput`, `KeyCapture`, `IpInput`, `Keypad`, `VirtualKeyboard`,
    `PatternLock`, `Rating`, `LevelBar`, `PasswordStrength`, `Dial`,
    `WheelPicker`, `Cascader`, `Transfer`, `Mention`, `TreeSelect`,
    `ChipGroup`, `Segmented`, `ToggleButton`, tri-state `CheckBox`,
    `SpinBox`, `RangeSlider`, `AlphaSlider`, `HueSlider`,
    `ColorWheel`, `ColorPalette`, `ColorPicker`, `ColorButton`,
    `FontButton`, `DatePicker` (with range mode), `Calendar` (range
    selection), `TimePicker`, `CheckList`, `SettingsRow`/
    `SettingsGroup`, `FileChooserButton`.
  - Feedback & overlays — `Dialog`, `Drawer`, `AlertDialog`,
    `Popover`, `Popconfirm`, `BottomSheet`, `ActionSheet`,
    `Toast`/`ToastHost`, `Banner`, `Disclosure`, `Separator`,
    `Switch`, `ProgressBar`, `NotificationCenter`, `UpdatePrompt`,
    `CookieBanner`, `EmptyState`, `Skeleton`, `ResultPage`,
    `Watermark`, `Splash`, `Tour`, `Wizard`, `HoverCard`, `Pip`,
    `FloatButton`/`BackTop`, `PullToRefresh`, `SwipeActions`,
    `Lightbox`.
  - Status, media & instruments — `Battery`, `SignalStrength`,
    `StatusDot`, `StackLight`, `AlarmPanel`, `Gauge`, `Compass`,
    `Thermometer`, `Odometer`, `LcdNumber`, `LedMatrix`,
    `DigitalClock`, `AnalogClock`, `Countdown`, `CountdownRing`,
    `Stopwatch`, `TickerTape`, `Statistic`, `MediaControls`,
    `NowPlaying`, `Playlist`, `Equalizer`, `VuMeter`, `Tuner`,
    `Metronome`, `StepSequencer`, `PadGrid`, `PianoKeys`,
    `Fretboard`, `Joystick`, `XYPad`, `Captions`, `Volume`,
    `Marquee`, `SplitFlap`.
  - Communication, conference & app idioms — `ChatInput`,
    `MessageList`, `CommentThread`, `TypingIndicator`, `Presence`,
    `AttendeeList`, `BreakoutRooms`, `WaitingRoom`, `VideoGrid`,
    `CallControls`, `Poll`, `ReactionBar`, `EmojiPicker`, `Avatar`,
    `AvatarGroup`, `Badge`, `Image`, `Chip`, `Link`, `Kbd`,
    `KeyboardShortcuts`, `CommandLink`, `SplitButton`, `SpeedDial`,
    `Copyable`, `Anchor`, `Card`, `CardDeck`, `GroupBox`,
    `Accordion`, `ExpanderRow`, `Carousel`, `PipsPager`,
    `PricingTable`, `HeroHeader`, `ReleaseNotes`, `Ticket`,
    `SocialCard`, `Attachment`, `DownloadItem`, `DevicePicker`,
    `ClipboardHistory`, `ThemePicker`, `About`, `RatingSummary`,
    `Quadrant`, `WorldClock`, `UnitConverter`, `Weather`,
    `WeekView`, `QrCode`, `Barcode`, `ChessBoard`, `ChessClock`,
    `Flashcard`, `ScratchCard`, `Confetti`, `RubberBand`, `CropBox`,
    `Magnifier`, `Viewport`, `Minimap`, `Crosshair`, `Ruler`,
    `CurveEditor`, `GradientEditor`, `InkCanvas`, `ImageViewer`,
    `Filmstrip`, `Coverflow`, `PageFlip`, `SplitView`, `AspectFrame`,
    `Clamp`, `ScrollIndicator`, `ResizeHandle`, and `PerfOverlay`
    (developer FPS/frame-time HUD with budget line).
- **Native service crates** — five new abstraction crates, four of
  them pairing a safe abstraction (scripted test backends;
  `platform`-off defaults degrade to honest stubs reporting
  `Cancelled`/`Unsupported`/no-op) with an opt-in `platform`
  feature backed by a sibling `-platform` crate — the same split as
  `martensite-clipboard`:
  `martensite-dialog`/`martensite-dialog-platform` — open,
  multi-open, save, and pick-folder sheets (NSOpenPanel via
  `osascript`, WinForms via PowerShell, zenity/kdialog on Linux);
  `martensite-notify`/`martensite-notify-platform` — OS
  notifications (AppleScript `display notification`, `notify-send`,
  PowerShell toast); `martensite-print`/`martensite-print-platform`
  — printer enumeration and job submission (CUPS `lp`/`lpstat` on
  macOS/Linux, PowerShell `Get-Printer`/`Out-Printer` on Windows);
  `martensite-share`/`martensite-share-platform` — share-sheet and
  reveal-in-folder (`open`/`open -R` on macOS, `xdg-open`/`gio` on
  Linux, `explorer`/`start` on Windows); `martensite-persist` —
  key-value settings/state persistence (JSON file store, memory
  store, per-OS config dirs; needs no platform pair).
- **`martensite-webview` + facade `WebView` widget** —
  embedded-webview surface contract (`WebViewCommand`,
  `WebViewEvent`, `WebViewState`, `WebViewHost`) plus
  `SimulatedWebView`, a deterministic in-process engine that runs
  the full load lifecycle for tests, previews, and headless.
  `martensite-webview-platform` supplies the hosts expressible
  without engine FFI — `FetchWebView` (real `curl` fetches with
  `<title>` extraction and retained body) and
  `SystemBrowserWebView` (OS-browser handoff) — implementing
  `WebViewHost` directly, so `WebView::native()` works against real
  network/OS integration while a true embedded engine
  (WKWebView/WebView2/WebKitGTK) remains future work.
- **`martensite-pdf` + facade `PdfView` widget** — document/raster
  contract (`PdfDocument`, `PdfProvider`, `PdfSource`,
  `PdfPageBitmap`) with `BlankPdfDocument`, a procedural N-page
  backend that rasterizes real pixels for tests; the `platform`
  feature adapts `martensite-pdf-platform`, which rasterizes through
  the host's PDF CLIs — poppler `pdftoppm`/`pdfinfo` or mupdf
  `mutool` — so real documents render without linking a PDF engine.
- **Gesture recognizer** — `martensite-window`'s `GestureRecognizer`
  consumes raw `PointerEvent`s (per-finger `PointerId`/
  `PointerKind`) in parallel with normal dispatch and emits
  `Gesture::{LongPress, Swipe, Pinch}` deltas. Passive — it never
  consumes events; time is caller-supplied for determinism; pinch
  pairs are touch-only and baselines re-anchor on finger-set
  changes.
- **IME preedit pipeline** — `WidgetEvent::ImePreedit` carries the
  in-flight composition and caret byte-range;
  `EventRouter::dispatch_ime_event` maps the normalized `ImeEvent`
  stream (winit `Commit`/`Preedit`, lifecycle variants dropped) to
  the focused widget. `TextInput` and `TextArea` store the
  composition, paint it underlined at the caret, and clear it on
  commit, empty preedit, or focus loss; the dashboard's
  main/subwindow loops forward `WindowEvent::Ime` through
  `ime_event_for_winit`.

### Changed

- `Tabs` gains the universal tab-bar triad — a trailing close
  affordance (plus browser-style middle-click) that parks
  `take_close_requested` for the app to honour or veto via
  `close_tab`, drag-to-reorder with `take_moved` notifications, and
  a wheel-scrollable strip that switches to natural widths on
  overflow (the scroll offset applies at `child_bounds` read time,
  so no relayout is needed).
- `Spinner` gains active gating, speed, thickness, and an optional
  label.
- `industrial_dashboard` inspector drawer now dogfoods the new
  facade widgets: a carded `SettingsGroup` exercising `Segmented`,
  `SpinBox`, `Rating`, and `KeyCapture` as `SettingsRow` trailing
  editors; `StatusDot` + `LogView`; `BulletChart`, `Spectrum`,
  `Waveform`, and `XYPad`; and the HMI pass — Environment
  (`Thermometer` + `Battery`), Alarm bus (`VuMeter` + `Equalizer`),
  Shift clock (`DigitalClock`), Pressure (`StripChart`), and Console
  (`Terminal`) disclosures.

### Fixed

- `ScrollView::relayout_content` hardcoded `scale: 1.0` in its
  `LayoutContext` — content laid out at a different scale than `paint`
  emitted it, so popup rows and their text collided at HiDPI.
- `Dropdown`/`ScrollView` `measure` called `f32::clamp` with
  `min > max` on zero-constraint probes (e.g. popup measured before its
  viewport is set) — a hard panic in the windowed app.
- `Dropdown` popup measured viewport-wide (options reported
  `max_size.x` as desired width) and showed a phantom horizontal
  scrollbar over the last row; it now sizes to the widest option.
- `industrial_dashboard`: `OverlayLayer::set_viewport` was never
  called, so popups resolved against a zero viewport; the app also
  painted the overlay a second time after `build_paint_list` (which
  already appends it), producing covered-text and self-overlap audit
  findings plus visibly corrupted glyphs.
- `industrial_dashboard` theme dropdown commits were stomped by the
  signal→widget reconcile; `Toolbar::tick` now tells a popup commit
  from an external `theme_sel` write via a last-observed index.
- Shipped `default_light`/`default_dark` token values that failed the
  project's own paint audit on their surfaces (pastel chromatics,
  too-dim borders/secondary text) retuned to WCAG-safe values.
- `industrial_dashboard` toolbar band/slot `Rect::new` calls passed
  corner coordinates as width/height (the constructor takes
  `(x, y, w, h)`), misplacing the strip and its controls.
- `Text` widget `font_size`/`line_height` were documented as logical
  but never scaled — at HiDPI a `16.0` font emitted 16 device px. Both
  are now multiplied by `LayoutContext::scale` before shaping, matching
  the docs and every other facade widget.
- `Button`/`CheckBox`/`TextInput` advertised `Action::Focus` but never
  declared `NodeFlags::FOCUSABLE`, so the `FocusManager` rejected every
  focus request — a standalone `TextInput` could not receive
  `ImeCommitted` at all. All three now declare the flag in `layout`.
- `Tabs::measure` `clamp` panic on small-constraint probes (same class
  as the `Dropdown`/`ScrollView` fix); `TooltipBubble` measured an
  unscaled `24px` height; `RadioGroup` used an unscaled `16px` row gap;
  `Slider` painted an unscaled thumb stroke; `CheckBox::measure`
  reported box-only width, letting tight parents clip the label.
- `OverlayLayer::paint` took `scale` as a parameter while
  `layout_pass` read the stored factor — a dual-source footgun. It now
  uses `self.scale_factor` for both, and `place()` scales the
  anchor-gap/pointer-offset constants into device px.
- `OverlayLayer::set_viewport`/event-position/`bounds` docs claimed
  "logical pixels" for what is actually the arena's device-pixel space;
  `WidgetArena::set_scale_factor` now documents the required relayout.
- `publish.yml`: `martensite-theme` now precedes `martensite-core` in
  the publish order — the new `core → theme` dependency edge would have
  failed `cargo publish -p martensite-core` on a fresh version.
- `Button` label painted ~3px low — `DrawText` positions by the text
  run's top edge (both backends), not baseline as the comment claimed;
  the label rect is now centered within the face.
- `viewport_showcase`: AppKit/winit cross-thread deadlock that left the
  window invisible (ready-waker now signals via `EventLoopProxy`
  instead of a synchronous off-main `request_redraw`); demo text now
  renders real glyphs through `shape_text` + `DrawGlyphRun` instead of
  `DrawText`'s rectangle approximation.
- `publish.yml`: Unix archive step used a relative second `tar -C`
  (resolved against the first `-C` directory), failing all five Unix
  binary legs on `v0.18.0`; added a `binaries_tag` repair dispatch to
  attach archives to an existing release.
- `ScrollView::sync_scroller` stranded the rubber-band scroller
  out-of-bounds when a wheel/keyboard/programmatic scroll interrupted
  a live spring-back (`drag` without `release` — the spring was
  consumed, `update` no-opped, `is_settled` never tripped → stuck
  stretch). It now re-arms `release(0.0)` when the drag leaves
  residual overshoot, same fix as `GridPanel::sync_band`.
- `OverlayLayer::dispatch_event` swallowed every non-`Escape` key,
  so popup widgets' keyboard arms were dead code (arrows moved the
  focused widget *behind* an open menu). Non-`Escape` key events are
  now offered to the topmost popup's content first; `Ignored` falls
  through to the focused arena widget as before, so combobox
  typeahead keeps working.
- `FocusManager` gained `apply_tab` — the turnkey counterpart of
  `tab` that performs the full validate/move/dispatch transition.
  The dashboard's Tab handler previously paired `tab` with
  `apply_focus_request` — a silent no-op, since `tab` commits
  `current_focus` before returning and the follow-up request then
  saw `prev == next` and dispatched nothing: panels never lit their
  focus rings and the previously focused widget kept its focused
  visuals.
- `Dropdown` and `Tooltip` only consulted their anchor at open time,
  so a resize, scale change, or dock rearrange left the popup
  stranded at the stale position. Both now track the last-applied
  anchor and call `OverlayLayer::set_anchor` when it changes,
  guarded on `OverlayAnchor`/`Rect` equality so a settled popup
  never re-marks layout.
- `industrial_dashboard`: `panel_chrome` emitted the hairline/focus
  ring before the panel painted its content, so full-width bands
  (grid header, row fills, scrollbars) overwrote the outline edge
  segments. The outline is now split into `panel_border`, emitted at
  the end of each panel paint.
- `industrial_dashboard`: grid rows straddling the top clip edge
  still emitted glyph runs that painted nothing (each also earned a
  spurious contrast check), and a panel squeezed by dock
  rearrangement stacked all five y-axis labels into an overlapping
  pile. Rows now skip text whose glyph band sits fully above the
  clip, and the telemetry axis keeps only labels whose bands clear
  each other.
- Shaped labels painted through `paint_label` had no clip — an
  over-long value spilled past its container. `paint_label_clipped`
  wraps `paint_label` in `push_clip`/`pop_clip` and is applied to
  every fixed-chrome label (toast, banner, dialog, drawer,
  disclosure, dropdown face + options, tabs, switch, checkbox,
  radio, button, tooltip); `TextInput` clips its run to the face
  shape and scrolls horizontally to keep the caret visible; `Text`
  clips glyph runs to the allocated rect so unbreakable strings
  cannot overflow layout.

## [0.18.0] - 2026-09-16

### Added — v0.18.0: Production Hardening & Dogfooding

- **API surface audit + freeze tooling** — `scripts/api_surface_audit.py`
  machine-enumerates the public API of all 33 publishable crates into
  `docs/API_SURFACE_AUDIT.md` (1,605 nameable items: 1,177 stable / 289
  experimental / 139 vendored). Re-export aliases inherit the strictest
  stability tier along both the spelled path and the resolved canonical
  target. `docs/API_FREEZE_AUDIT.md` rewritten for v0.18.0;
  `docs/DEPRECATION_POLICY.md` documents the notice/deprecation/MSRV
  (1.89.0) rules and the post-1.0 `unstable-*` gating convention.
- **`cargo-semver-checks` in CI** — per-crate matrix over the 30
  non-vendored publishable crates, comparing against the crates.io
  baseline with `--default-features` (the tool's
  all-features-except-unstable heuristic would otherwise require
  FFmpeg/libva system libraries). Advisory while `version == baseline`;
  blocking once the release bump lands (release PRs, tags, publish gate).
- **Wayland clipboard backend** (`martensite-clipboard-platform`) —
  `wl-copy`/`wl-paste` subprocess backend selected automatically when
  `WAYLAND_DISPLAY` names a live socket (X11/XWayland fallback
  otherwise). Every subprocess invocation is bounded: stdin writes run
  on a helper thread, stdout is drained concurrently, children are
  killed and reaped on timeout. Compile-verified on Linux; runtime
  verification is CI-only (see §7 descope register in the milestone doc).
- **Version-surface automation** — `scripts/bump-version.sh` syncs every
  version-bearing surface (manifests, workspace deps, excluded
  manifests, README/docs/`lib.rs` doc snippets, CHANGELOG, Cargo.lock);
  `scripts/check-version-consistency.sh` verifies them in CI. Initial
  run caught and repaired 22 stale install snippets.
- **Prebuilt `cargo-martensite` binaries** — the `release-binaries` job
  in `publish.yml` builds per-target archives (macOS x86_64/aarch64,
  Windows x86_64/aarch64-experimental, Linux x86_64/aarch64 GNU,
  x86_64 musl) with SHA-256 checksums and license files, attaches them
  to the GitHub Release, and `verify-release-assets` fails the pipeline
  if any non-experimental asset is missing.
- **Workstation dogfooding demo** — `examples/industrial_dashboard`
  exercises reactive signals/memos, theme, widget arena, layout,
  docking, 1M-row virtualized data table, mock-NV12 media view, charts,
  code editor, focus management, shell backdrop, and devtools HUD
  against real public APIs.
- **Competitive benchmark baselines** — `benches/bench_suite` gains
  `competitive_layout_1k`, `competitive_signal_fan_out_200`,
  `competitive_text_shaping`, and `competitive_virtualized_scroll_1m`
  groups; `docs/BENCHMARKS.md` publishes results with competitor
  figures honestly labeled as internal estimates.
- **Facade & ergonomics fixes from dogfooding** — `martensite::{blessed,
  shell, devtools}` crate aliases; widened prelude (reactive runtime,
  theme types); `FocusManager::try_set_focus` (bool-returning variant of
  the silent `set_focus`); `KeyAction::from_key_name` adapter;
  shell backdrop material resolvers re-exported at the crate root.
- **Four tutorials** — `docs/tutorials/`: project setup, reactive state,
  custom widget, accessibility validation; verified against the
  v0.17.0/0.18.0 API.
- **New policy docs** — `VENDORED_FORKS.md` (re-sync cadence, patch
  discipline), `REPRODUCIBLE_BUILDS.md` (limitations stated honestly),
  `VERSION_UPDATE_SURFACE.md`, refreshed `MIGRATION_GUIDE_0x_to_1x.md`
  and `PLATFORM_SUPPORT.md` with per-platform executed-vs-descoped
  status.

### Changed

- **Publish order** — `martensite-blessed` now publishes before
  `martensite`: the `martensite::blessed` facade alias introduced a real
  dependency edge (caught by council review).
- **Vello CPU engine hardening** (`martensite-vello`) — the three
  production `todo!()` panic paths are now `Result`-based errors
  (`Error::UnsupportedCpuShaderBinding`); CPU indirect-dispatch buffers
  are size-checked; CPU clear ranges are bounds-checked.
- **Test sleeps eliminated** — `martensite-clipboard` and
  `martensite-devtools::tracy` fixed sleeps replaced with bounded
  polling.
- **Windows font-fallback** — `martensite-font-fallback` updated for the
  `windows` 0.61 DirectWrite API and rejoined the Windows build;
  `martensite-text-reference` remains excluded (publish=false
  Pango/Cairo oracle crate).
- **Performance gates in CI** — hot-reload `<350 ms`, Tracy overhead,
  docking/rubber-band/theme-transition zero-alloc, and layout regression
  gates now run in the `performance-gates` job under
  `MARTENSITE_STRICT_BENCH=1`.

### Verification

- Web playwright gate **executed** (headless Chromium 140): startup,
  GPU backend decision, a11y mirror, aria-live announcement.
- iOS simulator gate **executed** (`simctl spawn`, iPhone 17 Pro /
  iOS 26.4): real UIView subclassing, AccessKit element export.
- Android runtime **descoped**: no GameActivity APK harness; AVD failed
  to boot. Compile-verified only.
- 48h fuzz soak, VAAPI runtime decode, Windows MF/DXGI runtime decode,
  and non-Apple 4K120 formally descoped for this milestone — see the
  milestone spec §7 register. Claims are downgraded, not hidden.

### Fixed

- Wayland clipboard `wl-copy` deadlock: stdin was never closed before
  `wait()`, hanging every clipboard write; now taken, written on a
  helper thread, and dropped before the bounded wait.
- API audit misclassified 78 re-export aliases as stable (experimental
  canonical targets); alias tier inheritance corrected.
- Docs: `HotNode` intra-doc link, `PointerKind::Pen` phantom variant,
  nonexistent `--port` dev-server flag, fabricated competitor citations.

## [0.17.0] - 2026-09-15

### Added — v0.17.0: Platform Expansion

- **AV1 hardware decode via VideoToolbox** (macOS,
  `decoder-videotoolbox`) — since CoreMedia has no
  `CMVideoFormatDescriptionCreateFromAV1ParameterSets`, the `av01`
  format description is built with `CMVideoFormatDescriptionCreate`
  plus a `SampleDescriptionExtensionAtoms` dictionary carrying the
  `AV1CodecConfigurationRecord` as an `av1C` atom (the FFmpeg/
  WebKit/Chromium path). `decoder::av1` parses low-overhead OBUs and
  sequence headers, synthesizes `av1C` in-band when `codec_config` is
  absent (bounded deferred buffer), and propagates colour signalling
  into `ColorPrimaries`/`TransferFunction`/`YCbCrMatrix`/
  `FullRangeVideo` extensions so HDR streams surface `HdrSideData`.
  Samples are `av01` temporal units (low-overhead OBU format).
  Verified on Apple M4: 4K120 AV1 decodes through VideoToolbox
  hardware — 1800/1800 frames at 120.1 fps, 0.000% loss.
- **APG widgets + overlay layer** (`martensite`, `martensite-core`) —
  Slider, RadioGroup/option, Dropdown/ListBox, ScrollView + scrollbars,
  Tabs, and Tooltip widgets with ARIA APG semantics; `OverlayLayer`
  arena-owned popup layer integrated into event routing, paint, and the
  AccessKit tree. `Widget::tick(Duration)` frame hook drives
  time-dependent widget state (tooltip hover delay, scroll decay);
  `WidgetArena::tick` + `MartensiteAccessBridge::tick` are the
  production entry points. AT actions now reach virtual internal
  children and overlay popup nodes via `ActionTarget::{Arena, Internal,
  Overlay}`; incremental `TreeUpdate`s emit popup open/close.
  `FocusManager::apply_focus_request` performs focus transitions with
  `FocusLost`/`FocusGained` dispatch.
- **wasm32-unknown-unknown web target** — `martensite-window`,
  `martensite-wgpu`, `martensite-text`, `martensite-clipboard`,
  `martensite-dnd`, `martensite-access` and the umbrella `martensite`
  crate compile for wasm. `WebBackend` selects WebGPU → WebGL2 → CPU.
  `WebA11yBridge` (`martensite-access::web`) mirrors the AccessKit tree
  into a hidden DOM with reparent-safe updates, shared aria-live
  announcements, and DOM focus mirroring. `examples/web` ships a
  trunk-based demo + `MARTENSITE_WEB_BROWSER=1` playwright gate.
- **iOS target** — `aarch64-apple-ios` + `-sim` support across
  window/wgpu/access crates; Metal-only backend selection; safe-area
  accessors; winit 0.31 UIKit lifecycle + IME wrappers; `PointerId`
  widened to `u64` with `PointerKind` (touch ids offset to avoid
  colliding with the mouse's primary id). New
  `martensite-access-platform` crate isolates the `accesskit_ios`
  `SubclassingAdapter` FFI; `examples/ios_demo` is a staticlib demo
  shell; env-gated simulator test (`MARTENSITE_IOS_SIM_TESTS=1`).
- **Android target** — `aarch64-linux-android` support; GameActivity
  (not NativeActivity) backend; `accesskit_android`
  `InjectingAdapter` via `martensite-access-platform` (JNI confined to
  the whitelisted crate); Vulkan-first with GLES fallback; surface
  destroy/recreate lifecycle; `docs/android-packaging.md` packaging
  guide; env-gated on-device test (`MARTENSITE_ANDROID_DEVICE=1`).
- **Time-travel debugger** (`martensite-devtools`, feature
  `devtools-timemachine`) — hybrid command-ledger + snapshot replay:
  `TimeMachine` checkpoints arena + registered `Clone` source signals,
  restores the deepest checkpoint and replays journaled ops forward;
  journal suppression during replay; bounded `SourceJournal` ring with
  generation counter; widget-factory reconstruction for missing
  widgets; `HistoryGap` errors when replay crosses a pruned region —
  replay is fail-loud, never silently divergent; VirtualClock
  determinism tests.
- **`target-checks` CI job** — `cargo check` for wasm32 (ubuntu),
  ios-sim (macos) and android (ubuntu + NDK) on every push/PR.

### Changed

- `martensite-accesskit-winit` adapter constructors take
  `&dyn ActiveEventLoop`/`&dyn Window` (winit 0.31 hands out
  trait objects) — signature change on all platforms.
- `PointerEvent` gained a `kind: PointerKind` field; `PointerId` is
  `u64`. Both are breaking API changes.

## [0.16.0] - 2026-09-13

### Added — v0.16.0: Hardware Media Pipeline

- **`VideoDecoder` trait** in `martensite-media` — the producer-side
  decode contract (`init`/`send_packet`/`try_recv_frame`/`end_of_stream`/
  `flush`/`negotiated_format`/`hdr_metadata`/`stats`), object-safe for
  `dyn VideoDecoder` use in widgets, with `Send + Sync` bounds. Wire
  types (`VideoCodec`, `EncodedPacket`, `DecodedFrame`, `DecoderConfig`,
  `DecodeStats`, `HdrSideData`, `DecodeError`) live in
  `martensite-media-platform` so platform backends can implement without
  a dependency cycle; `martensite-media` re-exports them and provides
  the trait impls plus a `MockDecoder` with configurable reorder
  latency, keyframe gating, and EOF drain semantics.
- **Platform decoder backends** in `martensite-media-platform`, each
  behind a `decoder-*` cargo feature (default build unaffected):
  - `videotoolbox` (macOS) — `VTDecompressionSession` →
    `HardwareHandle::IoSurface`; accepts `avcC`/`hvcC` extradata with
    length-prefixed AUs or bare descriptions for deferred Annex-B;
    bounded async output queue (`decode_ahead`); HDR signalling read
    from `CMFormatDescription` extensions.
  - `decoder-mf` (Windows) — Media Foundation `IMFTransform` +
    D3D11; exports `DxgiSharedHandle` or falls back to CPU readback;
    `COMMAND_DRAIN` end-of-stream.
  - `decoder-vaapi` (Linux) — `cros-libva` → `vaExportSurfaceHandle` →
    multi-plane `DmaBuf`; self-contained H.264 SPS/PPS/slice-header
    parser, EPB removal, avcC handling, and DPB reorder. Synchronous
    decode (`vaSyncSurface`) makes `end_of_stream` a no-op.
  - `decoder-ffmpeg` (anywhere FFmpeg is installed) — `ffmpeg-next`
    9.x software fallback → `HardwareHandle::CpuMemory`; NV12/P010
    output normalization through swscale; HDR side-data extraction
    (mastering display, content light, colour attributes); frame
    threading with opportunistic drains so libavcodec 5.x cannot drop
    the tail frame at `send_eof`.
- **Multi-plane hardware-surface import** — `HardwareHandle::DmaBuf`
  now carries `objects` + per-plane `{object_index, offset, stride}`
  entries (`DmaBufPlane`); `ImportTextureDescriptor::plane_index` +
  `for_plane()`; `import_external_planes()` returns `VideoTexture`
  with paired luma/chroma textures for NV12/P010. Windows DXGI import
  is implemented through wgpu-hal's Vulkan
  `texture_from_d3d11_shared_handle` (single-plane; NV12/P010 report
  `UnsupportedFormat` and fall back to `import_cpu_memory`; DX12
  cannot import D3D11 handles — documented limitation).
- **`HdrMetadata` + `Eotf`** in `martensite-media::hdr` — typed model
  (SDR/PQ/HLG, mastering-display volume, content-light levels,
  HDR10+ dynamic metadata) with conversion to/from `HdrSideData`.
- **`FrameQueue`** in `martensite-media::queue` — bounded PTS-ordered
  decode-ahead ring: last-buffer-drop under pressure, >1.5×-interval
  deadline skips, `drop_rate_pct()`/`cpu_utilization_pct(fps)`/
  `dispatch_nanos()` counters the acceptance gate reads.
- **`MediaView` decoder wiring** — `with_decoder`/`set_decoder`,
  `feed_packet`, `advance(now_nanos)` (drains the decoder into the
  queue, presents due frames, updates `VideoSurface`), `next_wait_nanos`,
  `drop_rate_pct`, `queued_frames`, `end_of_stream`.
- **wgpu HDR video pipeline** — `VideoPipelineUniforms::from_hdr_metadata`
  (EOTF flags SDR=0/PQ=1/HLG=2), HLG shader path, `video_texture_views`
  paired-plane plumbing, `process_video_texture`.
- **`martensite-media-test`** conformance suite — generic `VideoDecoder`
  contract tests, `decoded_frame_handle_classification`, queue
  integration, HDR propagation, real-decode tests on the checked-in
  320×240 Annex-B fixture (FFmpeg everywhere, VideoToolbox on macOS),
  noop-wgpu interop coverage, and `full_rate_4k120_gate`.
- **`docker/media-test.Dockerfile`** — Linux verification image
  (rust 1.95 + libva/ffmpeg/mesa/clippy): VAAPI compiles and its parser
  tests run against real libva, FFmpeg real-decode on libavcodec 59,
  noop-wgpu interop; `--device /dev/dri` on a Linux host exercises
  runtime hardware decode.
- **`scripts/generate-media-samples.sh`** — regenerates the contractual
  `*-4k120.bin` gate assets (60 s hardware-encoded H.264/HEVC, 15 s
  libsvtav1 AV1 in IVF) into `target/media-samples/`
  (`$MARTENSITE_MEDIA_SAMPLES` overrides).

### Verified

- **4K120 acceptance gate on Apple M4** — H.264 and HEVC present
  7200/7200 frames through VideoToolbox hardware at a wall-clock
  120.0 fps with 0.000% drops and ~0.015% dispatch CPU; the AV1 leg
  falls back to dav1d software (~119.8 fps; advisory only — no
  av1C→`CMFormatDescription` bridge exists in objc2-core-media 0.3.2).
  *(Superseded — see Unreleased: the `av1C` bridge now exists and the
  AV1 leg decodes through VideoToolbox hardware.)*

### Fixed

- `import_iosurface` now honours `plane_index` (was hard-coded to
  plane 0) and rejects out-of-range indices.
- `FfmpegDecoder::send_packet` drains completed frames after each
  accepted packet — libavcodec 5.x otherwise drops the final frame at
  `send_eof` when no mid-stream receive occurred.

## [0.15.0] - 2026-09-12

### Added — v0.15.0: Engine Showcase

- **`martensite-bevy`** (new, `publish = false`, excluded from the
  default workspace build) — host-mode Bevy viewport adapter: the
  host's `wgpu::Device`/`Queue` are injected via
  `RenderCreation::manual`, and Bevy renders into a Martensite-owned
  texture through `ManualTextureViews` +
  `RenderTarget::TextureView` for a true zero-copy composite. Bevy is
  pinned to git `rev = "5036d97"` (the wgpu-30 merge commit on bevy
  main; released 0.19.x ships wgpu 29).
- **`martensite-godot`** (new `cdylib`, `publish = false`, excluded
  from the default workspace build) — Godot 4 GDExtension viewport
  under an explicit copy-count honesty contract:
  - Tier 1 (shipped): `texture_get_data_async` readback → transport →
    `queue.write_texture` — one GPU→CPU copy plus one CPU→GPU upload,
    measured and published.
  - Tier 2 (`godot-gpu-copy` feature, experimental): shared-texture
    `CompositorEffect` blit — one GPU→GPU copy. True zero-copy
    requires upstream Godot patches (documented in ADR-0035).
- **`examples/viewport_showcase`** — Bevy 3D scene and Godot viewport
  side-by-side inside a Martensite window with native shell chrome.
- **`GpuContext` shared fields + `for_surface`** in `martensite-wgpu` —
  `Instance`/`Adapter`/`Device`/`Queue` exposed as `Arc`s suitable for
  `RenderCreation::manual` injection; `GpuContext::for_surface`
  requests a presentation-capable adapter for a given surface.
- **`Engine::on_event` / `EngineEvent` input seam** in
  `martensite-engine-bridge` — surface-local pointer, button, key,
  scroll, text, and focus events delivered to bound engines.
- **`ExternalEngines::unbind` / `forward_event`** in `martensite` —
  remove a surface→engine binding and route `EngineEvent`s to the
  bound engine (panicking producers are quarantined, matching the
  frame-path contract).
- **ADR-0034** (Bevy `RenderCreation::Manual` device injection) and
  **ADR-0035** (Godot readback honesty) recorded under `docs/adr/`.
- **CI**: new `adapters` job checks/clippy/tests the three
  workspace-excluded manifests on main/tag pushes and publish gates
  (skipped on pull requests to keep PR CI fast).

## [0.14.0] - 2026-09-12

### Roadmap re-scope (post-v0.13.0 competitive analysis)

- The v0.14.0 "Engine Embedding & Media" milestone was split into four
  milestones after competitive feature-coverage research against
  egui 0.35, iced 0.14, Xilem/Masonry, Floem, Vizia, Slint 1.16,
  Makepad, GPUI, and Dioxus:
  - **v0.14.0 External Surface Foundation** — generic external-texture
    widget + `martensite-engine-bridge` protocol (same-device
    zero-copy composite; ADR-0033 host-mode decision).
  - **v0.15.0 Engine Showcase** — `martensite-bevy` host-mode viewport;
    `martensite-godot` GDExtension (readback path; true zero-copy
    requires upstream Godot patches).
  - **v0.16.0 Hardware Media Pipeline** — platform decoder backends
    (VideoToolbox / Media Foundation / VAAPI) feeding the v0.8.0
    zero-copy surface import; 4K120 frame-drop gate.
  - **v0.17.0 Platform Expansion** — widget breadth (slider, radio,
    dropdown, scrollview, tabs, tooltip), wasm32 + iOS + Android
    targets, hybrid command-ledger time-travel debugger.
- New specs: `docs/milestones/v0.14.0-external-surfaces.md`,
  `v0.15.0-engine-showcase.md`, `v0.16.0-media-pipeline.md`,
  `v0.17.0-platform-expansion.md`; new `docs/adr/ADR-0033`.
- Updated `docs/milestones/INDEX.md`, `docs/ROADMAP.md`,
  `docs/PLATFORM_SUPPORT.md`, `docs/specs/*`, `WORKING_ON.md`,
  `docs/research/ARCHITECTURE_BLUEPRINT.md` (§10.1 amendment).

### Added — v0.14.0: External Surface Foundation

- **New `martensite-engine-bridge` crate** — the producer/consumer
  protocol for external GPU content:
  - `Engine`/`Frame`/`FrameSync`/`EngineContext`/`Viewport` traits and
    types for external renderers.
  - `SurfaceRing` two-slot mailbox ring (`acquire` → `mark_ready` →
    `take_front` → `release`) with `BridgeRegistry`/`BridgeHandle`
    shared lifecycle, ready-event wake channel, and `FrontFrame`
    atomic snapshot accessor.
  - `MockEngine` + `CpuFrame`/`TextureFrame`/`NativeFrame` test
    utilities; zero unsafe code.
  - Per-slot frame payloads: `mark_ready_frame`/`mark_ready_full`/
    `mark_ready_cpu` publish `Frame` + optional `CpuFrame` into the
    ring; `front_frame`/`front_cpu_frame` accessors;
    `set_viewport`/`viewport` for widget→producer sizing.
- **`PaintCommand::External`** in `martensite-render` — ordered
  external-surface marker carrying `surface_id`, destination rect, and
  clip rect; `PaintList::segments()`/`has_external()`/`push_external()`
  split a paint list into `PaintSegment::Commands`/`External` spans.
  Vello emits no scene geometry for markers; TinySkia draws a
  deterministic checkerboard placeholder for the CPU fallback path.
- **`WgpuHost` external composite pipeline** in `martensite-wgpu`:
  - `register_texture`/`composite` draw producer `wgpu::Texture`s
    directly into the frame target — zero GPU copies.
  - Shared dynamic-offset rect-uniform buffer (128 slots/frame) so
    every composite draws its own destination rect.
  - sRGB-aware pipelines: pass-through on `*Srgb`/float targets,
    in-shader `linear_to_srgb` on unorm non-sRGB targets; straight- and
    premultiplied-alpha entry points.
  - `composite_front` consumes the bridge ring end-to-end:
    `take_front` → sample the published frame's texture → caller
    releases the slot after `queue.submit` — the two-slot mailbox is
    enforced so producers never write the texture being sampled.
- **Segmented `RenderOrchestrator` dispatch** — each command span
  renders to its own offscreen `Rgba8Unorm` texture; a single ordered
  encoder clears the frame and composites all segment blits and
  external surfaces in paint order. Vello segment blits premultiply
  in-shader (Vello stores straight-alpha), preserving byte-parity with
  the direct-dispatch convention.
- **`ExternalEngine` widget** in `martensite` — retained leaf widget
  (the `PaintCallback` primitive) with `poll_frame()` → `FramePoll`
  damage signaling, `VideoFit`-compatible scaling, `record_paint`
  marker emission, and `Role::Image` accessibility; exported via
  `widgets::external` and the prelude.
- **`ExternalEngines`** — the app-loop integration point: binds
  `(BridgeHandle, SurfaceId, Engine)` triples; `render_frame` drives
  pull engines at the stored `Viewport`, `drain_ready` reports surfaces
  needing redraw, `drain_released` calls `Engine::release` per
  composited token.
- **CPU fallback wired** — the orchestrator's CPU path composites the
  ring's `CpuFrame` over the placeholder via
  `TinySkiaBackend::composite_rgba_frame` (nearest-neighbor source-over
  blit), and still takes/releases the slot so the producer's ring keeps
  cycling.
- **Publish-hardening (council audit)**:
  - `SurfaceWrapper` now defaults to `PresentMode::Fifo` per the spec;
    `PresentModePreference::LowLatency` opts into the
    `Mailbox → FifoRelaxed → Fifo` chain for streaming surfaces.
  - `WgpuHost` public API uses `SurfaceId` consistently (previously raw
    `u64`); `register_texture` validates `TEXTURE_BINDING` + filterable
    format and returns `UnsamplableTexture` instead of failing at draw
    validation.
  - `composite_front` takes `&BridgeHandle` and holds the registry lock
    only for ring bookkeeping — the frame payload is moved out via
    `take_front_frame` so producers are never blocked during the GPU
    composite.
  - `FrameSync`/`NativeFrame` marked `#[non_exhaustive]`; dma-buf
    `stride`/`offset` widened to `u64` to match the `wgpu_hal` import
    signatures.
  - `ExternalEngines::bind` rejects duplicate `(registry, surface)`
    bindings (`BindError::DuplicateBinding`); `drain_ready` dedupes
    registries in O(n) via `BridgeHandle::registry_id`.
  - `u32` overflow fixes in `CpuFrame` byte-length math; CPU blit inner
    loop hoisted to multiply-by-inverse.
  - `Engine` documents the trusted-producer panic contract (the
    workspace `panic = "abort"` release profile means producer panics
    abort the host).
- **Fixed (pre-existing)**: the GPU `render_to_surface` path no longer
  dispatches Vello directly into the surface texture — typical
  surfaces are `*Srgb` and lack `STORAGE_BINDING`, so the direct
  dispatch failed validation at runtime. All surface frames now go
  through the offscreen segment + composite path.
- **Fixed (pre-existing)**: broken `serde::*` intra-doc links in
  `martensite-blessed` and `martensite_render`/`render_hud` links in
  `martensite-devtools` that failed `cargo doc` without
  `--all-features`.
- **Round-2 audit hardening**:
  - `SurfaceId` moved to `martensite-core` and is now the typed
    identifier end-to-end — `PaintCommand::External` and
    `PaintSegment::External` carry `SurfaceId` instead of raw `u64`.
  - Ring lifecycle: mailbox-overwritten ready frames now push their
    token to `released` (previously producers leaked per-token
    resources); `SurfaceRing::force_release`/`reclaim_stalled` +
    `BridgeRegistry` equivalents recover slots from stalled producers;
    `released`/`ready_events` queues are watermark-bounded.
  - Payload validation: `set_frame`/`set_cpu_frame` reject dimensions
    above `MAX_FRAME_DIM` (16384) and `CpuFrame`s whose pixel length
    doesn't match `w*h*4` via `BridgeError::InvalidPayload`.
  - `ExternalEngines` wraps every `Engine` call in `catch_unwind` and
    quarantines panicking producers; `ExternalEngine::drop` unregisters
    its surface.
  - Frame-loop wiring: `BridgeRegistry::set_ready_waker` +
    `BridgeHandle::set_ready_waker` implement the spec's
    `notify_frame_ready` → dirty/`request_redraw` hook;
    `RenderOrchestrator::set_pre_present_notify` invokes the app's
    `Window::pre_present_notify` before `present`; the CPU fallback path
    now asks engines for `to_pixmap(token)` through
    `set_cpu_frame_resolver`/`ExternalEngines::cpu_frame_for`;
    `ExternalEngines::drive_frame` combines `render_frame` +
    `drain_ready`; `FramePoll::{needs_layout, needs_redraw}` convenience
    methods; `ExternalEngine` gained `with_aspect_ratio`/
    `explicit_aspect_ratio`/`effective_aspect_ratio` matching
    `MediaView`.
  - Efficiency: per-segment `TextureView` + `BindGroup` are cached in
    the segment pool (keyed on target sRGB-ness, rebuilt on resize/host
    recreation) instead of allocated every frame.
  - `martensite-shell` gained a `README.md`; `martensite-render`/
    `martensite-wgpu` READMEs bumped to 0.14.0 with corrected API
    examples; `VkSemaphoreFd` gained a `stage` field for the HAL wait
    signature; `CompositeTarget`, `TakenFrame`, and
    `PresentModePreference` re-exported at the `martensite-wgpu` root.
  - `examples/engine_embed` end-to-end demonstration of the
    producer→ring→composite loop (drive_frame → ready events →
    request_redraw → pre_present_notify → present).

### Published Crates

31 crates published to crates.io in dependency order, including the
new `martensite-engine-bridge` (external-surface producer/consumer
protocol) plus `martensite-core`, `martensite-reactive`,
`martensite-macros`, `martensite-host`, `martensite-layout`,
`martensite-render`, `martensite-theme`, `martensite-media-platform`,
`martensite-media`, `martensite-wgpu`, `martensite-cosmic-text`,
`martensite-text`, `martensite-font-fallback`,
`martensite-accesskit-winit`, `martensite-access`, `martensite-shell`,
`martensite-window`, `martensite-focus`, `martensite-clipboard-platform`,
`martensite-clipboard`, `martensite-dnd`, `martensite-test`,
`martensite-motion`, `martensite-history`, `martensite-l10n`,
`martensite-assets`, `martensite-devtools`, `martensite-plugin`,
`martensite`, and `martensite-blessed`.

## [0.13.0] - 2026-09-11

### Added — v0.13.0: Modern Shell & Platform

- **New `martensite-shell` crate** with cross-platform backdrop
  abstraction:
  - `BackdropMaterial` enum (None, Mica, MicaAlt, Acrylic, Transient,
    Vibrancy).
  - `BackdropController` trait with `Window` trait for raw window
    handle access. `set_material` now accepts `&dyn Window`.
  - `StubBackdropController` for platforms without system material
    support.
  - `BackdropMode` for surface alpha negotiation (Opaque vs
    Transparent).
  - `VibrancyMaterial` enum for macOS-specific material selection.
  - `SnapLayout` cross-platform snap layout abstraction.
- **Windows 11 backend** (`platform_impl/windows`):
  - Real DWM FFI: `DwmSetWindowAttribute` with
    `DWMWA_SYSTEMBACKDROP_TYPE` for Mica/MicaAlt/Acrylic/Transient.
  - `WindowsBackdropController` implementing `BackdropController` with
    real `HWND` from `Window::raw_handle()`.
  - `WindowsSnapLayout` reports snap-layout availability; support can be
    toggled externally based on DWM backdrop capability. A native
    `ISnapLayouts`/`IInspectable` probe requires the Windows App SDK and
    is deferred to a future milestone.
  - Falls back to `BackdropMaterial::None` on pre-Win11.
- **macOS backend** (`platform_impl/macos`):
  - Real `NSVisualEffectView` creation via `objc2` `msg_send!` FFI.
  - `MacosBackdropController` creates and configures
    `NSVisualEffectView` (material, blending mode, state) and adds it
    as a subview of the window's content view.
  - `vibrancy_to_ns_material` mapping for all vibrancy material types.
  - `AppearanceObserver` registers real
    `AppleInterfaceThemeChangedNotification` observer via
    `NSDistributedNotificationCenter` with `block2` callback.
  - `supports_liquid_glass()` checks OS version via
    `NSProcessInfo.operatingSystemVersion` (macOS 26+).
  - `NSGlassEffectView` preferred over `NSVisualEffectView` when the
    class is registered at runtime; an `EffectViewKind` tag ensures
    only class-appropriate selectors are sent (`setStyle:` /
    `setCornerRadius:` for glass, `setMaterial:` /
    `setBlendingMode:` / `setState:` for `NSVisualEffectView`).
  - `MacosBackdropController::reduce_transparency_enabled()` queries
    `NSWorkspace.accessibilityDisplayOptions` so callers can fall
    back to opaque content when Reduce Transparency is on.
- **Wayland backend** (`platform_impl/wayland`):
  - `WaylandBackdropController` (no system blur on Wayland).
  - `FractionalScale` for `wp_fractional_scale_v1` (1.5x DPI).
  - `FractionalScaleTracker` for compositor scale updates.
  - `physical_buffer_size()` for fractional-scaled buffer dimensions.
  - `CsdConfig` + `DesktopEnvironment` for CSD styling per DE.
  - `CsdHitTest` enum + `csd_hit_test()` function for CSD hit-testing.
  - `StatusNotifierItem` with real `zbus` D-Bus registration:
    `org.kde.StatusNotifierItem` interface, session bus connection,
    `RegisterStatusNotifierItem` call to `StatusNotifierWatcher`.
- **Theme system extensions** (`martensite-theme`):
  - 8 new `TokenKey` variants: `BackdropMaterial`,
    `BackdropTintOpacity`, `BackdropFallbackColor`, `CsdTitleBarHeight`,
    `CsdButtonRadius`, `CsdShadowBlur`, `CsdShadowColor`,
    `VibrancyMaterial`.
  - Default values for light and dark themes.
- **Surface alpha negotiation** (`martensite-wgpu`):
  - `BackdropMode` enum in `surface` module.
  - `SurfaceWrapper::configure` now accepts `BackdropMode` parameter.
  - `configure_opaque` convenience method for backward compatibility.
- **Render pipeline** (`martensite-render`):
  - `ClearMode` enum (Opaque, Transparent) for backdrop-aware clears.
  - `RenderBackend::render_with_clear` method with `ClearMode`.
  - `PaintList::push_blurred_rect` for CSD shadows and blur effects.
  - `PaintCommand::BlurredRect` variant.
  - CPU fallback (tinyskia) three-pass separable box-blur.
  - Vello GPU backend uses a real analytical Gaussian-blur
    rounded-rect shader (`Scene::draw_blurred_rounded_rect`) with
    `σ = radius/3` for visual parity with the CPU path.
- **Render orchestrator** (`martensite-wgpu`):
  - `RenderOrchestrator::backdrop_mode` /
    `set_backdrop_mode` accessors.
  - `RenderOrchestrator::render` derives the frame clear color from
    the active `BackdropMode` (transparent black for Transparent,
    opaque black for Opaque).
  - `RenderOrchestrator::configure_surface` applies the backdrop mode
    to both the orchestrator and the wgpu surface configuration in
    one call.
  - `SurfaceWrapper::backdrop_mode` accessor; device-loss recovery
    preserves the surface's existing backdrop mode.
- **Window crate extensions** (`martensite-window`):
  - `CsdController` for per-window CSD configuration.
  - `WindowEventOutcome::FractionalScaleChanged` for Wayland DPI.
  - `WindowEventOutcome::ThemeAppearanceChanged` for macOS.
- **winit** now enables the `wayland` feature alongside `x11`.

### Changed
- `martensite-wgpu` `SurfaceWrapper::configure` signature changed to
  accept `BackdropMode` (use `configure_opaque` for backward compat).
- `martensite-render` `RenderBackend` trait gains
  `render_with_clear` (old `render` method remains as default impl).
- `martensite-theme` `TokenKey` is now `#[non_exhaustive]` and gains 8
  new variants (existing match arms are unaffected).
- `martensite-shell` `BackdropMode` and `SnapLayout` are now
  `#[non_exhaustive]` for forward compatibility.
- `martensite-window` `WindowEntry::dpi()` no longer panics on
  adversarial input — falls back to 1.0 scale if the stored value is
  invalid.
- `martensite-window` `WindowManager::handle_window_event` now returns
  the validated/stored scale factor for `ScaleFactorChanged` events,
  not the raw platform value.

## [0.12.0] - 2026-09-10

### Added — v0.12.0: Blessed Widgets & Kinematics

- **1M-Row Virtualized DataGrid** (`martensite-blessed::data_table`):
  - Column sorting with `ColumnSort` (ascending/descending/none) and
    index-based `sort_by` that rebuilds only on sort change.
  - Row filtering with closure-based `RowFilter` predicates.
  - Range selection with `SelectionModel` (`SmallVec`-backed for inline
    small selections).
  - Keyboard navigation (`KeyAction` for arrows, PageUp/Down, Home/End,
    Shift+arrow range selection).
  - Column configuration (`ColumnConfig` with width, visibility,
    sortable, resizable).
  - Zero-allocation steady-state scroll path; 1M-row `visible_rows()`
    < 8.3 ms (120 fps) on CI reference runners.
- **BSP Docking Tree** (`martensite-blessed::docking`):
  - `DockTree` with `Slab`-backed arena and pre-allocated capacity.
  - Zero-allocation `split_leaf` and `merge` within slab capacity.
  - Multi-swapchain panel surfaces (`DockPanel::surface_handle`).
  - Drag-and-drop docking with `DockDragSession` and `DockDropZone`.
  - Iterative `panel_rects` computation (stack-based, no recursion).
  - Serialization via `to_layout` / `from_layout`.
- **0.55 Rubber-Band Overscroll** (`martensite-motion::rubber_band`):
  - `RUBBER_BAND_COEFFICIENT = 0.55` stretch coefficient.
  - `RubberBandScroller` (1D) and `RubberBandScroller2D` (2D with
    directional axis lock).
  - Spring-back release using critically-damped `SpringSolver` (~300 ms
    settle).
  - Velocity handoff on fling release.
  - O(1) `visible_offset` and `update` with zero allocation.
- **6-DoF Kalman Stylus** (`martensite-window::stylus`):
  - 12-dimensional Kalman state (position, velocity, orientation,
    angular velocity) with hand-rolled 12×12 matrix math.
  - Separate 2-state Kalman for pressure smoothing.
  - `KalmanStylus::update` with < 2.0 ms per-event latency on CI
    reference runners.
  - `FilteredStylusState` output consumed by drawing widgets.

### Changed
- `martensite-blessed` now depends on `smallvec` and `slab`.
- `martensite-motion` now exports `rubber_band` module and re-exports
  `AxisLock`, `RubberBandScroller`, `RubberBandScroller2D`,
  `RUBBER_BAND_COEFFICIENT`.
- `martensite-window` now exports `stylus` module with `KalmanStylus`,
  `StylusState`, `FilteredStylusState`.

## [0.11.0] - 2026-09-08

### Added

- **Advanced Typography**:
  - Bidirectional text (BiDi) shaping via `Shaper::shape_with_options`.
  - Vertical text layout support.
  - UAX #29 grapheme cluster segmentation for caret movement and selection.
  - OS-native font fallback via `martensite-font-fallback` (DirectWrite on
    Windows, CoreText on macOS, Fontconfig on Linux) with
    `FontFallbackProvider` trait and `FallbackDecisionCache`.
- **Platform Accessibility**:
  - AccessKit integration with `MartensiteAccessBridge` for `accesskit_winit`.
  - Caret geometry computation for screen-reader text selection.
  - WCAG 2.1 contrast compliance checks in the theme system.
- **New Crates**:
  - `martensite-font-fallback` — OS-native font fallback providers.
  - `martensite-clipboard-platform` — OS-native clipboard backends
    (NSPasteboard, Win32, X11).
  - `martensite-media-platform` — hardware video surface import FFI
    (IOSurface, DXGI, dmabuf).
  - `martensite-host` — dynamic library loading for hot-reloadable guest
    cdylibs.
  - `martensite-text-reference` — isolated Pango/Cairo reference renderer
    for vertical CJK DSSIM comparison (native deps gated to CI).
- **Media Interop**:
  - `VideoTexture` struct owning both NV12 luma and chroma planes with
    `luma_view()`, `chroma_view()`, `width()`, and `height()` accessors.
    `import_cpu_memory` now preserves the UV plane instead of discarding it.
- **BiDi Conformance**:
  - Official Unicode `BidiTest.txt` (770,241 cases) and
    `BidiCharacterTest.txt` (91,707 cases) corpora vendored under
    `crates/martensite-text/tests/data/` (UCD 17.0.0, Unicode License v3).
  - Conformance harness in `crates/martensite-text/tests/bidi_conformance.rs`
    achieves 100% pass on both corpora.
- **Vertical CJK Reference**:
  - TinySkia-based vertical CJK rasterizer in
    `crates/martensite-text-reference/tests/vertical_dssim.rs` using
    cosmic-text shaping, swash glyph outlines, and TinySkia path filling.
  - Pango/Cairo vertical reference renderer with `Gravity::East` and
    `GravityHint::Strong` for cross-engine DSSIM comparison.
- **Host Dynamic Loading**:
  - `crates/martensite-host/tests/guest_lifecycle.rs` — builds a minimal C
    cdylib at runtime and tests `GuestLibrary::load`, `get_symbol`,
    `reload`, and `HostApp::tick` (success and failure paths).
- **Clipboard Platform Tests**:
  - Real Windows clipboard round-trip tests (write/read/clear/unicode/
    large/overwrite) in `martensite-clipboard-platform/src/windows.rs`.
  - Real X11 clipboard round-trip tests with runtime `DISPLAY` check in
    `martensite-clipboard-platform/src/x11.rs`.
  - Expanded in-memory mock tests (CJK, emoji, RTL, binary, large text).
- **CI Infrastructure**:
  - `platform-conformance.yml` workflow with jobs for BiDi conformance,
    multilingual zero-tofu, AT-harness (NVDA/VoiceOver/Orca), plugin
    wall-clock budget, blessed WCAG, vertical golden frames, Pango/Cairo
    vertical reference, and clipboard round-trips (Windows + X11).
  - `performance-gates` job in `ci.yml` enforcing layout milestone targets
    (`<0.5 ms` full, `<0.05 ms` incremental) and bench_suite strict gates
    with `MARTENSITE_STRICT_BENCH=1`.

### Fixed

- **Security**: Windows clipboard out-of-bounds read in `GetClipboardData`
  path.
- **Security**: Plugin `file_read` capability bounds check for path
  traversal prevention.
- **Correctness**: `swash`/`ttf-parser` font-data access wrapped in
  `catch_unwind` to isolate malformed-font panics.
- **Correctness**: Access bridge deadlock resolved by switching to
  `parking_lot::Mutex` (poison-free).
- **Correctness**: Cache bounds check in `TextShapeCache` eviction.
- **Correctness**: Ring buffer corruption recovery in `PluginRingBuffer`.
- **Correctness**: BiDi conformance harness fixed — AL representative
  character changed from U+0607 to U+0627 (ARABIC LETTER ALEF);
  paragraph-split level concatenation; strict X9-aware reorder
  comparison. Pass rate improved from 90.29% to 100% on BidiTest.txt.
- **Correctness**: `import_cpu_memory` no longer discards the NV12 UV
  texture during CPU-memory media import.
- **Test Quality**: Shader tests in `gpu_transition.rs` now use `naga`
  structural parsing instead of `string.contains()` substring matching.
- **Test Quality**: Rendering tests in `parity.rs` and
  `tinyskia_backend.rs` now assert exact pixel colors at known
  coordinates instead of `non_zero_pixels > N` heuristics.
- **Test Quality**: VFS watcher tests in `vfs.rs` now use bounded
  `park_timeout`-based polling loops with deadlines instead of fixed
  `std::thread::sleep` calls.

### Changed

- All workspace crates bumped from `0.10.0` to `0.11.0`.
  (`martensite-cosmic-text` retains its own `0.19.0-martensite.1` version.)
- Layout performance gates now enforce milestone targets (`<0.5 ms` full,
  `<0.05 ms` incremental) calibrated for CI runners (ubuntu-latest),
  replacing the previous loose regression thresholds.
- `import_cpu_memory` return type changed from `wgpu::Texture` to
  `VideoTexture` to preserve both NV12 planes.
- `publish.yml` now invokes `ci.yml` as a prerequisite and validates
  crate metadata before publishing.

## [0.10.0] - 2026-09-08

### Added

- **Plugin Runtime (`martensite-plugin`)**:
  - Wasmtime sandboxed WebAssembly plugin runtime (`wasm32-wasip1`) with 5ms fuel/epoch-based interruption.
  - `PluginRingBuffer` shared-memory circular command buffer for zero-overhead `PaintCmd` vector commands.
  - Capability-based security model (`SignalRead`, `SignalWrite`, `FileRead`, `FileWrite`, `Network`) with explicit host grants.
- **Blessed Widget Tier (`martensite-blessed`)**:
  - Virtualized `DataTable` supporting 1,000,000 rows with O(1) visible-row memory and 60fps/120fps scrolling.
  - GPU-accelerated `Chart` widget for 2D line, area, and scatter plots at 10,000 points / 60Hz.
  - `CodeEditor` with syntax highlighting and multi-cursor support.
  - `AudioWaveform` interactive viewport with real-time scrub head.
- **Hardening & Fuzzing**:
  - 48-hour continuous fuzzing harness targeting arena compaction, reactive DAG mutations, and event routing.

### Changed

- All workspace crates bumped from `0.9.0` to `0.10.0`.

## [0.9.0] - 2026-09-08

### Added

- **DevTools (`martensite-devtools`)**:
  - Tracy profiler instrumentation spans across layout, paint, and reactive dispatch with < 0.1ms overhead per frame.
  - In-app diagnostic HUD (F12 toggle) with rolling 120-frame timing histogram, dirty rect visualization, and WidgetArena slot utilization telemetry.
- **Developer CLI (`cargo-martensite`)**:
  - `cargo martensite dev` and `cargo martensite build` commands.
  - Sub-350ms hot-reloading framework with host/guest cdylib architecture and versioned dynamic library reloading.
- **Widget Macros (`martensite-macros`)**:
  - Declarative `widget!` procedural macro with compile-time property validation.
- **Test Harness (`martensite-test`)**:
  - `VirtualClock` for deterministic, manually-advancing time in headless tests.
  - Headless test harness with pixel-perfect perceptual DSSIM snapshot diffing against golden reference images.

### Changed

- All workspace crates bumped from `0.8.0` to `0.9.0`.

## [0.8.0] - 2026-09-08

### Added

- **Media & Hardware Video Playback (`martensite-media`)**:
  - Zero-copy hardware video surface bindings supporting DXGI NT shared handles (`HardwareHandle::DxgiSharedHandle`), macOS `IOSurface`, Linux `dma-buf`, and mock handles.
  - Multi-planar format negotiation (`FormatNegotiator`) for NV12 (8-bit SDR) and P010 (10-bit HDR) YUV surfaces, as well as packed RGBA8 and RGBA16Float textures.
  - Sub-millisecond CPU frame dispatch telemetry (`VideoSurface::update_handle`, `cpu_utilization_pct`) verifying < 1% CPU utilization (< 0.10 ms dispatch) for 4K 60fps video.
- **HDR Color Pipeline & Optical Compositing (`martensite-media::color`)**:
  - Analytical BT.709 and BT.2020 YUV <-> RGB color space transformation matrices with colorimetric test pattern accuracy (ΔE < 0.05, well below the 1.0 threshold).
  - Full-range and limited-range quantization normalization for 8-bit and 10-bit video streams.
  - SMPTE ST 2084 PQ electro-optical transfer function (EOTF) and inverse OETF across dynamic range (0.005 to 10,000 nits) with relative error < 10⁻⁴.
  - CIE 1931 XYZ and CIE 1976 L*a*b* color difference metric (`delta_e_76`).
  - Open-domain linear optical space (`ScRgb`) with pre-multiplied alpha blending (`ScRgb::blend_over`), preserving specular dynamic range without SDR clipping and maintaining WCAG AA (≥ 4.5:1) contrast for UI overlays.
- **Filmic Tone-Mapping Operators & Display Adaptation (`martensite-media::tonemap`)**:
  - Display profile abstraction (`DisplayProfile`) with dynamic SDR reference white level scaling and peak luminance headroom calculation.
  - Monotonic Hable (Uncharted 2) and Uchimura (Gran Turismo) filmic tone curves (`hable_tonemap_scalar`, `uchimura_tonemap_scalar`, `ToneMapOperator`) providing smooth highlight rolloff and toe contrast preservation.
- **WGPU Video Interop & Compute Pipeline (`martensite-wgpu::interop`)**:
  - `MEDIA_YUV_EOTF_WGSL` compute shader performing hardware YUV planar sampling, color range expansion, BT.709/BT.2020 matrix transform, PQ EOTF decoding, gamut mapping, and optional Hable tone-mapping directly on GPU.
  - 256-byte aligned `VideoPipelineUniforms` (`Pod`, `Zeroable`) for direct WGPU uniform buffer uploads.
  - Swapchain format selector favoring 16-bit float HDR swapchains (`Rgba16Float`) when available.
- **MediaView Widget (`martensite::widgets::media`)**:
  - Retained-mode `MediaView` widget integrating hardware video surfaces into the Martensite layout tree.
  - Aspect ratio preservation supporting `VideoFit::Contain`, `VideoFit::Cover`, `VideoFit::Fill`, and `VideoFit::Fixed` with letterbox/pillarbox destination rect calculation (`MediaView::compute_dest_rect`).
  - AccessKit accessibility integration exposing `accesskit::Role::Video`.

### Changed

- All workspace crates bumped from `0.7.0` to `0.8.0`.
- Added `martensite-media` to root workspace members and re-exported as `martensite::media`.
- Re-exported `wgpu` from `martensite-wgpu`.

## [0.7.0] - 2026-09-08

### Added

- **History**: Transactional undo/redo ledger with Lowest Common Ancestor
  (LCA) tree navigation for non-linear branching history. Bounded depth
  pruning with LRU eviction of unreferenced branches. 10,000 randomized
  rollback integrity gate.
- **Assets**: Dual-mode Virtual File System with `VfsBackend::Disk` for
  development hot-reloading via file watchers and `VfsBackend::Embedded`
  for zero-copy release bundles. AOT WGSL shader validation via naga
  with reflection metadata. Sub-10µs embedded VFS resolution gate.
- **Localization**: Project Fluent bundle integration with locale
  negotiation, script directionality resolution (LTR/RTL), and reactive
  locale signal for invalidating text nodes without tree rebuilding.
  1,000-node locale switch within 1 frame gate.

### Changed

- All workspace crates bumped from `0.6.0` to `0.7.0`.
- Added `notify` 8.2, `naga` 30, and `fluent-langneg` 0.14 dependencies.
- Aligned public APIs with Rust API Guidelines (RFC 344 / C-GETTER, C-LEN, C-BUILDER):
  - Added idiomatic noun-phrase accessors `Theme::color()`, `Theme::dimension()`, `WindowManager::window()`, `WindowManager::window_mut()`, `WindowManager::windows()`, `WindowManager::windows_mut()`, `WindowManager::len()`, `WindowManager::is_empty()`, and `DndSessionManager::session()`, `DndSessionManager::session_mut()`. Legacy `get_*`, `window_count`, and `iter_windows` methods are preserved as `#[inline]` forwarding aliases for 100% backward compatibility.
  - Added `Text::content(&self) -> &str` borrowed accessor alongside existing `pub content: String` field for architecture-compliant direct mutation.
  - Added `#[must_use]` across all widget builder methods (`Button`, `CheckBox`, `TextInput`, `Container`, `Flex`, `Stack`, `Text`) to prevent silently discarded method chains.
- Optimized hot paths and reduced heap churn:
  - Replaced intermediate allocation in `HistoryLedger::redo()` with zero-allocation `.iter().copied().max_by_key(...).ok_or(...)` iterator pipeline.
  - Replaced heap-allocated trait object iterator (`Box<dyn Iterator>`) in `FocusManager` subtree navigation with zero-allocation local closure traversal.
  - Formatted `ClipboardItem::types()` debug output directly from map keys without intermediate `Vec` collection.

## [0.6.0] - 2026-09-07

### Added

- **Motion**: Closed-form analytical spring solver supporting underdamped,
  critically damped, and overdamped regimes with C¹ velocity continuity on
  interruption. Animation driver with velocity handoff for seamless gesture
  redirection.
- **Theme**: Oklab/Oklch perceptual color pipeline with sRGB conversion,
  hue-preserving gamut mapping, WCAG 2.1 and APCA contrast calculation.
  Design token dictionary with light/dark mode definitions. GPU theme
  transition uniform buffers and WGSL fragment shader for 150ms smooth
  palette morphing with zero CPU allocations.

### Changed

- All workspace crates bumped from `0.5.0` to `0.6.0`.

## [0.5.0] - 2026-09-07

### Added

- **Clipboard**: Multi-MIME clipboard provider with lazy evaluation,
  platform backend abstraction (Windows OLE, macOS NSPasteboard, Wayland/X11
  stubs), and a 500 ms IPC timeout for cross-process clipboard reads.
- **Drag-and-Drop**: Process-wide detached `DndSession` carrying
  `Arc<dyn Any + Send + Sync>` payloads, with a `DndSessionManager` for
  session lifecycle. Drop target registry with enter/leave/drop lifecycle
  and `DropEffectMask` bitflags for effect negotiation.
- **Window**: Two-stage hit-testing pipeline — AABB broad-phase followed by
  an inverse 3×3 affine narrow-phase, with a singular matrix guard
  (`|det| < 1e-6`). Non-rectangular clip verification supports rect,
  rounded rect, and winding-number path. Event routing pipeline with
  pointer capture and mouse tracking.
- **Text**: Velocity-damped kinetic IME candidate positioning
  (`P_ime = P_caret + v·Δt·e^(-λ·Δt)`) using `ScrollKinematics` velocity
  estimation, with viewport clamping to keep the candidate window on-screen.

### Changed

- All 22 workspace crates bumped from `0.4.0` to `0.5.0`.
  (`martensite-cosmic-text` retains its own `0.19.0-martensite.1` version.)

## [0.4.0] - 2026-09-21

### Added

- **Accessibility**: `martensite-access` `AccessKitAdapter` with incremental
  `TreeUpdate` generation, `WidgetId` ↔ `NodeId` mapping, dirty bit tracking
  via `NodeFlags::DIRTY_A11Y`, and synchronous emission following layout
  finalization.
  - `build_update` generates a full accessibility tree from the arena,
    scoped to the adapter's root subtree, and clears dirty flags.
  - `build_incremental_update` emits only dirty nodes and their ancestors
    for lightweight updates with correct child-list propagation, and
    tracks focus changes (including focus clearing) via
    `last_emitted_focus`.
  - `mark_dirty`, `clear_dirty`, `clear_all_dirty` for dirty bit management.
  - `set_focus` reflects the focused widget in `TreeUpdate::focus`.
  - `resolve` maps incoming `NodeId` back to `WidgetId` with liveness check.
  - `decode_action` on the adapter validates `target_tree` and decodes
    `ActionRequest` into `A11yAction`.
  - Uses `accesskit::TreeId::ROOT` for the main accessibility tree.
  - Hidden nodes do not advertise `Action::Focus`.
- **Accessibility**: `properties` module with `AccessibilityBuilder` for
  declarative property construction (roles, labels, descriptions, values,
  tooltips, focusable, disabled, expanded, toggled, clickable states).
- **Accessibility**: `actions` module with `A11yAction` enum,
  `decode_action_request` for AccessKit action routing with `target_tree`
  validation, malformed `SetValue` rejection, and `ActionData` preservation
  via `A11yAction::Other`. `ActionHandler` trait, `QueuedActionDispatcher`
  for batch processing, and `ClosureActionHandler` for inline closures.
- **Accessibility**: `winit` module with `MartensiteAccessBridge` implementing
  `ActivationHandler`, `ActionHandler`, and `DeactivationHandler` for
  `accesskit_winit` integration. Thread-safe via `Mutex`, supports
  pluggable `MartensiteActionHandler` for decoded actions.
- **Focus**: `martensite-focus` `FocusManager` with active focus tracking,
  tab navigation (forward/reverse with wrapping), and scope-aware navigation.
  - `set_focus` validates liveness, `FOCUSABLE`, `VISIBLE`, non-`INERT`,
    and active scope containment.
  - `push_scope` validates root liveness via the arena.
  - `pop_scope` restores prior focus or falls back to nearest visible
    focusable sibling, avoiding stale focus states.
  - Reverse Tab from unknown focus starts at the last candidate.
  - Tab candidate collection excludes inert and non-visible widgets.
  - Spatial navigation enforces active-scope containment.
- **Focus**: `spatial` module with projected-beam 2D directional navigation
  algorithm:
  - Score = α·Distance + β·AngularDeviation
  - 80° forward cone rejection
  - Tree-order tie-breaking
  - `navigate` and `navigate_within_scope` for modal-restricted navigation
  - Configurable α/β weights via `SpatialNavigator::with_weights`
  - NaN/infinity guards on geometry and weights
  - Inert candidate exclusion
  - Source node focusability/visibility validation
- **Focus**: `scope` module with `FocusScope` and `FocusScopeStack` for
  modal focus trapping:
  - `push`/`pop` with prior focus capture and auto-restoration
  - Fallback to nearest visible focusable widget when prior focus is dead
  - Nested scope support for stacked modals
  - `is_in_current_scope` for boundary checks
- **Widgets**: Interactive standard widgets with full accessibility:
  - `Button` — `Role::Button`, label, `Action::Click`, `Action::Focus`,
    disabled state, tooltip.
  - `CheckBox` — `Role::CheckBox`, label, `Action::Click`, `Action::Focus`,
    `Toggled` state, disabled state.
  - `TextInput` — `Role::TextInput`, label, value, `Action::Focus`,
    `Action::SetValue`, read-only and disabled states.
- **Integration**: Integration tests verifying accessibility tree
  generation, action dispatching, tab/spatial navigation, modal scope
  trapping (Tab, Shift+Tab, spatial, programmatic focus), inert widget
  exclusion, incremental parent propagation on child removal, interactive
  widget roles/labels/actions, and combined adapter+manager workflows.

### Changed

- All 22 workspace crates bumped from `0.3.0` to `0.4.0`.
- `martensite-access` `build_update` and `build_incremental_update` now
  take `&mut WidgetArena` and `&mut self` to clear dirty flags after
  emission.
- `martensite-access` `decode_action_request` now requires an
  `expected_tree_id` parameter for target tree validation.
- `martensite-access` `A11yAction::Other` now carries `Option<ActionData>`.
- `martensite-focus` `push_scope` now takes `&WidgetArena` and returns
  `bool` for root validation.
- `martensite-focus` now depends on `glam` for vector math.
- `martensite-access` `uuid` dependency moved to dev-dependencies (TreeId
  is now `TreeId::ROOT`).

## [0.3.0] - 2026-09-20

### Added

- **Layout**: `martensite-layout` geometry module with `Point`, `Size`,
  `Constraints`, `EdgeInsets`, and `Rect` primitives.
- **Layout**: `ArenaBridge` implementing Taffy's `TraversePartialTree`
  over the Martensite `WidgetArena`, enabling Taffy to traverse the
  generational arena tree without copying nodes.
- **Layout**: `LayoutEngine` with two-pass layout orchestration:
  - `sync_from_arena` builds Taffy tree topology from the arena
  - `compute` runs Taffy's flexbox/grid layout
  - `compute_with_widgets` integrates `Widget::measure` and
    `Widget::layout` via `compute_layout_with_measure`
  - `apply_layout` writes computed bounds back to `HotNode`
  - `mark_dirty` and `relayout_incremental` for incremental updates
  - O(1) `WidgetId` ↔ `NodeId` mapping via `HashMap`
- **Text**: `FontManager` wrapping cosmic-text `FontSystem` with system
  font discovery, custom font loading (`load_font_file`,
  `load_font_data`), and font family lookup.
- **Text**: `Shaper` with BiDi, line breaking, and font fallback via
  cosmic-text `Shaping::Advanced`. `measure_text` and `shape_text`
  free functions for direct text measurement.
- **Text**: `TextShapeCache` Tier 2 global LRU cache with 16 MB
  budget, `ShapeCacheKey` including `FontId`, `FontSizeBits`,
  `TextHash`, and `MaxWidthBits` for correct wrapped-text caching.
  Hit/miss tracking, eviction, and invalidation.
- **Text**: `FontId::dummy()` for placeholder cache keys.
- **Widgets**: `Container` widget with padding, background, and
  single child.
- **Widgets**: `Flex` widget with row/column direction, main/cross
  axis alignment (`Start`, `End`, `Center`, `SpaceBetween`,
  `SpaceEvenly`), and gap.
- **Widgets**: `Stack` widget with layered children and alignment
  (`TopStart`, `TopEnd`, `BottomStart`, `BottomEnd`, `Center`,
  `Stretch`).
- **Widgets**: `Text` widget using real `Shaper` + `FontManager` +
  `TextShapeCache` for measurement, with `InlineTextCache` (Tier 1)
  for fast constraint probing.

### Changed

- `LayoutEngine::register_node` and `register_container` now return
  `Result<NodeId, LayoutError>` instead of panicking on capacity
  overflow.
- `LayoutEngine::id_map` changed from `Vec` to `HashMap` for O(1)
  lookups.
- `LayoutEngine::compute_with_widgets` measure closure now converts
  Taffy's `known_dimensions` and `available_space` into real
  `LayoutConstraints`, enabling constraint-driven text wrapping and
  flex sizing. Removed the separate pre-measure pass.
- `FontManager::load_font_file` now returns only newly loaded face
  IDs instead of all faces in the database.
- `FontManager::load_font_file_result` added for error-returning
  variant.
- `InlineTextCache` now stores `(measured_width, measured_height)`
  tuples instead of just height, fixing stale width on cache hits.
- `InlineTextCache::get` handles `f32::INFINITY` correctly.
- `ShapeCacheKey` now includes `family_hash` and `line_height_bits`
  for correct cache invalidation on family/line-height changes.
- `MaxWidthBits` now distinguishes `Some(0.0)` from `None`
  (unbounded).
- `TextMetrics::is_empty` now uses `||` (consistent with
  `Size::is_empty`).
- `Flex::measure` gives children remaining main-axis space instead
  of full container max_size.
- `martensite` crate adds `accesskit`, `glam`, and `taffy` as direct
  dependencies for base widget implementations.

### Fixed

- Performance test thresholds corrected from seconds to microseconds.
  Tests marked `#[ignore]` with documented reasons where Taffy's
  recursive engine cannot meet the spec's aspirational targets.
- `ShapeCacheKey` now includes `max_width_bits` to prevent cache
  collisions between wrapped text at different widths.
- `Flex::layout` column direction no longer swaps width/height in
  child bounds.
- `Flex::compute_main_offsets` uses defensive `.get(i)` access to
  prevent panics when `child_sizes` is not populated.
- `relayout_incremental` now calls `compute_with_widgets` instead
  of plain Taffy `compute`, ensuring widget-aware measurement.
- `arena.rs`: replaced `let _ =` silencer with proper error check.
- Integration tests now assert positive bounds and include a
  text-wrapping test verifying narrow constraints produce greater
  height.

## [0.2.0] - 2026-09-13

### Added

- **WGPU**: `GpuContext` with adapter enumeration, power-preference selection,
  feature/limit verification, and device/queue lifecycle management.
- **WGPU**: `SurfaceWrapper` for surface configuration, present-mode negotiation
  (`Mailbox → FifoRelaxed → Fifo`), and resize re-creation.
- **WGPU**: `RecoveryMachine` formal device-loss recovery FSM with exponential
  backoff (1 ms initial, doubling), retry budget, and CPU fallback after
  exhaustion. States: `Active`, `DeviceLost`, `SuspendedWithRetry`,
  `Recreated`, `Restored`, `FallbackCpu`. Recovery budget: 16.6 ms.
- **WGPU**: `RenderOrchestrator` bridging GPU and CPU backends, consuming
  `OrchestratorConfig` to gate fallback on `allow_software_fallback` and
  `prefer_cpu` settings.
- **Render**: `PaintList` command stream with 10 `PaintCommand` variants:
  `FillRect`, `StrokeRect`, `FillPath`, `StrokePath`, `FillLinearGradient`,
  `FillRadialGradient`, `ClipRect`, `ClipRoundedRect`, `DrawText`,
  `DrawGlyphRun`.
- **Render**: `VelloRenderer` translating `PaintCommand` into Vello `Scene`
  draw calls (fill, stroke, gradient, clip layers with balanced push/pop,
  text/glyph approximation). Feature-gated under `vello`.
- **Render**: `TinySkiaBackend` CPU rasterizer with clipping, gradients,
  paths, and text/glyph approximations. Produces RGBA8 pixel buffer.
- **Render**: `SoftbufferPresenter` wrapping `softbuffer::Surface` for
  real CPU-to-window pixel presentation via `present()`.
- **Render**: DSSIM-inspired perceptual diffing with edge/interior SSIM
  classification (edge threshold 0.995, interior threshold 0.9999).
- **Window**: `WindowManager` with SlotMap-backed multi-window storage.
- **Window**: `DpiScale` with finite-positive validation, fractional
  coordinate conversion, and creation-time validation.
- **App**: `AppBuilder`/`AppConfig` with `allow_software_fallback`,
  `fallback_timeout`, and `prefer_cpu` configuration. Converts to
  `OrchestratorConfig` via `From` impl.

### Changed

- Workspace version bumped from 0.1.0 to 0.2.0.
- Internal workspace dependency version literals updated to 0.2.0.
- Dart package version bumped from 0.1.0 to 0.2.0.
- Added `#![forbid(unsafe_code)]` to `martensite-blessed`, `martensite-media`,
  and `martensite-macros`.
- `WindowManager::create_window` now validates platform scale factor via
  `DpiScale::is_valid`, falling back to 1.0 for invalid values.
- `handle_surface_error` distinguishes transient surface errors from
  device-loss errors.

## [0.1.0] - 2026-09-06

### Added

- **Core**: Generational arena storage with 64-byte `HotNode` cache-line invariant
  and FIFO free-list for generation-rollover immunity.
- **Reactive**: Fine-grained signals and memoization with glitch-free diamond
  propagation and a transactional reactive runtime.
- **Layout**: Taffy-based layout tree creation and computation.
- **Render**: GPU render command recording and backend interaction.
- **Text**: Cosmic Text fork (`martensite-cosmic-text`) with updated `fontdb`
  dependency, plus text shaping and buffer management.
- **Access**: AccessKit integration with role and ID management.
- **Window**: Window trait abstraction for cross-platform windowing.
- **Focus**: Focus manager with traversal and state management.
- **Clipboard**: Clipboard state and chaining operations.
- **DnD**: Drag-and-drop enum behavior and data transfer.
- **Theme**: Theme interpolation and GPU-compatible trait implementations.
- **Motion**: Spring solver with virtual clock for deterministic testing.
- **History**: Undo/redo apply and revert cycles.
- **Localization**: Fluent-based localization parsing.
- **Macros**: `widget!` proc-macro for declarative widget definitions.
- **Test**: Virtual clock and test utilities for deterministic testing.

### Performance

- 10,000-node linear DAG signal propagation: < 1.0ms on dedicated hardware.
- 1,000-node diamond reactive network: zero redundant evaluations.
- 10,000,000-operation arena randomized stress/fuzz test.

### Quality

- 150 tests passing with property-based tests for core and reactive subsystems.
- `missing_docs = "deny"` enforced across all publishable crates.
- `unsafe_code = "deny"` enforced (cosmic-text fork exempt with documentation).
- Clippy zero warnings with `-D warnings`.
- `cargo audit` and `cargo deny` clean with three documented advisory exceptions.
- CI pipeline: fmt, clippy, test, doc, audit, deny, strict benchmarks, pana.

### Published Crates

19 crates published to crates.io in dependency order:
`martensite-core`, `martensite-reactive`, `martensite-macros`,
`martensite-cosmic-text`, `martensite-text`, `martensite-layout`,
`martensite-render`, `martensite-wgpu`, `martensite-access`,
`martensite-window`, `martensite-focus`, `martensite-clipboard`,
`martensite-dnd`, `martensite-theme`, `martensite-motion`,
`martensite-history`, `martensite-l10n`, `martensite-test`, `martensite`.

## [0.0.2]

- Internal metadata, CI, and test coverage improvements.

## [0.0.1]

- Initial workspace structure and namespace reservation.

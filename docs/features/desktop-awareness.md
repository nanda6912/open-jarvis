# Desktop Awareness — HUD, Tray & Main Window

The visual layer: holographic OpenGL HUD, system tray, status window,
appearance customization and Windows auto-start. All Qt code lives in
`src/ui/`; voice events reach it only through `VoiceSignals`
(`src/voice/audio_worker.py`).

## Holographic HUD (V10.8 compact overlay)

- **Active implementation:** `CompactHologramHUD`
  (`src/ui/hologram/hud_compact.py`) — a square overlay window
  (240–420 logical px, default 320) hosting `OrbGLWidget`
  (`orb_renderer.py`), an OpenGL sphere/torus/particle/waveform
  renderer (~30 FPS target).
- **Voice-reactive:** standby breathing, wake pulse, listening level
  from mic stats, processing scan, TTS glow driven by the measured
  `ttsEnvelope` RMS signal.
- **Window behavior:** always-on-top reassert, click-through when
  locked (Win32 extended styles `WS_EX_LAYERED | WS_EX_TRANSPARENT |
  WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE`), drag-to-move
  when unlocked, multi-monitor placement with fallback.
- **Lifecycle:** `HudController` (`hud_controller.py`) owns start/stop,
  persists size/position/monitor-identity/lock/topmost/fullscreen in
  `user_settings`, reconnects after display changes, and is fully
  isolated — HUD failure never stops the voice pipeline.
- **Data flow:** `VoiceSignals` → `HudBridge` (`hud_bridge.py`,
  throttled timers + `SystemProbe`/`DesktopProbe` snapshots) → HUD
  setters.
- **Appearance:** `HudAppearance` (`hud_appearance.py`) persists
  presets (`balanced` etc.) and renderer parameters (brightness, glow,
  opacity, ring, particle, waveform, speed); `AppearanceDialog`
  (`src/ui/appearance_dialog.py`) provides the customization UI; tray
  menu exposes presets and customize.
- **Legacy:** `HologramHUD` (`hud_window.py` + `hud_widgets.py`) is the
  earlier full-panel V10.7 dashboard — retained for the KWS parity
  diagnostic probe and V10.7 tests; **not** instantiated by `main.py`.

## System tray

`VoiceOSTray` (`src/ui/tray_icon.py`) — programmatic "J" icon with:
Open, Hide, Exit Jarvis, auto-start toggle, microphone listening
toggle, HUD show/lock/reset-position/size (240/320/420)/appearance
presets/customize. `wire_tray()` connects all toggles to the services
built in `main._run`.

## Main window

`MainWindow` (`src/ui/main_window.py`) — dark-themed status window:
app state, version, microphone selector + refresh, wake/STT/TTS engine
status, session countdown, monitor info, heard text and last response.
Closing hides to tray.

## Auto-start

`StartupManager` (`src/core/startup_manager.py`) registers a per-user
Startup-folder `VoiceOS.lnk` (PowerShell COM, `.cmd` fallback) —
no admin rights. Toggle via tray or `run.py --startup enable|disable|status`.

## Single instance

`InstanceGuard` (`src/core/single_instance.py`) — Windows named mutex
`Local\VoiceOS.SingleInstance.v1`, PID-file fallback elsewhere.

## Limitations

- HUD click-through/dragging and staying-above-Chrome have only
  partial physical validation — see
  [project/known-limitations.md](../project/known-limitations.md).
- HUD requires OpenGL (`QOpenGLWidget`); it fails closed/hidden if GL
  or window operations fail.

## Tests

`test_hud_v107.py`, `test_hud_v108_appearance.py`,
`test_hud_v108_overlay.py`, `test_hud_v108_topmost.py`,
`test_v108_task1_diagnostics.py` (diagnostics), `test_tray.py`,
`test_v1071_hotfix.py`, `test_v1075_reliability.py`,
`test_v10751_production_trace.py`, `scripts/probe_hud_geometry.py`.

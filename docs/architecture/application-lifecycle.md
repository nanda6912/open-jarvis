# Application Lifecycle

How VoiceOS starts, changes state, and shuts down. Entry point:
`run.py` → `src.main.main()`.

## Startup sequence

`src/main.py` performs the following, in order:

1. **Argument parsing** — `--startup enable|disable|status` is handled
   headless (no Qt) and exits.
2. **Logging** — `setup_logging(logs_dir())` installs a console handler
   plus a rotating `voiceos.log` (1 MB × 5) under the runtime log dir.
3. **Single-instance lock** — `InstanceGuard`
   (`src/core/single_instance.py`) acquires the Windows named mutex
   `Local\VoiceOS.SingleInstance.v1`; a PID-file fallback exists on
   non-Windows. A second instance prints a message and exits.
4. **Core application** — `VoiceOSApplication`
   (`src/core/application.py`) builds `ConfigurationManager`
   (`config/default_settings.json` + `user_settings` overrides),
   `StateManager`, `SessionManager`, `Database` and repositories, then
   `initialize()` migrates state `INITIALIZING → STANDBY`.
5. **Auto-start reconciliation** — `reconcile_auto_start()`
   (`src/core/startup_manager.py`) applies the persisted
   `startup.auto_start` preference.
6. **Qt application + tray** — `QApplication`, `VoiceOSTray`
   (`src/ui/tray_icon.py`). Tray availability is checked; voice features
   degrade gracefully without it.
7. **Microphone + wake engine** — `MicrophoneController`
   (`src/controllers/microphone_controller.py`) wraps
   `AudioDeviceManager` + `AudioCaptureService` + a KWS engine created
   by `create_engine()` (`src/voice/wake_word_engine.py`).
8. **Power notifications** — a `WM_POWERBROADCAST` native-event filter
   forwards suspend/resume to the microphone controller.
9. **STT** — `create_recognizer()` (`src/voice/stt_engine.py`) builds a
   `SherpaOnnxRecognizer` or `NullSpeechRecognizer`; wrapped by
   `SpeechRecognitionService`.
10. **TTS** — `create_synthesizer()` (`src/voice/tts_engine.py`) builds a
    `SherpaOnnxSynthesizer` or null engine; `SpeechOutputService`
    provides queueing, playback and the mic gate; `prewarm("Ready.")`
    runs once.
11. **Command services** — `_Svc` bundles discovery, launcher, monitor,
    window/desktop/browser/volume/power/network/screenshot/notification
    controllers; `create_app_registry()`
    (`src/commands/app_handlers.py`) composes all `create_*_handlers()`
    factories into the runtime allowlist.
12. **Misheard recovery** — `MisheardCommandRecovery`
    (`src/commands/recovery.py`) is built from running-app candidates.
13. **Application discovery** — `ApplicationDiscovery` starts its
    registry watcher and a ~600 s background refresh.
14. **Session controller** — `VoiceSessionController`
    (`src/voice/voice_session_controller.py`) is wired with the registry,
    STT/TTS/mic services, history recorder, acknowledgement config and
    `VoiceSignals` emitters.
15. **UI** — `MainWindow`, `wire_tray()`, then `HudController.start()`
    inside a broad try/except so HUD failure cannot stop voice.
16. **Voice enable** — microphone `enable()` runs if tray, listening,
    microphone and wake-word settings all allow it.
17. **Event loop** — `QApplication.exec()`.

## State machine

`AppState` (`src/core/state_manager.py`) values:

`INITIALIZING → STANDBY → ACTIVATED → LISTENING → PROCESSING →
EXECUTING → CONFIRMATION → ERROR → STOPPED`

- `StateManager.transition(to)` validates against an explicit
  allowlist (`_ALLOWED_TRANSITIONS`); illegal transitions raise.
  `ERROR` and `STOPPED` are reachable from every non-terminal state;
  `STOPPED` is terminal.
- `SessionManager` (`src/core/session_manager.py`) tracks activation
  time, `touch_activity()`, `time_remaining()` and `is_expired()` using
  a monotonic clock (default timeout 60 s, configurable).
- The session controller drives most transitions during voice turns;
  `VoiceOSApplication.on_wake_word()` handles the standby→activated
  edge; `stop()` forces `STOPPED` during shutdown.

## Shutdown

On quit the application tears down in a fixed order: HUD controller →
voice session controller → STT service → TTS service → microphone
controller → core state `STOPPED` → `InstanceGuard.release()`. Worker
threads are joined/stopped by their owning services; the single
microphone stream is closed by `MicrophoneController`.

## Boot diagnostics

`src/core/boot_diag.py` writes timestamped stage markers to
`logs/boot_diag.log` (elapsed since process creation) — use it to
diagnose slow starts. See [troubleshooting/diagnostics.md](../troubleshooting/diagnostics.md).

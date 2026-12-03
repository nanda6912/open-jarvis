# Module Reference

Per-file responsibilities for `src/`. Grouped by package; see
[architecture/project-structure.md](../architecture/project-structure.md)
for the tree overview.

## `src/core/` — lifecycle, config, state

| File | Key contents | Role |
|---|---|---|
| `application.py` | `VoiceOSApplication` | Facade: owns config, DB, state, session; `initialize()`, `on_wake_word()`, `stop()` |
| `configuration.py` | `ConfigurationManager` | Loads/validates `default_settings.json` + `user_settings` overrides |
| `paths.py` | `runtime_root()`, `models_dir()`, `database_path()`, `logs_dir()` | Single source of runtime paths; loads `.env` |
| `state_manager.py` | `AppState`, `StateManager` | Allowlist-validated state machine |
| `session_manager.py` | `SessionManager` | Activation, activity touch, monotonic timeout |
| `single_instance.py` | `InstanceGuard` | Named mutex (Windows) / PID-file fallback |
| `startup_manager.py` | `StartupManager`, `reconcile_auto_start` | Per-user Startup `.lnk` via PowerShell COM, `.cmd` fallback |
| `logging_setup.py` | `setup_logging` | Console + rotating `voiceos.log` |
| `boot_diag.py` | `mark` | Startup timing markers → `boot_diag.log` |

## `src/voice/` — audio & speech

| File | Key contents | Role |
|---|---|---|
| `audio_capture_service.py` | `AudioCaptureService` | sounddevice stream → bounded queue; 16 kHz mono f32; pause gate; stall stats |
| `audio_device_manager.py` | `AudioDeviceManager` | Device enumeration, stable IDs, rates/channels |
| `audio_worker.py` | `VoiceSignals(QObject)` | Qt signal bridge: wakeWordDetected, micStatus/Error, audioStats, transcriptReceived, noSpeech, jarvisResponse, assistantActivity, sessionState/Countdown, stt/ttsStatus, ttsEnvelope — lives on GUI thread |
| `wake_word_engine.py` | `SherpaOnnxKeywordSpotter`, `NullWakeWordEngine`, `create_engine` | sherpa-onnx KWS wrapper + `rescore()` |
| `wake_word_detection_service.py` | `WakeWordDetectionService` | Per-frame KWS consumer; threshold/cooldown; diagnostics windows; async rescore |
| `kws_rescore.py` | rescore planning/running | Shared live+benchmark rescore path |
| `kws_benchmark.py` | benchmark runner | Offline WAV-manifest KWS eval (no mic/network) |
| `kws_parity_diagnostic.py` | parity recorder | Opt-in `VOICEOS_KWS_PARITY_DIAGNOSTIC=1`; metadata/hashes only |
| `speech_recognition_service.py` | `SpeechRecognitionService` | Energy VAD (adaptive floor, hangover, pre-roll, 0.3–15 s bounds) → STT dispatch; taxonomy reasons |
| `stt_engine.py` | `SherpaOnnxRecognizer`, `NullSpeechRecognizer`, `create_recognizer` | Moonshine STT; `prepare_utterance` resample/normalize |
| `tts_engine.py` | `SherpaOnnxSynthesizer`, `create_synthesizer` | VITS/Piper TTS → float32 PCM |
| `tts_text.py` | text normalization | Numbers/units/CamelCase/paths → speakable text |
| `speech_output_service.py` | `SpeechOutputService` | TTS queue + playback worker; mic gate; RMS envelope → HUD; `prewarm` |
| `voice_session_controller.py` | `VoiceSessionController` | Central orchestrator: transcript routing, confirmations, clarification, dispatch, TTS, timeout, history |
| `recognition_taxonomy.py` | category constants + `_REASON_CATEGORY` | Diagnostic classification of recognition outcomes |

## `src/commands/` — intent & dispatch

| File | Key contents | Role |
|---|---|---|
| `intent.py` | `Intent` dataclass, `RuleBasedIntentRecognizer` | Regex rules + entity extractors; ~76 intent names as strings |
| `registry.py` | `CommandRegistry`, `CommandResult`, `CommandHandler` protocol, `PERMISSION_*` | Allowlist dispatch: find → permission → validate → execute; `GRANTED_PERMISSIONS={safe,system}` |
| `app_handlers.py` | `_Svc`, `create_app_registry` | Composes all handler factories; app/window/monitor-aware launch |
| `file_handlers.py` | file/folder handlers | `OPEN_FOLDER/FILE`, `SEARCH_*`, `OPEN_LOCAL_ITEM` + context |
| `browser_handlers.py` | browser handlers | Chrome tab/page/zoom/site intents (uncommitted WIP at audit) |
| `system_handlers.py` | volume/lock handlers | Volume get/set/step/mute + `LOCK_WORKSTATION` |
| `system_control_handlers.py` | power/desktop handlers | Sleep/restart/shutdown/cancel + window/desktop/snap intents |
| `monitor_handlers.py` | monitor handlers | List/primary/window-monitor/move/open-on-monitor |
| `status_handlers.py` | status handlers | Battery/network/screenshot/notification |
| `handlers.py` | legacy stubs | Only `GET_CURRENT_TIME`, `GET_CURRENT_DATE`, `UNSUPPORTED_WINDOWS_ACTION` live at runtime |
| `recovery.py` | `MisheardCommandRecovery` | Conservative fuzzy reinterpretation vs running apps |

## `src/controllers/` — Windows automation

| File | Key classes | Role |
|---|---|---|
| `windows_automation.py` | `ProcessMonitor`, `WindowManager`, `WorkstationLocker`, `ApplicationLauncher` | Core Win32: enum, focus, launch, lock |
| `app_identity.py` | identity resolution | Window↔app matching evidence |
| `application_discovery.py` | `ApplicationDiscovery` | Installed-app catalog, watcher, background refresh |
| `desktop_control.py` | `DesktopController` | Fixed Win chords (window/desktop/snap), foreground verification |
| `browser_control.py` | `BrowserController` | Chrome lifecycle + chords + `--new-tab` URL open |
| `monitor_manager.py` | `MonitorManager` | Display enum, logical numbering, window→monitor, post-move verify |
| `file_system_discovery.py` | `FileSystemIndexer`, `FileIndexStore`, `FileSystemService` | `file_index.db` + live fallback + safe open + known folders + legacy migration |
| `folder_opener.py` | `FolderOpener` | Allowlisted known folders (`SHGetKnownFolderPath`) |
| `volume_controller.py` | `VolumeController` | pycaw default endpoint volume/mute |
| `power_manager.py` | `PowerManager` | `SetSuspendState` sleep; `shutdown.exe` fixed args + `/a` cancel |
| `power_status_controller.py` | `PowerStatusController` | `GetSystemPowerStatus` battery |
| `network_status_controller.py` | `NetworkStatusController` | WLAN API + IP Helper status |
| `notification_controller.py` | `NotificationController` | `Shell_NotifyIcon` toast, sanitized/throttled |
| `screenshot_controller.py` | `ScreenshotController` | GDI+ virtual-screen → PNG |
| `microphone_controller.py` | `MicrophoneController` | Mic lifecycle, hot-plug, suspend/resume, watchdogs, detector-retirement protocol |

## `src/storage/`

| File | Key contents | Role |
|---|---|---|
| `database.py` | `Database` | SQLite short-lived connections; tables `applications`, `user_settings`, `command_history` |
| `settings_repository.py` | `SettingsRepository` | `user_settings` KV |
| `history_repository.py` | `HistoryRepository` | `command_history` records |

## `src/ui/`

| File | Key contents | Role |
|---|---|---|
| `main_window.py` | `MainWindow` | Status window: state, mic selector, engines, session timer, transcript/response |
| `tray_icon.py` | `VoiceOSTray`, `wire_tray` | Tray menu + all service toggles |
| `appearance_dialog.py` | appearance UI | HUD parameter sliders/presets |
| `hologram/hud_controller.py` | `HudController` | HUD lifecycle, persistence, monitor placement, failure isolation; default factory `CompactHologramHUD` |
| `hologram/hud_compact.py` | `CompactHologramHUD` | Active V10.8 square overlay (240–420 px), click-through/topmost/drag |
| `hologram/orb_renderer.py` | `OrbGLWidget` | OpenGL sphere/torus/particles/waveform, appearance uniforms |
| `hologram/hud_bridge.py` | `HudBridge` | VoiceSignals + probes → HUD setters (throttled) |
| `hologram/hud_appearance.py` | `HudAppearance` | Presets + renderer params persistence |
| `hologram/hud_probe.py` | probes | HUD diagnostic state |
| `hologram/hud_widgets.py` / `hud_window.py` | `HologramHUD` | Legacy V10.7 dashboard — diagnostics/tests only, not used by `main.py` |

## Entry & support

- `run.py` — boot markers + `src.main.main()`.
- `src/main.py` — argparse, single-instance, full service wiring, ordered shutdown.

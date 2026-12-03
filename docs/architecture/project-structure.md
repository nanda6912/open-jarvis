# Project Structure

Repository layout (root = `C:\Users\HP\OneDrive\Desktop\Jarvis`):

```text
Jarvis/
├── run.py                     # thin launcher → src.main.main()
├── pyproject.toml             # package metadata (voiceos 1.0.0); NO deps declared
├── requirements.txt           # authoritative runtime deps
├── requirements-dev.txt       # + pytest
├── pytest.ini                 # pythonpath=., testpaths=tests, marker `slow`
├── .env / .env.example        # optional VOICEOS_* overrides
├── config/
│   ├── default_settings.json  # shipped defaults (voice/hud/startup/...)
│   └── model_manifest.json    # required model files per engine
├── src/
│   ├── main.py                # entry point: wiring + shutdown
│   ├── core/                  # application facade, config, paths, state,
│   │                          # session, single-instance, startup, logging
│   ├── voice/                 # capture, devices, KWS, VAD/STT, TTS,
│   │                          # session controller, signals, diagnostics
│   ├── commands/              # intent recognizer, registry, handlers
│   ├── controllers/           # Win32/pycaw automation layer
│   ├── storage/               # SQLite + repositories
│   └── ui/                    # main window, tray, hologram HUD package
├── tests/                     # 56 pytest modules + fixtures/
├── scripts/                   # setup/run/verify + benchmarks + diagnostics
├── examples/                  # sample benchmark output JSON
├── reports/                   # git-ignored runtime diagnostic output
└── docs/                      # this documentation set
```

Runtime data (models, DBs, logs, screenshots, reports) lives **outside**
the repo under `%LOCALAPPDATA%\VoiceOS\` — see
[configuration/environment-variables.md](../configuration/environment-variables.md).

## `src/` module map

| Package | Contents |
|---|---|
| `core/` | `application.py` (facade), `configuration.py` (settings+validation), `paths.py` (runtime root/env), `state_manager.py` (AppState machine), `session_manager.py` (timeouts), `single_instance.py` (mutex/PID lock), `startup_manager.py` (Startup-folder `.lnk`), `logging_setup.py`, `boot_diag.py` |
| `voice/` | `audio_capture_service.py`, `audio_device_manager.py`, `audio_worker.py` (`VoiceSignals`), `wake_word_engine.py`, `wake_word_detection_service.py`, `kws_rescore.py`, `kws_benchmark.py`, `kws_parity_diagnostic.py`, `speech_recognition_service.py`, `stt_engine.py`, `tts_engine.py`, `tts_text.py`, `speech_output_service.py`, `voice_session_controller.py`, `recognition_taxonomy.py` |
| `commands/` | `intent.py` (recognizer + entity extractors), `registry.py` (allowlist/permissions/`CommandResult`), `app_handlers.py` (`_Svc` + `create_app_registry`), `file_handlers.py`, `browser_handlers.py`, `system_handlers.py`, `system_control_handlers.py`, `monitor_handlers.py`, `status_handlers.py`, `handlers.py` (legacy stubs — only 3 live), `recovery.py` (misheard recovery) |
| `controllers/` | `windows_automation.py`, `app_identity.py`, `application_discovery.py`, `desktop_control.py`, `browser_control.py`, `monitor_manager.py`, `file_system_discovery.py`, `folder_opener.py`, `volume_controller.py`, `power_manager.py`, `power_status_controller.py`, `network_status_controller.py`, `notification_controller.py`, `screenshot_controller.py`, `microphone_controller.py` |
| `storage/` | `database.py` (SQLite, tables `applications`/`user_settings`/`command_history`), `settings_repository.py`, `history_repository.py` |
| `ui/` | `main_window.py`, `tray_icon.py`, `appearance_dialog.py`, `hologram/` (`hud_controller.py`, `hud_compact.py` active HUD, `orb_renderer.py` OpenGL, `hud_bridge.py`, `hud_appearance.py`, `hud_probe.py`, `hud_widgets.py` + `hud_window.py` legacy V10.7 HUD) |

Per-file detail: [reference/module-reference.md](../reference/module-reference.md).

## Import conventions

- Absolute imports under the `src.` package (`from src.commands.registry import ...`).
- `run.py` and `scripts/` insert the repo root into `sys.path`.
- `src/core`, `src/voice`, `src/commands`, `src/controllers` contain
  **no Qt imports** — Qt lives in `src/ui` and is reached only through
  queued `VoiceSignals`.

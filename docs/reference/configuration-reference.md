# Configuration Reference

Consolidated index of every configuration surface. Details live in
[settings.md](../configuration/settings.md) (JSON keys) and
[environment-variables.md](../configuration/environment-variables.md)
(env vars + runtime dirs).

## Layers (increasing precedence)

1. `config/default_settings.json` — shipped defaults (versioned).
2. `user_settings` table in `voiceos.db` — per-user overrides (monitor,
   microphone, HUD position/appearance, auto-start).
3. Environment variables / `.env`.
4. CLI flags (`run.py --startup ...`).

`ConfigurationManager` (`src/core/configuration.py`) validates values
against a schema; bad/missing values fall back to defaults with logged
warnings — the app never fails to start over settings.

## `default_settings.json` keys

### `application`

`name` (VoiceOS), `assistant_name` (Jarvis), `version` (1.0.0)

### `voice`

| Key | Default | Meaning |
|---|---|---|
| `wake_word` | `Hello Jarvis` | Wake phrase |
| `activation_response` | `At your service` | Spoken on wake |
| `exit_phrase` | `Goodbye Jarvis` | Ends session |
| `session_timeout_seconds` | `60` | Inactivity timeout |
| `listening_enabled` / `microphone_enabled` / `wake_word_enabled` | `true` | Master enables |
| `wake_word_threshold` | `0.25` | KWS confidence threshold |
| `stt_enabled` / `stt_engine` | `true` / `auto` | STT enable + model type (`auto`, `moonshine`, `transducer`, `whisper`, `nemo_ctc`) |
| `stt_model_dir` / `stt_num_threads` / `stt_speech_threshold` | `""` / `2` / `0.01` | STT overrides |
| `tts_enabled` / `tts_engine` | `true` / `sherpa-onnx-vits` | TTS enable + engine |
| `tts_model_dir` / `tts_num_threads` / `tts_speed` | `""` / `2` / `1.0` | TTS overrides |
| `ack_mode` | `full` | `full` / `quick` / `silent` |
| `quick_ack_response` | `Yes.` | Quick-mode ack text |

### `startup`

`auto_start` (`true`), `start_minimized` (`true`)

### `interface`

`theme` (`dark`), `show_notifications` (`true`)

### `hud`

`enabled`, `monitor` (`auto`), `size` (320), `position`,
`position_screen`, `locked`, `always_on_top`, `fullscreen`, `fps` (30),
`appearance.preset` (`balanced`) + `brightness`, `glow`, `opacity`,
`ring`, `particle`, `waveform`, `speed` (percentages)

### `storage`

`database_name` (`voiceos.db`) — file name only; path traversal rejected

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `VOICEOS_HOME` | `%LOCALAPPDATA%\VoiceOS` | Runtime root |
| `VOICEOS_DATA_DIR` | — | Legacy alias |
| `VOICEOS_KWS_MODEL_DIR` / `VOICEOS_STT_MODEL_DIR` / `VOICEOS_TTS_MODEL_DIR` | `<home>\models\{kws,stt,tts}` | Model dirs |
| `VOICEOS_DB_PATH` | `<home>\voiceos.db` | Main DB |
| `VOICEOS_FILE_INDEX_DB_PATH` | `<home>\file_index.db` | File index |
| `VOICEOS_LOG_DIR` | `<home>\logs` | Logs |
| `VOICEOS_BUILD_ID` | — | STT diagnostics tag |
| `VOICEOS_KWS_PARITY_DIAGNOSTIC` | — | `=1` KWS parity recorder |

## Runtime directories

`models/{kws,stt,tts}`, `logs`, `cache`, `reports`, `screenshots`,
`voiceos.db`, `file_index.db` — all under the runtime root. Full layout
and migration behavior:
[environment-variables.md](../configuration/environment-variables.md).

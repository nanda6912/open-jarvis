# Environment Variables & Runtime Directories

All runtime locations resolve through `src/core/paths.py` at startup —
there are **no machine-specific paths in production code**.

## Resolution order

1. Real process environment variables (highest precedence).
2. `.env` in the repo root (loaded via python-dotenv — optional;
   `.env.example` is the template).
3. Built-in defaults.

## Variables

| Variable | Default (Windows) | Purpose |
|---|---|---|
| `VOICEOS_HOME` | `%LOCALAPPDATA%\VoiceOS` | Runtime root |
| `VOICEOS_DATA_DIR` | — | Legacy alias for `VOICEOS_HOME` |
| `VOICEOS_KWS_MODEL_DIR` | `<home>\models\kws` | KWS model directory |
| `VOICEOS_STT_MODEL_DIR` | `<home>\models\stt` | STT model directory |
| `VOICEOS_TTS_MODEL_DIR` | `<home>\models\tts` | TTS model directory |
| `VOICEOS_DB_PATH` | `<home>\voiceos.db` | Main database file |
| `VOICEOS_FILE_INDEX_DB_PATH` | `<home>\file_index.db` | File-index database |
| `VOICEOS_LOG_DIR` | `<home>\logs` | Log directory |
| `VOICEOS_BUILD_ID` | — | Speech-recognition diagnostics tag |
| `VOICEOS_KWS_PARITY_DIAGNOSTIC` | — | `=1` enables KWS parity recorder → `<home>\reports\v1074_production_kws_parity.json` |

Non-Windows fallback root: `~/.local/share/voiceos` (graceful default
only — the app is supported on Windows only).

## Runtime layout

```
%LOCALAPPDATA%\VoiceOS/
├── voiceos.db            # settings, history, applications
├── file_index.db         # file/folder search index
├── models/{kws,stt,tts}/ # speech models (not distributed)
├── logs/                 # voiceos.log (1 MB × 5), boot_diag.log
├── cache/
├── reports/              # diagnostic outputs (e.g. KWS parity)
└── screenshots/          # TAKE_SCREENSHOT output
```

## Fresh vs. existing installations

**Fresh install** — runtime dirs are created on demand; HUD monitor
defaults to `auto` → primary display; microphone defaults to the
Windows default input; missing models produce `[FAIL]` diagnostics
from `verify_installation.py`, not crashes.

**Upgrade** — `voiceos.db`, settings, monitor/mic preferences and
models are used unchanged. The legacy `<repo>\data\file_index.db` is
copied once to `<root>\file_index.db` via the SQLite backup API,
verified with `PRAGMA integrity_check`, and the migration is
idempotent (skipped when the destination already has content). The
source file is never deleted; old log files under `<repo>\logs\` are
left untouched.

## Example — custom data location

```powershell
$env:VOICEOS_HOME = "D:\VoiceOSData"
.\scripts\run.ps1
```

Or persist it in `.env`:

```
VOICEOS_HOME=D:\VoiceOSData
```

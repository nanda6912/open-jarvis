# Development Setup

## Clone and install

```powershell
git clone https://github.com/nanda6912/open-jarvis.git
cd Jarvis
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1 -Dev        # .venv + runtime & dev deps
.\scripts\verify_installation.py
```

Requires Python 3.12+ (3.13 verified) on Windows 10/11 x64. Speech
models are not in the repo — install them per
[configuration/speech-models.md](../configuration/speech-models.md)
before expecting voice features to work; the test suite runs without
them (fixtures + null engines).

## Running from source

```powershell
.\.venv\Scripts\python.exe run.py            # console/debug
.\scripts\run.ps1 -Console                   # same, via script
.\scripts\run.ps1                            # detached
.\.venv\Scripts\python.exe run.py --startup status   # headless CLI
```

`run.py` and `scripts/` insert the repo root into `sys.path`; imports
use the `src.<area>.<module>` convention.

## Logs

- `%LOCALAPPDATA%\VoiceOS\logs\voiceos.log` — rotating app log (INFO+).
- `%LOCALAPPDATA%\VoiceOS\logs\boot_diag.log` — startup stage timings
  (elapsed since process creation) — first stop for slow-start issues.

## Project layout

See [architecture/project-structure.md](../architecture/project-structure.md)
and the root README's structure section.

## Debugging tools

| Tool | Purpose |
|---|---|
| `boot_diag.log` | Startup stage markers |
| `voiceos.log` | Full application log |
| `VOICEOS_KWS_PARITY_DIAGNOSTIC=1` | KWS frame-level parity recorder → `<runtime>/reports/v1074_production_kws_parity.json` |
| `scripts/diagnose_wake_word_input.py` | Capture-time audio health |
| `scripts/probe_hud_geometry.py` | HUD geometry probe |
| `scripts/benchmark_kws.py` / `benchmark_stt.py` / `benchmark_v105_models.py` | Offline model benchmarks → JSON/MD reports |
| `scripts/compare_live_kws_replay.py` | Replay captured audio through KWS |
| `scripts/record_eval_samples.py` | Record new eval WAVs per device |
| `scripts/test_v*.py`, `test_all_applications.py`, `test_file_folder_discovery.py` | **Manual/hardware validation** — open real windows/apps; run only when supervised |

## Conventions

See [coding-guidelines.md](coding-guidelines.md).

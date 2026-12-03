# Diagnostics

Where to look when something misbehaves.

## Log files

| File | Contents |
|---|---|
| `%LOCALAPPDATA%\VoiceOS\logs\voiceos.log` | Rotating application log (1 MB × 5, INFO+). Override dir: `VOICEOS_LOG_DIR`. |
| `%LOCALAPPDATA%\VoiceOS\logs\boot_diag.log` | Startup stage markers with elapsed-since-process-creation timings — first stop for slow-start diagnosis. |

## Boot diagnostics

`src/core/boot_diag.py::mark()` records stage timings during startup.
If VoiceOS feels slow to become ready, compare marker timestamps in
`boot_diag.log`.

## Voice pipeline diagnostics

- `src/voice/recognition_taxonomy.py` — canonical categories
  (`capture_failed`, `no_audio_received`, `vad_rejected`,
  `vad_accepted`, `stt_empty_transcript`, `stt_transcript_produced`,
  `stt_exception`, `intent_unknown`, `entity_missing`,
  `entity_ambiguous`, `handler_failed`, `command_executed`) used to
  classify every recognition outcome in logs/history.
- `WakeWordDetectionService` keeps rolling 1 s activity windows,
  inference timing, queue depth/drop counters and per-attempt speech
  diagnostics (bounded, in-memory).
- `VoiceSessionController` records interaction timings and every
  recognition outcome to `command_history` (`voiceos.db`).

## KWS parity diagnostic (opt-in)

```powershell
$env:VOICEOS_KWS_PARITY_DIAGNOSTIC = "1"
.\scripts\run.ps1
```

Records bounded in-memory diagnostic data (metadata/hashes, never raw
PCM) and writes `<runtime>/reports/v1074_production_kws_parity.json`.
Used by `src/voice/kws_parity_diagnostic.py` and the legacy HUD probe.
Diagnostic only — off by default.

## Offline benchmarks & replay

| Script | Purpose |
|---|---|
| `scripts/benchmark_kws.py` | KWS detection benchmark over WAV manifests |
| `scripts/benchmark_stt.py` | STT WER/CER eval over manifests |
| `scripts/benchmark_v105_models.py` | Sweeps STT model dirs × eval sets |
| `scripts/compare_live_kws_replay.py` | Replay captured audio through production KWS |
| `scripts/voice_recognition_benchmark.py` | User-paced physical trials (kws/kws-neg/stt) — never reaches command handlers |
| `scripts/diagnose_wake_word_input.py` | Capture-time audio health |
| `scripts/probe_hud_geometry.py` | HUD geometry/window probe |
| `scripts/record_eval_samples.py` | Record new eval WAVs per device |

Methodology notes for the physical benchmark:
[project/archive/VOICE_RECOGNITION_BASELINE_REPORT.md](../project/archive/VOICE_RECOGNITION_BASELINE_REPORT.md).

## Database inspection

- `voiceos.db` — `user_settings` (mic/HUD/startup prefs),
  `command_history` (transcripts + outcomes), `applications`.
- `file_index.db` — `fs_items` file/folder index (names/metadata only).

Both are SQLite — inspect with any SQLite browser; paths resolved per
[configuration/environment-variables.md](../configuration/environment-variables.md).

## Manual hardware validation

`scripts/test_v*.py`, `test_all_applications.py`,
`test_file_folder_discovery.py` are interactive scripts that open real
windows/apps — run only when you can supervise them. They are **not**
part of the pytest suite.

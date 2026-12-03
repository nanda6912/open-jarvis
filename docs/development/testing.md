# Testing

## Running the suite

```powershell
.\.venv\Scripts\python.exe -m pytest              # full suite
.\.venv\Scripts\python.exe -m pytest -q tests/test_voice.py
.\.venv\Scripts\python.exe -m pytest --collect-only -q
.\.venv\Scripts\python.exe -m pytest -q -m "not slow"
```

`pytest.ini`: `pythonpath = .`, `testpaths = tests`, marker `slow`
(for model-loading tests). Tests use `tmp_path`/temporary DBs — real
user data is never touched (except tests that monkeypatch
`VOICEOS_DATA_DIR`).

## Current baseline (audit 2026-11-21)

| Metric | Value |
|---|---|
| Collected | 1455 |
| Passed | 1445 |
| Failed | 10 |
| Duration | ~8 min 20 s |

Known failures:

- `tests/test_browser_control.py` — **7 failures** at fixture setup:
  helpers pass `AppInfo(exe_name=...)` but the constructor takes
  `exe_path`. Test/source API mismatch in the uncommitted browser work.
- `tests/test_live_reliability.py::TestRecordedCommandPipeline::test_fixture[hey_jarvis.wav]`
  — Moonshine transcribes the fixture as "Hage-arvis". Documented model
  limitation; **do not skip or weaken the test**.
- `tests/test_v10751_production_trace.py::TestStability::test_repeated_standby_handovers_stable`
  — detection generation counter did not increment on standby handover
  (`assert 1 > 1`).
- `tests/test_wake_diagnostics_v106.py::test_engine_reset_on_standby_handover`
  — test double lacks `_retiring_detectors` (`AttributeError` in
  `MicrophoneController._detector_slot_available`).

Also observed during full runs: rotating-log `PermissionError` when
another process holds `voiceos.log`, and shutdown-time
`ValueError: I/O operation on closed file` — test-environment logging
noise, not product crashes.

## Layout

```
tests/
├── fixtures/
│   ├── commands/            # command WAVs + manifest.json
│   ├── live/                # live-capture samples
│   ├── physical/intel/      # Intel-array mic recordings (r1-r3)
│   ├── command_corpus.json  # intent corpus
│   ├── eval_manifest.json   # STT eval set
│   ├── eval_physical_intel.json / eval_physical_realtek.json
│   └── kws_benchmark_manifest.example.json
└── test_*.py                # 56 modules
```

Coverage areas: core/config/storage (`test_application`,
`test_configuration`, `test_database`, `test_single_instance`,
`test_startup_manager`), voice pipeline (`test_voice`, `test_mic_pipeline`,
`test_dynamic_mic`, `test_intel_array_wake_detection`,
`test_post_standby_recognition`, `test_standby_watchdog`,
`test_vad_*`, `test_wake_*`, `test_detector_ownership`,
`test_audio_recovery`), recognition (`test_live_reliability`,
`test_intent_accuracy`, `test_speech_accuracy_v105`,
`test_voice_command_accuracy`, `test_command_corpus`,
`test_vad_segmentation_v105`), controllers/monitors (`test_monitor_*`,
`test_app_*`, `test_dynamic_discovery`), HUD (`test_hud_v107`,
`test_hud_v108_*`), system ops (`test_p0_p1_system_ops`,
`test_p2_awareness`, `test_windows_system_control`, `test_task*`),
browser (`test_browser_control` — currently red at setup).

## Fixture policy

- **Never modify reference WAVs** to make a test pass.
- Physical recordings (`tests/fixtures/physical/intel/`,
  `eval_physical_*.json`) are hardware-specific regression data — keep
  them; they measure real array-microphone performance.
- Negative samples (`silence.wav`, `background_speech.wav`,
  `open_nonexistent.wav`) guard against false activations.
- New commands should add corpus entries + fixture audio where
  practical.
- Mock Windows APIs/COM/pycaw at the boundary; match real constructor
  signatures in test doubles.

## Flaky / infrastructure notes

- A rare native access violation was once observed in a full-suite run
  (`test_v1071_hotfix.py`, Qt offscreen HUD windows) that does not
  reproduce in isolation — treat as flaky infrastructure, re-run to
  confirm.
- Timing-sensitive tests exist around suspend/resume and standby
  handover; the detector-retirement/generation area is currently the
  most fragile (see the two failing tests above).

## Benchmarks & physical validation (manual)

Offline model benchmarks live in `scripts/` and write JSON/Markdown
reports under the runtime `reports/` dir or an explicit `--output`:

- `benchmark_kws.py --manifest tests/fixtures/kws_benchmark_manifest.json`
- `benchmark_stt.py --model-dir <dir> --eval <manifest>`
- `benchmark_v105_models.py` — sweeps STT model dirs × eval sets
- `compare_live_kws_replay.py` — replay captured audio through KWS
- `record_eval_samples.py` — record new eval WAVs per device
- `scripts/test_v*.py`, `test_all_applications.py`,
  `test_file_folder_discovery.py` — interactive hardware validation;
  run only when supervised.

Automated tests are mocked/fixture-based — they do **not** prove
physical microphone, speaker, HUD or real-model behavior.

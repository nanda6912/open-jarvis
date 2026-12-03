# Voice Recognition Features

Wake-word detection, speech-to-text, text-to-speech and session
management — the core voice loop. Implementation: `src/voice/` +
`src/controllers/microphone_controller.py`.

## Wake-word detection — "Hello Jarvis"

- **Status:** implemented; requires the KWS model files
  ([model setup](../configuration/speech-models.md)).
- **How:** `WakeWordDetectionService` runs per-frame inference through
  `SherpaOnnxKeywordSpotter` (sherpa-onnx Zipformer
  `kws-zipformer-gigaspeech-3.3M`, `keywords_jarvis.txt`).
- **Threshold:** `voice.wake_word_threshold` = 0.25; ~3 s cooldown.
- **Extras:** rolling 1 s diagnostics windows, activity-window stats,
  optional async rescore (`kws_rescore.py`) that re-checks missed
  windows on a separate thread, offline benchmark
  (`kws_benchmark.py` + `scripts/benchmark_kws.py`), opt-in parity
  diagnostic (`VOICEOS_KWS_PARITY_DIAGNOSTIC=1`).
- **Files:** `src/voice/wake_word_engine.py`,
  `wake_word_detection_service.py`, `kws_rescore.py`,
  `controllers/microphone_controller.py`.
- **Tests:** `test_wake_*.py`, `test_kws_parity_diagnostic_v10741.py`,
  `test_v108_task2_kws_benchmark.py`, `test_v108_async_rescore.py`,
  `test_intel_array_wake_detection.py`, `test_detector_ownership.py`,
  `test_standby_watchdog.py`.
- **Limitations:** English only; accuracy depends on mic placement —
  see [troubleshooting/audio-and-microphone.md](../troubleshooting/audio-and-microphone.md).

## Speech-to-text

- **Status:** implemented; requires STT model files.
- **How:** energy VAD (`SpeechRecognitionService`) segments utterances
  (pre-roll, hangover, 0.3–15 s bounds, adaptive noise floor) →
  `SherpaOnnxRecognizer` (Moonshine `base-en-int8`, `tiny-en-int8`
  optional via `voice.stt_engine`).
- **Files:** `src/voice/speech_recognition_service.py`, `stt_engine.py`,
  `recognition_taxonomy.py`.
- **Tests:** `test_vad_segmentation_v105.py`, `test_vad_recovery.py`,
  `test_speech_accuracy_v105.py`, `test_v108_task4_stt_diagnostics.py`,
  `test_live_reliability.py`.
- **Limitations:** English only; short/mumbled commands are imperfect —
  the `hey_jarvis.wav` fixture is transcribed "Hage-arvis" (known,
  documented, not masked). See
  [troubleshooting/speech-recognition.md](../troubleshooting/speech-recognition.md).

## Text-to-speech

- **Status:** implemented; requires TTS model files.
- **How:** `SherpaOnnxSynthesizer` (VITS/Piper `en_US-lessac-medium-int8`,
  speed `voice.tts_speed`) → `SpeechOutputService` queue → sounddevice
  playback. Capture is paused during playback (audio gate). A measured
  RMS envelope drives the HUD.
- **Acknowledgement modes:** `voice.ack_mode` = `full` / `quick`
  (`voice.quick_ack_response`) / `silent`.
- **Files:** `src/voice/tts_engine.py`, `speech_output_service.py`,
  `tts_text.py`.
- **Tests:** `test_quick_acknowledgement.py`,
  `test_conversation_response_latency.py`, `test_p0_p1_system_ops.py`.

## Voice sessions

- **Status:** implemented.
- **Behavior:** wake → activation response → command loop → exit phrase
  or 60 s inactivity timeout (`voice.session_timeout_seconds`) →
  standby. Duplicate suppression, wake-variant handling, pending
  confirmation/clarification priority, misheard-command recovery
  (`src/commands/recovery.py`), command history recording.
- **Files:** `src/voice/voice_session_controller.py`,
  `src/core/session_manager.py`, `src/core/state_manager.py`.
- **Tests:** `test_voice.py`, `test_voice_reliability.py`,
  `test_post_standby_recognition.py`, `test_wake_word_after_session.py`,
  `test_wake_cycles.py`, `test_v10751_production_trace.py`.

## Device management & recovery

- **Status:** implemented.
- **Behavior:** auto or pinned microphone (tray selector /
  `user_settings`), Windows-default following, hot-plug monitor,
  suspend/resume recovery via `WM_POWERBROADCAST` + watchdogs,
  bounded retries with backoff, single-consumer detector protocol.
- **Files:** `src/controllers/microphone_controller.py`,
  `src/voice/audio_device_manager.py`, `audio_capture_service.py`.
- **Tests:** `test_mic_pipeline.py`, `test_dynamic_mic.py`,
  `test_audio_recovery.py`, `test_detector_ownership.py`,
  `test_standby_watchdog.py`, `test_v1075_reliability.py`.

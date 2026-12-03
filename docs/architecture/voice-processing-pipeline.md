# Voice Processing Pipeline

End-to-end audio path. All components live under `src/voice/` and
`src/controllers/microphone_controller.py`; the Qt-facing bridge is
`VoiceSignals` in `src/voice/audio_worker.py`.

## Audio capture

- `AudioCaptureService` (`src/voice/audio_capture_service.py`) opens a
  `sounddevice` input stream and pushes frames into a **bounded queue**.
  Audio is converted to 16 kHz mono float32.
- `AudioDeviceManager` (`src/voice/audio_device_manager.py`) enumerates
  input devices, assigns stable IDs, and reports supported sample rates
  and channel counts (multi-channel devices such as the Intel array are
  opened with up to 4 channels and a strongest-channel selection is
  applied).
- `MicrophoneController` owns the stream lifecycle: auto vs. pinned
  device selection (persisted in `user_settings`), Windows-default
  following, hot-plug monitoring, suspend/resume recovery
  (`WM_POWERBROADCAST` + clock-drift fallback), standby watchdogs, and
  the **detector-retirement protocol** that guarantees only one worker
  ever drains the shared frame queue.
- `SpeechOutputService` can **pause capture** while Jarvis speaks so
  TTS playback never feeds back into STT/KWS.

## Wake-word detection (standby)

- `WakeWordDetectionService` (`src/voice/wake_word_detection_service.py`)
  consumes frames while the app is in standby. For each frame it calls
  `engine.process()`.
- Engine: `SherpaOnnxKeywordSpotter`
  (`src/voice/wake_word_engine.py`) — sherpa-onnx Zipformer
  `kws-zipformer-gigaspeech-3.3M`, keyword file `keywords_jarvis.txt`
  (BPE-tokenized "hello jarvis" pronunciation variants). Falls back to
  `NullWakeWordEngine` when model files are missing.
- Threshold `voice.wake_word_threshold` (default **0.25**), cooldown
  ~3 s, plus activity-window diagnostics and optional async rescore
  jobs (`src/voice/kws_rescore.py`; shared with the offline benchmark
  `kws_benchmark.py`).
- On detection it emits `VoiceSignals.wakeWordDetected` →
  `VoiceOSApplication.on_wake_word()` → state `STANDBY → ACTIVATED`.

## Speech recognition (session)

- `SpeechRecognitionService` (`src/voice/speech_recognition_service.py`)
  runs an **energy VAD**: adaptive threshold tracking a noise floor
  (bounded by `voice.stt_speech_threshold`, default 0.01), pre-roll
  (~0.3 s), silence hangover (~1 s), minimum utterance (~0.3 s) and a
  hard cap (~15 s).
- Completed utterances go to `SherpaOnnxRecognizer`
  (`src/voice/stt_engine.py`) — sherpa-onnx **Moonshine**
  (`moonshine-base-en-int8` preferred; `tiny-en-int8` also supported via
  `voice.stt_engine`), English only. `prepare_utterance` resamples and
  normalizes PCM. `NullSpeechRecognizer` is the no-model fallback.
- Failure taxonomy (`src/voice/recognition_taxonomy.py`) classifies
  every no-speech outcome (`capture_failed`, `no_audio_received`,
  `vad_rejected`, `vad_accepted`, `stt_empty_transcript`,
  `stt_transcript_produced`, `stt_exception`) for diagnostics.
- Transcripts are emitted as `VoiceSignals.transcriptReceived` and
  routed by `VoiceSessionController`.

## Text-to-speech

- `SherpaOnnxSynthesizer` (`src/voice/tts_engine.py`) — sherpa-onnx
  **VITS/Piper** `en_US-lessac-medium-int8` (22050 Hz), speed via
  `voice.tts_speed` (default 1.0); null-engine fallback.
- `SpeechOutputService` (`src/voice/speech_output_service.py`) queues
  synthesis/playback on a worker, pauses mic capture during playback,
  resamples output, and emits a measured RMS **envelope**
  (`VoiceSignals.ttsEnvelope`) that drives the HUD's speaking
  visualization.
- `tts_text.py` normalizes numbers, units, CamelCase and file paths
  into speakable text before synthesis.
- Acknowledgement verbosity is configurable: `voice.ack_mode` =
  `full` / `quick` (`voice.quick_ack_response`, default "Yes.") /
  `silent`.

## Threading model

```mermaid
flowchart LR
    subgraph GUI["GUI thread (Qt)"]
        APP[VoiceOSApplication]
        VSC[VoiceSessionController]
        SIG[VoiceSignals]
        HUD[HUD / MainWindow / Tray]
    end
    subgraph Workers["Worker threads (no Qt)"]
        MIC[MicrophoneController]
        CAP[AudioCaptureService callback]
        KWS[WakeWordDetectionService]
        VAD[SpeechRecognitionService]
        TTS[SpeechOutputService]
    end
    CAP -->|bounded queue| KWS
    CAP -->|bounded queue| VAD
    KWS -->|signals| SIG
    VAD -->|signals| SIG
    TTS -->|signals/envelope| SIG
    MIC -->|signals| SIG
    SIG -.->|queued delivery| VSC
    SIG -.-> HUD
    VSC -->|dispatch| REG[CommandRegistry]
```

- PortAudio runs its own callback thread feeding the capture queue.
- KWS, VAD/STT and TTS each run dedicated workers; the GUI thread only
  receives queued `VoiceSignals` — no worker touches Qt objects.
- `MicrophoneController` enforces a single live consumer of the shared
  frame queue via detector generations and a retiring-detector list.

## Data flow per voice turn

```mermaid
flowchart TD
    A[Mic frames 16kHz f32] --> B{Standby?}
    B -->|yes| C[KWS per-frame inference]
    C -->|score ≥ 0.25, cooldown ok| D[wakeWordDetected → ACTIVATED + ack TTS]
    B -->|session active| E[VAD segmentation]
    E -->|utterance 0.3–15s| F[Moonshine STT]
    F -->|transcript| G[VoiceSessionController]
    G --> H[duplicate/exit/wake-variant checks]
    H --> I[RuleBasedIntentRecognizer]
    I --> J[CommandRegistry → handler → controller]
    J --> K[CommandResult → TTS response + history]
    K --> L{timeout / Goodbye Jarvis?}
    L -->|yes| M[standby]
    L -->|no| E
```

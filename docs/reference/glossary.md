# Glossary

Project terminology used across the docs and codebase.

| Term | Meaning |
|---|---|
| **VoiceOS / Jarvis** | The application; "Jarvis" is the assistant persona and default wake-word target. |
| **Wake word / KWS** | Keyword spotting — detecting "Hello Jarvis" in the audio stream. Engine: sherpa-onnx Zipformer `kws-zipformer-gigaspeech-3.3M`. |
| **STT** | Speech-to-text. Engine: sherpa-onnx Moonshine (`moonshine-base-en-int8` default). |
| **TTS** | Text-to-speech. Engine: sherpa-onnx VITS/Piper (`en_US-lessac-medium-int8`). |
| **VAD** | Voice activity detection — energy-based utterance segmentation in `SpeechRecognitionService`. |
| **Session** | The window between wake-word activation and exit/timeout (default 60 s). States: STANDBY → ACTIVATED → LISTENING → PROCESSING → EXECUTING → CONFIRMATION. |
| **Intent** | A string name produced by `RuleBasedIntentRecognizer` (e.g. `OPEN_APPLICATION`) plus extracted `entities`. Not an enum. |
| **Registry / allowlist** | `CommandRegistry` — the only path from intent to execution; checks permissions and validates entities. |
| **Handler** | `CommandHandler` implementation in `src/commands/*_handlers.py`; thin adapter from intent to controller. |
| **Controller** | `src/controllers/*` service performing actual Windows/audio work (Win32, pycaw, COM, SQLite). |
| **`_Svc`** | Bundle of all controllers passed to handler factories by `create_app_registry()`. |
| **`CommandResult`** | Structured handler outcome: success/message/data/error/executated/permission/`confirmation_required`/`ambiguous`/`options`. |
| **Confirmation** | Spoken yes/no gate for destructive operations, driven by `confirmation_required` + session `_pending_confirm`. |
| **Clarification** | Ambiguity resolution ("did you mean X or Y?", ordinal/name/cancel) driven by `ambiguous` + `options`. |
| **Misheard recovery** | `MisheardCommandRecovery` — conservative fuzzy reinterpretation of garbled transcripts against running apps. |
| **HUD** | Holographic heads-up display — `CompactHologramHUD` OpenGL orb overlay (V10.8). Legacy: `HologramHUD` (V10.7). |
| **`VoiceSignals`** | `QObject` in `src/voice/audio_worker.py` — the only worker→GUI signal bridge (queued connections). |
| **Runtime root** | `%LOCALAPPDATA%\VoiceOS` (or `VOICEOS_HOME`) — all models, DBs, logs, screenshots live here, outside the repo. |
| **Null engine** | Fallback STT/TTS/KWS implementation used when model files are missing — app runs but voice features are inert. |
| **Audio gate** | `SpeechOutputService` pausing mic capture during TTS playback to prevent feedback. |
| **Detector retirement** | `MicrophoneController` protocol ensuring only one live worker consumes the shared audio frame queue. |
| **Null engine / fail-soft** | Design rule: missing optional components degrade with warnings, never crash. |

# Coding Guidelines

Conventions distilled from the existing codebase. Follow them to keep
the architecture intact.

## Language & style

- Python 3.12+; compact, idiomatic code.
- `from __future__ import annotations` at module top (existing
  convention).
- Type hints on public APIs; `Protocol` classes for engine
  interfaces (`SpeechRecognizer`, `SpeechSynthesizer`, wake-word
  engine).
- Comments explain **why**, not what — the codebase is deliberately
  light on noise comments.
- No new dependencies without need — the stack is intentionally small
  (PySide6, sherpa-onnx, sounddevice, numpy, pycaw, python-dotenv,
  pytest). If you add one, update `requirements.txt` (the authoritative
  dep list — `pyproject.toml` currently declares metadata only).

## Architectural rules (do not break)

1. **Qt stays in `src/ui`.** `src/core`, `src/voice`, `src/commands`,
   `src/controllers` must not import Qt. Cross-thread communication is
   exclusively through `VoiceSignals` (`src/voice/audio_worker.py`)
   queued signals or injected plain callbacks.
2. **Handlers are thin, controllers are thick.** Handlers translate
   entities → `_Svc` controller calls → `CommandResult`. OS/Win32 logic
   belongs in `src/controllers/`.
3. **The registry is the allowlist.** A command exists only if the
   recognizer produces the intent AND a handler is registered.
4. **Graceful degradation.** Missing models → null engines; missing
   services → structured error results; HUD failure must never stop
   voice. Follow this pattern for new components.
5. **Offline-first.** No cloud calls, no telemetry, no new required
   network dependencies.
6. **Runtime data outside the repo.** Resolve all paths through
   `src/core/paths.py`; never write runtime state into the checkout.
7. **No secrets in code or docs.**

## Threading

- GUI thread owns all Qt objects.
- Workers: PortAudio callback → bounded queue → KWS worker, VAD/STT
  worker, TTS worker, mic monitor/watchdog threads.
- `MicrophoneController`'s detector-retirement protocol guarantees a
  single live consumer of the shared frame queue — preserve it if you
  touch mic/detector lifecycle (see
  [development/testing.md](testing.md) for the currently fragile area).

## Commands & permissions

- Intent names are plain strings produced by
  `RuleBasedIntentRecognizer` — add new intents as new string names,
  ordered after more specific existing rules.
- Declare `permission = PERMISSION_SAFE` or `PERMISSION_SYSTEM` on
  handlers (`PERMISSION_DESTRUCTIVE` exists but is currently ungranted).
- For destructive operations return `CommandResult(confirmation_required=True)`
  — the session controller's yes/no flow handles the rest.
- Return honest results: report actual placement/verification, never
  claim success you didn't check (see `MonitorManager` post-move
  verification as the model).

## Tests

- pytest, heavily mocked; real Win32/audio/models are faked or
  fixture-driven.
- Match real constructor signatures in test doubles — the current
  `test_browser_control.py` failures come from an `AppInfo(exe_name=)`
  vs `exe_path` mismatch.
- Never modify reference WAV fixtures to make a test pass.
- See [testing.md](testing.md).

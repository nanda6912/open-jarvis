# Speech Recognition Issues

STT accuracy, mishearings and VAD behavior. Code:
`src/voice/speech_recognition_service.py`, `stt_engine.py`,
`src/commands/intent.py`, `src/commands/recovery.py`.

## Known mishearings (confirmed)

- `tests/fixtures/**/hey_jarvis.wav` transcribes as **"Hage-arvis"**
  with Moonshine Base INT8 — a documented model limitation; the failing
  test is intentionally left visible.
- Observed production mishearings already have narrow aliases (e.g.
  "Sheep my computer." → `SLEEP_COMPUTER`, "Shed down" → shutdown) —
  each still requires the full command shape.

## Commands not understood (UNKNOWN intent)

- Recognition is **rule-based regex**, not free-form NLU. Phrasing
  matters; check [reference/command-reference.md](../reference/command-reference.md)
  for supported shapes and add alias rules in `intent.py` if a common
  phrasing is missing.
- `MisheardCommandRecovery` (`src/commands/recovery.py`) only retries
  against **currently-running applications** — it cannot fix general
  transcription errors.
- Weak/ambiguous matches produce a clarification question instead of
  acting — answer it or rephrase.

## Utterance cut off or too long

- VAD bounds: minimum ~0.3 s, maximum ~15 s, silence hangover ~1 s,
  pre-roll ~0.3 s. Very short commands may be rejected; very long ones
  are capped.
- `voice.stt_speech_threshold` (default 0.01) sets the VAD ceiling; the
  adaptive noise floor tracks ambient sound. Noisy environments raise
  the effective threshold — see
  [audio-and-microphone.md](audio-and-microphone.md).

## Empty transcript after speaking

`vad_accepted_stt_empty` gets a throttled spoken clarification. If it
persists, check `voiceos.log` for `stt` errors and confirm the STT
model files are complete (`verify_installation.py`).

## Improving accuracy (developer notes)

- STT model choice: `voice.stt_engine` supports `auto`, `moonshine`,
  `transducer`, `whisper`, `nemo_ctc` — but only Moonshine model files
  are documented/tested; other engines need their own model dirs.
- Benchmarks: `scripts/benchmark_stt.py`,
  `scripts/benchmark_v105_models.py` measure WER/CER on eval manifests
  (`tests/fixtures/eval_*.json`). Physical-trial results are recorded
  in [project/archive/VOICE_RECOGNITION_BASELINE_REPORT.md](../project/archive/VOICE_RECOGNITION_BASELINE_REPORT.md).
- Do **not** modify reference WAV fixtures to force a pass.

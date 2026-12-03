# Audio & Microphone Issues

Covers capture, device selection, wake-word and suspend/resume
problems. Code: `src/controllers/microphone_controller.py`,
`src/voice/audio_capture_service.py`, `audio_device_manager.py`,
`wake_word_detection_service.py`.

## No wake-word detection at all

1. Verify models are installed (`verify_installation.py`) — a null KWS
   engine means standby detection is inert.
2. Check the mic selector in the main window/tray — an unplugged or
   wrong pinned device produces no frames.
3. Check `voiceos.log` for capture errors and watchdog restarts.
4. Run `scripts\diagnose_wake_word_input.py` for capture-time audio
   health (levels, channel stats, drops).

## Wake word works sometimes / missed detections

- **Mic placement and gain matter.** The reference configuration is an
  Intel array + Realtek headset; quiet or distant speech lowers KWS
  confidence below the 0.25 threshold.
- Multi-channel devices use strongest-channel selection — try speaking
  closer to the array or pin a different input in the tray.
- KWS has a ~3 s cooldown after each detection — rapid repeated "Hello
  Jarvis" is ignored by design.
- For offline analysis use `scripts\benchmark_kws.py` with recorded
  WAVs, or `VOICEOS_KWS_PARITY_DIAGNOSTIC=1` for frame-level parity
  data (see [diagnostics](diagnostics.md)).

## Audio cuts out / device disappears

- `MicrophoneController` monitors hot-plug and follows the Windows
  default device when selection is "auto". If you pinned a device that
  was unplugged, reselect "auto" or another device.
- Suspend/resume: recovery uses `WM_POWERBROADCAST` plus a clock-drift
  fallback and post-resume queue flush. If wake detection is dead after
  resume, check `voiceos.log` for watchdog restart entries.

## Jarvis hears itself / TTS feedback

By design `SpeechOutputService` pauses capture while Jarvis speaks
(audio gate). If you still see self-triggering, check logs for gate
state — do not disable the gate.

## Distorted/clipped audio on multi-channel mics

Intel-array-style devices open up to 4 channels; the pipeline selects
the strongest channel via EMA rather than averaging (blind averaging
causes phase cancellation). If your device misbehaves, try pinning a
single-channel input.

## Logs to check

`voiceos.log` — search for `microphone`, `capture`, `wake`,
`watchdog`, `suspend`, `resume`. `audioStats` signals feed the HUD
level meter, useful for visually confirming live input.

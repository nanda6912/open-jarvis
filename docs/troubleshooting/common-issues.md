# Common Issues

Start here for startup, installation and general problems. Deeper
guides: [audio-and-microphone.md](audio-and-microphone.md),
[speech-recognition.md](speech-recognition.md),
[browser-issues.md](browser-issues.md),
[diagnostics.md](diagnostics.md).

## VoiceOS won't start / exits immediately

1. Check `%LOCALAPPDATA%\VoiceOS\logs\voiceos.log` and `boot_diag.log`
   for the failing stage (see [diagnostics](diagnostics.md)).
2. Confirm dependencies: `.\.venv\Scripts\python.exe scripts\verify_installation.py`.
3. Confirm you're launching with the project venv Python, not a
   different interpreter.

## "VoiceOS is already running."

Expected behavior — the single-instance mutex
(`Local\VoiceOS.SingleInstance.v1`) blocks a second process. If no
VoiceOS is visibly running, a crashed process may have left state;
reboot or check Task Manager for `python.exe`/`pythonw.exe` before
assuming a stuck lock (the mutex auto-releases on process exit).

## App runs but Jarvis never responds

Most likely cause: **speech models are not installed**. Without them
the engines degrade to null implementations — wake-word, recognition
and speech are inactive (warnings appear in `voiceos.log`).

- Run `scripts\verify_installation.py` — it lists exactly which model
  files are missing.
- Install models per [configuration/speech-models.md](../configuration/speech-models.md).

Secondary causes:

- Microphone listening toggled off in the tray menu.
- `voice.listening_enabled` / `voice.microphone_enabled` /
  `voice.wake_word_enabled` disabled in settings.
- Wrong/default input device — check the mic selector in the main
  window or tray.

## Commands do nothing / "I didn't understand"

- Speak **"Hello Jarvis"** first and wait for the activation response.
- Session timeout is 60 s — speak the command promptly after waking.
- Ambiguous commands produce a clarification question by design; answer
  it ("the second one", "yes") or rephrase.
- STT mishearings happen — see
  [speech-recognition.md](speech-recognition.md); fuzzy recovery covers
  some cases.

## HUD missing or invisible

- Check tray → HUD show; check `hud.enabled` in settings.
- The HUD fails closed (hidden) if OpenGL/window operations fail —
  check `voiceos.log` for HUD errors; voice continues regardless.
- Multi-monitor: verify `hud.monitor` setting / persisted choice.

## Logs and runtime files in unexpected places

All runtime data resolves under `%LOCALAPPDATA%\VoiceOS\` unless
`VOICEOS_HOME`/related variables override it — see
[configuration/environment-variables.md](../configuration/environment-variables.md).
Check `.env` in the repo root for overrides.

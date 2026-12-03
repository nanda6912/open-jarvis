# Running VoiceOS

## Launch modes

| Command | Behavior |
|---|---|
| `.\scripts\run.ps1` | Starts VoiceOS detached (no console window). |
| `.\scripts\run.ps1 -Console` | Starts with a console for live logging. |
| `python run.py` | Same as above, using whatever interpreter is active. |
| `python run.py --startup status` | Headless: prints auto-start registration status and exits. |
| `python run.py --startup enable` / `disable` | Headless: toggles Windows auto-start. |

`run.py` is a thin launcher: it records boot-timing markers, then calls
`src.main.main()`.

## First-run behavior

- The app starts **minimized to the system tray** (default
  `startup.start_minimized = true`). A one-time balloon notification
  points to the tray icon.
- Only **one instance** runs: a second launch prints
  `VoiceOS is already running.` and exits (Windows named mutex
  `Local\VoiceOS.SingleInstance.v1`).
- Use the tray icon's **Open** to show the main status window, or
  **Hide** to return to tray. Closing the main window hides to tray;
  **Exit Jarvis** quits.

## Auto-start with Windows

Per-user Startup-folder registration — no admin rights:

- Tray menu toggle, or
- `python run.py --startup enable|disable|status`

Implementation: `src/core/startup_manager.py` creates a `VoiceOS.lnk`
shortcut in the per-user Startup folder via PowerShell COM, with a
`.cmd` fallback.

## Using the assistant

1. Say **"Hello Jarvis"** — the HUD orb and tray show activation, and
   Jarvis speaks the configured activation response (default "At your
   service").
2. Speak a command within the session timeout (default 60 s).
3. Say **"Goodbye Jarvis"** or wait for the timeout to return to
   standby.

Supported commands are listed in the
[command reference](../reference/command-reference.md).

## Logs and diagnostics

| File | Contents |
|---|---|
| `%LOCALAPPDATA%\VoiceOS\logs\voiceos.log` | Rotating application log (1 MB × 5). |
| `%LOCALAPPDATA%\VoiceOS\logs\boot_diag.log` | Startup stage timing markers. |

Override locations with `VOICEOS_LOG_DIR` / `VOICEOS_HOME` — see
[environment variables](../configuration/environment-variables.md) and
[diagnostics](../troubleshooting/diagnostics.md).

## Shutdown

Quit via tray **Exit Jarvis** or closing the console window. Shutdown
is ordered: HUD → voice session → STT → TTS → microphone → core state
`STOPPED` → single-instance lock release.

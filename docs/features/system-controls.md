# System Controls & Status

Volume, power management, workstation status, screenshots and Windows
notifications. Handlers: `system_handlers.py`, `system_control_handlers.py`,
`status_handlers.py`; services in `src/controllers/`.

## Volume

| Intent | Example | Mechanism |
|---|---|---|
| `GET_VOLUME` | "What is the volume?" | pycaw default render endpoint |
| `SET_VOLUME` | "Set volume to 40." | Endpoint volume set |
| `INCREASE_VOLUME` / `DECREASE_VOLUME` | "Volume up." / "Volume down." | Step adjustment |
| `MUTE_VOLUME` / `UNMUTE_VOLUME` | "Mute." / "Unmute." | Endpoint mute toggle |

`VolumeController` (`volume_controller.py`) uses pycaw/COM against the
**default** audio endpoint. Limitation: per-app volume is not
supported.

## Power management

| Intent | Example | Mechanism |
|---|---|---|
| `SLEEP_COMPUTER` | "Sleep my computer." | `SetSuspendState` via Win32 |
| `RESTART_COMPUTER` | "Restart my PC." | `shutdown.exe /r /t 15` |
| `SHUTDOWN_COMPUTER` | "Shut down my computer." | `shutdown.exe /s /t 15` |
| `CANCEL_PENDING_POWER_ACTION` | "Cancel shutdown." | `shutdown.exe /a` |

- All power intents return `confirmation_required`; the 15-second
  `shutdown.exe` countdown arms **only after the spoken acknowledgement
  finishes** (session controller's `after_speech` hook).
- Fixed arguments only — spoken text never reaches a shell.
- Mishearing-resistant aliases exist for observed STT errors (e.g.
  "Sheep my computer." → sleep) but still require the full command
  shape.

## Status & awareness

| Intent | Example | Source |
|---|---|---|
| `GET_BATTERY_STATUS` | "What is my battery status?" | `GetSystemPowerStatus` (`PowerStatusController`) |
| `GET_INTERNET_STATUS` | "Am I connected to the internet?" | `NetworkStatusController` (IP Helper) |
| `GET_WIFI_STATUS` / `GET_ETHERNET_STATUS` | "Is Wi-Fi connected?" | WLAN API / IP Helper |
| `TAKE_SCREENSHOT` | "Take a screenshot." | GDI+ virtual-screen capture → PNG in `<runtime>/screenshots` (`ScreenshotController`) |
| `SEND_NOTIFICATION` | "Send a notification saying meeting in five." | `Shell_NotifyIcon` toast (`NotificationController`), sanitized/throttled |

## Limitations

- Battery status reports "no battery" on desktops — handled gracefully.
- Network status reflects adapter state, not actual internet reachability.
- Notifications are best-effort toasts; focus-stealing apps may suppress them.

## Tests

`test_p0_p1_system_ops.py`, `test_p2_awareness.py`,
`test_windows_system_control.py`, `test_task5.py`.

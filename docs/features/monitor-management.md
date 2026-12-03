# Monitor Management

Multi-display awareness: listing monitors, moving windows between
displays, and opening applications on a chosen monitor — plus HUD
placement. Handlers: `src/commands/monitor_handlers.py`; service:
`MonitorManager` (`src/controllers/monitor_manager.py`).

## Supported intents

| Intent | Example phrases | Behavior |
|---|---|---|
| `LIST_MONITORS` | "Which monitors do I have?" | Enumerates displays with logical `DISPLAYn` numbering |
| `GET_PRIMARY_MONITOR` | "Which is the primary monitor?" | Reports primary display |
| `GET_WINDOW_MONITOR` | "Which monitor is Chrome on?" | Maps window → monitor |
| `MOVE_WINDOW_TO_MONITOR` | "Move Chrome to monitor 2." | Moves + verifies placement |
| `MOVE_WINDOW_TO_PRIMARY_MONITOR` | "Move this window to the primary monitor." | Relative move |
| `MOVE_WINDOW_TO_OTHER_MONITOR` | "Move this window to the other monitor." | Relative move |
| `OPEN_APPLICATION_ON_MONITOR` | "Open Notepad on monitor 2." | Launch → wait for window → move → verify |

## How it works

- `MonitorManager` enumerates displays live (`EnumDisplayMonitors`),
  assigns stable logical numbering, resolves primary/relative/
  positional/name queries, and maps windows to monitors via their
  screen geometry.
- Moves report **actual placement** after verification — if Windows
  clamps or reflows the window, the spoken result says where it
  actually landed.
- Default behavior: ordinary `OPEN_APPLICATION` targets the primary
  monitor unless a destination is explicitly named.
- The HUD uses the same monitor resolution (`hud.monitor` setting +
  persisted per-user choice) — see
  [desktop-awareness.md](desktop-awareness.md).

## Limitations

- "Laptop screen" selection is a **heuristic** — Windows does not expose
  panel type; it resolves best-effort (documented in
  [project/known-limitations.md](../project/known-limitations.md)).
- Physical multi-monitor validation is limited to the development
  laptop's two displays.

## Tests

`test_monitor_manager.py`, `test_monitor_commands.py`,
`test_monitor_command_recognition.py`,
`test_monitor_command_accuracy_v105.py`.

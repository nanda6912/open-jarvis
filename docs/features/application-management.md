# Application & Window Management

Open, close, switch, find and inspect applications and their windows.
Handlers: `src/commands/app_handlers.py`; services:
`ApplicationLauncher`, `ProcessMonitor`, `WindowManager`,
`WorkstationLocker`, `ApplicationDiscovery`, `DesktopController`,
`MonitorManager` (`src/controllers/`).

## Supported intents

| Intent | Example phrases | Notes |
|---|---|---|
| `OPEN_APPLICATION` | "Open Chrome.", "Launch Notepad." | Monitor-aware placement when a monitor is named; packaged apps via `Get-StartApps` |
| `OPEN_APPLICATION_ON_MONITOR` | "Open Chrome on monitor 2." | Waits for window, moves it, verifies placement |
| `CLOSE_APPLICATION` | "Close Spotify." | Returns `confirmation_required` |
| `SWITCH_TO_APPLICATION` | "Switch to Notepad." | Focus verification after switch |
| `FOCUS_WINDOW` | "Focus the Chrome window." | Window-level focus |
| `FIND_APPLICATION` | "Find Spotify." | Resolves app identity |
| `LIST_RUNNING_APPLICATIONS` | "What apps are running?" | Informational |
| `LIST_INSTALLED_APPLICATIONS` | "List installed applications." | Uses `ApplicationDiscovery` catalog |
| `REFRESH_APPLICATIONS` | "Refresh applications." | Rebuilds discovery cache |
| `RECENT_APPLICATIONS` | "Show recent applications." | MRU list |
| `MINIMIZE_WINDOW` / `MAXIMIZE_WINDOW` / `RESTORE_WINDOW` | "Minimize Notepad." | Targeted at a named app/window |
| `SHOW_DESKTOP` | "Show desktop." | Win+D chord via `DesktopController` |
| `LOCK_WORKSTATION` | "Lock the PC." | `LockWorkStation` |

## How it works

1. Intent + `application` entity from `RuleBasedIntentRecognizer`.
2. `ApplicationDiscovery` resolves the name to an installed app
   (exe name, product name, package family, window-title evidence —
   `app_identity.py`).
3. `ApplicationLauncher` starts it (AppsFolder launch for packaged
   apps); monitor-aware variants then wait for a matching window,
   move it to the requested work area and **verify actual placement**.
4. Window ops go through `WindowManager` (Win32) or fixed chords via
   `DesktopController`, always after foreground verification.

## Limitations

- Name matching is heuristic — ambiguous matches trigger the
  clarification flow ("did you mean X or Y?") rather than guessing.
- "Close application" always asks for spoken confirmation.
- UWP/packaged apps depend on `Get-StartApps` (PowerShell) succeeding.

## Tests

`test_app_catalog.py`, `test_app_identity.py`, `test_application.py`,
`test_dynamic_discovery.py`, `test_monitor_*.py`,
`test_windows_system_control.py`, `test_p0_p1_system_ops.py`.

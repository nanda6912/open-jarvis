# Windows Desktop & Window Controls

Desktop-level window operations via fixed keyboard chords and Win32
window messages. Handlers: `system_control_handlers.py` +
`app_handlers.py`; services: `DesktopController`
(`src/controllers/desktop_control.py`), `WindowManager`,
`WorkstationLocker` (`src/controllers/windows_automation.py`).

## Supported intents

| Intent | Example phrases | Mechanism |
|---|---|---|
| `SHOW_DESKTOP` | "Show desktop." | Win+D chord |
| `MINIMIZE_ACTIVE_WINDOW` | "Minimize this window." | Win+Down chord |
| `MINIMIZE_WINDOW` / `MAXIMIZE_WINDOW` / `RESTORE_WINDOW` | "Minimize Notepad." | Named-target window ops |
| `RESTORE_ACTIVE_WINDOW` | "Restore this window." | Win+Up / restore chord |
| `CLOSE_ACTIVE_WINDOW` | "Close this window." | Alt+F4 chord — **confirmation required** |
| `SWITCH_NEXT_WINDOW` / `SWITCH_PREVIOUS_WINDOW` | "Switch to the next window." | Alt+Tab chords |
| `SWITCH_NEXT_VIRTUAL_DESKTOP` / `SWITCH_PREVIOUS_VIRTUAL_DESKTOP` | "Move to the next desktop." | Win+Ctrl+Arrow chords |
| `SNAP_ACTIVE_WINDOW_LEFT` / `SNAP_ACTIVE_WINDOW_RIGHT` | "Snap this window left." | Win+Arrow (Aero Snap) chords |
| `LOCK_WORKSTATION` | "Lock the PC." | `LockWorkStation` |

## How it works

- `DesktopController` sends **fixed, hard-coded chords only** — spoken
  text is never translated into keystrokes. Before sending, it verifies
  the expected foreground window so shortcuts never land in the wrong
  application.
- Snap and virtual-desktop switching rely on Windows' built-in
  Aero Snap / virtual-desktop shortcuts — no third-party tools.
- `CLOSE_ACTIVE_WINDOW` returns `confirmation_required`; the session
  controller asks "Are you sure?" and only an explicit yes executes.

## Limitations

- Chord-based ops depend on the foreground window and Windows shell
  behavior; they can be affected by other keyboard-hook software.
- Virtual-desktop commands require Windows 10/11 virtual desktops to
  be enabled.
- Physical validation of every chord on real desktops is ongoing — see
  [project/known-limitations.md](../project/known-limitations.md).

## Tests

`test_windows_system_control.py`, `test_p0_p1_system_ops.py`,
`test_v92.py`, `test_task4.py`/`test_task5.py`/`test_task6.py`.

# Command Reference

Every intent the recognizer can produce and the runtime registry can
execute, grouped by domain. Intent names are the exact strings used in
`src/commands/intent.py` and `src/commands/*_handlers.py`.

Say **"Hello Jarvis"** first, then the command. Phrasing is
rule-based — the examples below are representative; the recognizer
accepts common variations (articles/filler are stripped). Ambiguous
matches produce a clarification question instead of executing;
destructive actions ask for spoken confirmation.

## Time & basic

| Intent | Example phrases |
|---|---|
| `GET_CURRENT_TIME` | "What's the time?", "What time is it?" |
| `GET_CURRENT_DATE` | "What's today's date?", "What day is it?" |
| `END_SESSION` | "Goodbye Jarvis." (handled by the session controller, not the registry) |
| `UNSUPPORTED_WINDOWS_ACTION` | recognized but unsupported action notice |
| `UNKNOWN` | fallback — triggers misheard-command recovery |

## Applications & windows

| Intent | Example phrases | Confirmation |
|---|---|---|
| `OPEN_APPLICATION` | "Open Chrome.", "Launch Notepad." | — |
| `OPEN_APPLICATION_ON_MONITOR` | "Open Notepad on monitor 2." | — |
| `CLOSE_APPLICATION` | "Close Spotify." | yes |
| `SWITCH_TO_APPLICATION` | "Switch to Notepad." | — |
| `FIND_APPLICATION` | "Find Spotify." | — |
| `FOCUS_WINDOW` | "Focus the Chrome window." | — |
| `LIST_RUNNING_APPLICATIONS` | "What apps are running?" | — |
| `LIST_INSTALLED_APPLICATIONS` | "List installed applications." | — |
| `REFRESH_APPLICATIONS` | "Refresh applications." | — |
| `RECENT_APPLICATIONS` | "Show recent applications." | — |
| `MINIMIZE_WINDOW` | "Minimize Notepad." | — |
| `MAXIMIZE_WINDOW` | "Maximize Notepad." | — |
| `RESTORE_WINDOW` | "Restore Notepad." | — |
| `SHOW_DESKTOP` | "Show desktop.", "Get all windows out of the way." | — |
| `LOCK_WORKSTATION` | "Lock the PC." | — |

## Files & folders

| Intent | Example phrases | Confirmation |
|---|---|---|
| `OPEN_FOLDER` | "Open my Downloads folder." | — |
| `OPEN_FILE` | "Open report.pdf." | — |
| `SEARCH_FILES` | "Find report.pdf." | — |
| `SEARCH_FOLDERS` | "Find the Projects folder." | — |
| `SEARCH_LOCAL_ITEMS` | "Search for budget.xlsx." | — |
| `OPEN_LOCAL_ITEM` | "Open the first one.", "Open it." | — |

## Web & browser (Chrome)

| Intent | Example phrases | Confirmation |
|---|---|---|
| `OPEN_WEBSITE` | "Open example.com.", "Open Google.", "Open YouTube." | — |
| `SEARCH_WEB` | "Search Google for cats.", "Search YouTube for X.", "Look up X online" | — |
| `OPEN_NEW_TAB` | "Open a new tab." | — |
| `CLOSE_TAB` | "Close this tab." | yes |
| `REOPEN_CLOSED_TAB` | "Reopen closed tab." | — |
| `NEXT_TAB` / `PREVIOUS_TAB` | "Switch to next tab." / "previous tab" | — |
| `SWITCH_TO_TAB` | "Go to tab 3." | — |
| `REFRESH_PAGE` | "Refresh this page." | — |
| `NAVIGATE_BACK` / `NAVIGATE_FORWARD` | "Go back." / "Go forward." | — |
| `ZOOM_IN` / `ZOOM_OUT` / `RESET_ZOOM` | "Zoom in." / "Zoom out." / "Reset zoom." | — |

## Desktop & window control

| Intent | Example phrases | Confirmation |
|---|---|---|
| `MINIMIZE_ACTIVE_WINDOW` | "Minimize this window." | — |
| `RESTORE_ACTIVE_WINDOW` | "Restore this window." | — |
| `CLOSE_ACTIVE_WINDOW` | "Close this window." | yes |
| `SWITCH_NEXT_WINDOW` / `SWITCH_PREVIOUS_WINDOW` | "Switch to the next window." | — |
| `SWITCH_NEXT_VIRTUAL_DESKTOP` / `SWITCH_PREVIOUS_VIRTUAL_DESKTOP` | "Move to the next desktop." | — |
| `SNAP_ACTIVE_WINDOW_LEFT` / `SNAP_ACTIVE_WINDOW_RIGHT` | "Snap this window left." | — |

## Monitors

| Intent | Example phrases |
|---|---|
| `LIST_MONITORS` | "Which monitors do I have?" |
| `GET_PRIMARY_MONITOR` | "Which is the primary monitor?" |
| `GET_WINDOW_MONITOR` | "Which monitor is Chrome on?" |
| `MOVE_WINDOW_TO_MONITOR` | "Move Chrome to monitor 2." |
| `MOVE_WINDOW_TO_PRIMARY_MONITOR` | "Move this window to the primary monitor." |
| `MOVE_WINDOW_TO_OTHER_MONITOR` | "Move this window to the other monitor." |
| `OPEN_APPLICATION_ON_MONITOR` | (see Applications) |

## System, power & status

| Intent | Example phrases | Confirmation |
|---|---|---|
| `GET_VOLUME` | "What is the volume?" | — |
| `SET_VOLUME` | "Set volume to 40." | — |
| `INCREASE_VOLUME` / `DECREASE_VOLUME` | "Volume up." / "Volume down." | — |
| `MUTE_VOLUME` / `UNMUTE_VOLUME` | "Mute." / "Unmute." | — |
| `SLEEP_COMPUTER` | "Sleep my computer." | yes |
| `RESTART_COMPUTER` | "Restart my PC." | yes |
| `SHUTDOWN_COMPUTER` | "Shut down my computer." | yes |
| `CANCEL_PENDING_POWER_ACTION` | "Cancel shutdown." | — |
| `GET_BATTERY_STATUS` | "What is my battery status?" | — |
| `GET_INTERNET_STATUS` | "Am I connected to the internet?" | — |
| `GET_WIFI_STATUS` / `GET_ETHERNET_STATUS` | "Is Wi-Fi connected?" | — |
| `TAKE_SCREENSHOT` | "Take a screenshot." | — |
| `SEND_NOTIFICATION` | "Send a notification saying meeting in five." | — |

## Internal / not directly dispatchable

- `MOVE_WINDOW` — internal/rescue name normalized into the
  `MOVE_WINDOW_TO_*` intents by the recognizer.
- `MONITOR` — entity/argument token, not a standalone intent.

## Notes

- Phrases above are representative; `intent.py` accepts variations.
  The authoritative rule list is the code, not this table.
- `END_SESSION` is intercepted by `VoiceSessionController` before
  registry dispatch.
- Confirmation column = handler returns `confirmation_required`;
  `PERMISSION_DESTRUCTIVE` exists but is currently ungranted — all
  granted handlers are `safe` or `system`.

# Desktop and Browser Automation

All Windows interaction lives in `src/controllers/`. Handlers never call
these APIs directly — they go through the `_Svc` bundle assembled in
`src/main.py` and passed to every `create_*_handlers(svc)` factory.

## Controller map

| Controller | File | Responsibility | Main APIs |
|---|---|---|---|
| `ProcessMonitor` / `WindowManager` / `WorkstationLocker` / `ApplicationLauncher` | `windows_automation.py` | Process/window enumeration, focus, launch, lock | Toolhelp32, `EnumWindows`, Win32 window messages |
| `AppIdentity` helpers | `app_identity.py` | Match windows↔apps via exe/product/package-family/title evidence | — |
| `ApplicationDiscovery` | `application_discovery.py` | Installed-app index, dedupe, registry watcher, ~600 s background refresh | Registry uninstall keys, Start-menu shortcuts, `Get-StartApps` (PowerShell) for packaged apps |
| `DesktopController` | `desktop_control.py` | Fixed keyboard chords for window/desktop/snap ops | user32 `SendInput` chords; verifies foreground `hwnd` before acting |
| `BrowserController` | `browser_control.py` | Chrome lifecycle + tab/page chords + URL open | Chrome `--new-tab` launch, foreground verification, fixed chords |
| `MonitorManager` | `monitor_manager.py` | Display enumeration, logical numbering, window→monitor mapping | `EnumDisplayMonitors` |
| `FileSystemIndexer` / `FileIndexStore` / `FileSystemService` | `file_system_discovery.py` | Local file/folder index + live fallback + safe open | SQLite (`file_index.db`), `ShellExecute`-style open |
| `FolderOpener` | `folder_opener.py` | Allowlisted known folders | `SHGetKnownFolderPath` + fallbacks |
| `VolumeController` | `volume_controller.py` | Endpoint volume/mute | pycaw + COM (default render endpoint) |
| `PowerManager` | `power_manager.py` | Sleep / restart / shutdown / cancel | `SetSuspendState`; `shutdown.exe /s\|/r /t 15`, `/a` |
| `PowerStatusController` | `power_status_controller.py` | Battery status | `GetSystemPowerStatus` |
| `NetworkStatusController` | `network_status_controller.py` | Internet/Wi-Fi/Ethernet status | WLAN API (`wlanapi`), IP Helper (`iphlpapi`) |
| `ScreenshotController` | `screenshot_controller.py` | Virtual-screen capture → PNG | GDI+ via ctypes |
| `NotificationController` | `notification_controller.py` | Toast notifications | `Shell_NotifyIcon` |
| `MicrophoneController` | `microphone_controller.py` | Mic lifecycle (see voice pipeline doc) | sounddevice, device monitoring |

## Design rules observed in the code

- **Verification before action.** `DesktopController` and
  `BrowserController` verify the expected foreground window before
  sending chords, so shortcuts are never sent to the wrong application.
- **Fixed arguments only.** `PowerManager` invokes `shutdown.exe` with
  a fixed argument set (`/t 15`) — spoken text never reaches a shell.
- **Honest results.** Monitor-aware launches wait for the window,
  move it, then verify actual placement and report where it landed —
  they do not claim success without evidence.
- **Allowlisting.** File/folder opens go through `FolderOpener`'s
  known-folder list or the file index's validated absolute paths;
  dangerous file types require spoken confirmation.

## Application discovery

`ApplicationDiscovery` builds the installed-app catalog used by
`OPEN_APPLICATION`, `FIND_APPLICATION`, `LIST_INSTALLED_APPLICATIONS`
and misheard-command recovery. Sources: registry uninstall entries,
`PATH`/app directories, Start-menu shortcuts, packaged apps via
`Get-StartApps`. Results are cached and deduplicated; a registry
watcher plus a periodic background refresh keep it current.

## Browser control (Chrome)

`BrowserController` (`src/controllers/browser_control.py`, with
handlers in `src/commands/browser_handlers.py`) implements tab, page
and zoom commands:

- Launches Chrome with `--new-tab <url>` when needed, reuses the
  existing window otherwise.
- Sends fixed chords only after verifying Chrome is foreground:
  Ctrl+T (new tab), Ctrl+W-family flows for close (with confirmation),
  Ctrl+Shift+T (reopen), Ctrl+Tab / Ctrl+PgUp/PgDn and Ctrl+1..8 for tab
  switching, F5 / Ctrl+R (refresh), Alt+←/→ (back/forward),
  Ctrl+=/-/0 (zoom).
- "Duplicate tab" is intentionally **not implemented** — Chrome has no
  reliable keyboard shortcut for it.

## Failure behavior

Controller failures surface as `CommandResult(success=False, error=…)`
which the session controller turns into a spoken apology — the voice
session continues. Power operations are the exception by design: they
return `confirmation_required` first and arm only after the spoken
acknowledgement completes.

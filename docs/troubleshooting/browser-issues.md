# Browser Control Issues

Chrome tab/page commands not working. Code:
`src/controllers/browser_control.py`, `src/commands/browser_handlers.py`.

## Commands do nothing at all

1. **Chrome-only** — `BrowserController` targets Google Chrome. Other
   browsers are not supported.
2. **Foreground verification** — chords are sent only after Chrome is
   confirmed as the foreground app. If focus is elsewhere (or a
   full-screen app intercepts), the command is skipped by design —
   this is a safety feature, not a bug.
3. **Model/STT path** — like all commands, the phrase must survive
   wake → VAD → STT → intent. Check `voiceos.log` for the transcript
   and intent actually produced.

## "Open example.com" opens nothing / wrong place

- `OPEN_WEBSITE` launches Chrome with `--new-tab <url>` when Chrome
  isn't running, otherwise reuses the window.
- Known site aliases: Google, YouTube, GitHub, Maps, History,
  Downloads. Arbitrary domains need a recognizable URL shape
  (`example.com`, `https://…`).
- Web search intents (`SEARCH_WEB`) open results in a new tab —
  VoiceOS makes no network calls itself; the browser needs connectivity.

## Close tab asks for confirmation every time

By design — `CLOSE_TAB` returns `confirmation_required`. Say "yes" to
proceed or a cancel phrase to abort. The pending confirmation expires
after a freshness window.

## "Duplicate tab" doesn't exist

Intentionally not implemented — Chrome has no reliable keyboard
shortcut for it (documented limitation).

## Tab switching goes to the wrong tab

Ctrl+Tab chords act on the **foreground** Chrome window. With multiple
Chrome windows, VoiceOS cannot choose which window receives the chord —
focus the intended window first.

## Physical validation status

Browser commands are implemented and unit-tested with mocked
windows/keyboard, but **physical validation on a real desktop is
pending** — see [project/known-limitations.md](../project/known-limitations.md).
Current automated test status: `tests/test_browser_control.py` has
fixture-setup failures (`AppInfo(exe_name=)` vs `exe_path`) — see
[development/testing.md](../development/testing.md).

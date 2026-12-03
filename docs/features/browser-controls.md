# Browser Controls (Chrome)

Tab, page and zoom control of the Google Chrome browser, plus opening
websites — implemented in `src/controllers/browser_control.py`
(`BrowserController`) with handlers in `src/commands/browser_handlers.py`.

> **Status:** implemented and unit-tested with mocked windows/keyboard.
> Physical validation on a real desktop is pending — see
> [project/known-limitations.md](../project/known-limitations.md).

## Supported intents

| Intent | Example phrases | Mechanism |
|---|---|---|
| `OPEN_WEBSITE` | "Open example.com.", "Open Google.", "Open YouTube.", "Open GitHub." | Chrome `--new-tab <url>` launch or reuse |
| `OPEN_NEW_TAB` | "Open a new tab." | Ctrl+T |
| `CLOSE_TAB` | "Close this tab." | Ctrl+W — **confirmation required** |
| `REOPEN_CLOSED_TAB` | "Reopen closed tab." | Ctrl+Shift+T (Chrome native restore) |
| `NEXT_TAB` / `PREVIOUS_TAB` | "Switch to next tab." / "previous tab" | Ctrl+Tab / Ctrl+Shift+Tab |
| `SWITCH_TO_TAB` | "Go to tab 3." | Ctrl+1..8 |
| `REFRESH_PAGE` | "Refresh this page." | F5 / Ctrl+R |
| `NAVIGATE_BACK` / `NAVIGATE_FORWARD` | "Go back." / "Go forward." | Alt+← / Alt+→ |
| `ZOOM_IN` / `ZOOM_OUT` / `RESET_ZOOM` | "Zoom in." / "Zoom out." / "Reset zoom." | Ctrl+= / Ctrl+- / Ctrl+0 |
| `SEARCH_WEB` | "Search Google for Java collections.", "Search YouTube for Python tutorials.", "Google Spring Boot tutorials.", "Look up X online" | Opens results in a new Chrome tab; site aliases for Google/YouTube/Maps/History/Downloads |

## How it works

1. `BrowserController` verifies Chrome is running; if not, it launches
   Chrome (optionally with `--new-tab <url>` for `OPEN_WEBSITE`).
2. Before any chord it verifies **Chrome is the foreground
   application** — shortcuts are never sent to another program.
3. Reuses the existing Chrome window rather than spawning new ones.
4. Closing the last tab follows Chrome's own window behavior;
   "reopen closed tab" uses Chrome's native Ctrl+Shift+T.

## Limitations

- **Chrome only** — other browsers are not targeted.
- **"Duplicate tab" is not implemented** — Chrome has no reliable
  keyboard shortcut for it.
- Multi-window tab switching is best-effort (chords act on the
  foreground window).
- Web search opens the default-engine results page in a new tab;
  VoiceOS itself makes no network calls.

## Tests

`tests/test_browser_control.py` (currently has fixture-setup failures
— see [development/testing.md](../development/testing.md)); intent
coverage in `test_intent_accuracy.py`, `test_command_corpus.py`,
`test_voice_command_accuracy.py`.

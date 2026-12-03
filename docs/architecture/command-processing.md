# Command Processing

How a transcript becomes a Windows action (or a spoken clarification).

## Intent recognition

`RuleBasedIntentRecognizer` (`src/commands/intent.py`) is fully offline
and deterministic — **no ML classifier**. It returns an `Intent`
dataclass:

```python
Intent(name="OPEN_APPLICATION", entities={"application": "notepad"},
       raw_text="open notepad", confidence=1.0)
```

- `name` is a plain string (there is no enum); recognized names are
  listed in [reference/command-reference.md](../reference/command-reference.md).
- `entities` carries extracted arguments: `application`, `folder`,
  `file`/`query`, `amount`/`volume`, `monitor`, `tab`, `url`/`site`,
  `engine`, power/desktop targets, etc.
- Rules are ordered regex patterns plus entity extractors
  (`_extract_app_name`, `_extract_folder`, `_extract_file_query`, …).
  Specific patterns precede generic ones; window/move-verb "rescue"
  paths normalize phrasing before matching.
- Filler stripping (`_strip_filler`) removes leading articles and
  trailing politeness ("please", "for me", "now", "thanks").
  Special cases: "this PC"/"my computer" resolve to File Explorer, not
  an app named "PC Manager".
- Anything unmatched returns `Intent("UNKNOWN", confidence=0.0)`.

## Registry dispatch

```mermaid
flowchart LR
    TX[transcript] --> IR[RuleBasedIntentRecognizer]
    IR -->|Intent + entities| RG[CommandRegistry.execute]
    RG --> P1{handler registered?}
    P1 -->|no| R1[unsupported result]
    P1 -->|yes| P2{permission granted?}
    P2 -->|no| R2[permission_denied]
    P2 -->|yes| P3{entities valid?}
    P3 -->|no| R3[validation error]
    P3 -->|yes| P4[handler.execute svc]
    P4 -->|exception| R4[CommandResult.error]
    P4 -->|ok| R5[CommandResult]
    R5 --> VSC[VoiceSessionController]
    VSC -->|confirmation_required| CONF[CONFIRMATION yes/no]
    VSC -->|ambiguous + options| CLAR[clarification]
    CONF -->|yes| RG
    CLAR -->|resolved| IR
```

`CommandRegistry` (`src/commands/registry.py`) is the **allowlist** —
the only path from intent to execution:

1. Find the registered `CommandHandler` for the intent name; unknown
   intents get a structured "unsupported" result.
2. Check the handler's declared `permission` against
   `GRANTED_PERMISSIONS = {safe, system}` (`PERMISSION_DESTRUCTIVE`
   exists as a constant but is currently ungranted/unused — see note
   below).
3. `handler.validate(entities)` must pass.
4. `handler.execute(entities)` runs inside a guarded boundary;
   exceptions become `CommandResult.error`, never crashes.

`CommandResult` fields: `intent`, `success`, `message` (spoken),
`data`, `error`, `executed`, `permission`, `confirmation_required`,
`ambiguous`, `options`.

### Handlers

Handlers live in `src/commands/*_handlers.py` as `create_*_handlers(svc)`
factories. They are deliberately thin: resolve entities via the
`_Svc` service bundle, call a controller, return a `CommandResult`.
They never speak directly and never call Win32 APIs themselves.

`create_app_registry(svc)` in `src/commands/app_handlers.py` composes:
base handlers (`handlers.py` — only `GET_CURRENT_TIME`,
`GET_CURRENT_DATE`, `UNSUPPORTED_WINDOWS_ACTION` are live; the rest of
that module is legacy stubs), app/window handlers, file handlers,
system (volume/lock) handlers, status handlers, browser handlers
(`browser_handlers.py`), system-control handlers and — when monitor
services are present — monitor handlers.

### Permissions and confirmation

- `PERMISSION_SAFE` — read-only informational.
- `PERMISSION_SYSTEM` — OS-level but non-destructive.
- `PERMISSION_DESTRUCTIVE` — defined, currently not granted by the
  registry.

Destructive *operations* are gated differently: handlers return
`CommandResult(confirmation_required=True, ...)`. The session
controller then enters `CONFIRMATION` state, stores
`_pending_confirm = {"intent": ..., "at": ...}` with a freshness
window, and only an explicit "yes" re-dispatches the command. Cancel
phrases and expiry abort it. This covers: closing applications, closing
tabs, dangerous file types, sleep/restart/shutdown, and the armed
15-second `shutdown.exe` countdown (cancel via "Cancel shutdown" →
`shutdown.exe /a`).

## Session-controller routing

`VoiceSessionController` (`src/voice/voice_session_controller.py`)
processes each transcript in this order:

1. **Empty transcript** → ignored.
2. **Duplicate suppression** — normalized repeats within a short window
   are dropped.
3. **Exit phrase** ("Goodbye Jarvis") or `END_SESSION` intent → end
   session, return to standby.
4. **Repeated wake phrase** → acknowledged without restarting.
5. **Pending confirmation** — yes/no/cancel takes priority over normal
   routing.
6. **Pending clarification** (`ambiguous` results with `options`) —
   ordinal ("the second one"), name, or cancel selection for apps,
   windows and monitors; file/folder searches support contextual
   follow-ups ("open the first one", "open it").
7. **Normal dispatch** → `RuleBasedIntentRecognizer` →
   `CommandRegistry.execute` → `CommandResult` → spoken response via
   TTS → `HistoryRepository` record → back to listening.

If recognition produces `UNKNOWN` or a weak match, `MisheardCommandRecovery`
(`src/commands/recovery.py`) offers conservative fuzzy reinterpretation
against currently-running applications before giving up.

## Timing and diagnostics

The controller records interaction timings and every recognition
outcome (via `recognition_taxonomy.py` categories) into
`command_history` and logs — this is what the reliability test-suite
and diagnostics scripts analyze.

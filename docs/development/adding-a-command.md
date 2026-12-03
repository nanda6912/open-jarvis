# Adding a Command

End-to-end recipe for a new voice command. Worked example uses the
real pipeline for **"open notepad"** → `OPEN_APPLICATION`.

## The pipeline (what you're plugging into)

```text
transcript → VoiceSessionController → RuleBasedIntentRecognizer
  → Intent(name, entities) → CommandRegistry.execute
  → CommandHandler.validate → CommandHandler.execute(svc)
  → controller → CommandResult → spoken response + history
```

## Step 1 — Add the intent

In `src/commands/intent.py`:

- Add recognition rules inside `RuleBasedIntentRecognizer` — compiled
  regex(es) returning `Intent("YOUR_INTENT", entities={...})`.
- Order matters: specific patterns before generic ones (e.g. browser
  rules precede app rules so "open google" isn't treated as an app).
- Reuse/add entity extractors (`_extract_app_name`, `_extract_folder`,
  …) for arguments.
- Unknown input already falls back to `Intent("UNKNOWN")` and then to
  `MisheardCommandRecovery` — no extra work needed.

## Step 2 — Write the handler

Create or extend a `src/commands/<domain>_handlers.py` file:

```python
def create_my_handlers(svc):
    return [MyHandler(svc)]   # or module-level handler objects
```

Handler contract (`src/commands/registry.py` `CommandHandler` protocol):

- `intent_name: str`, `permission` (`PERMISSION_SAFE`/`PERMISSION_SYSTEM`),
  `executable: bool`
- `validate(entities) -> Optional[str]` — return an error string or None
- `execute(entities) -> CommandResult`

Keep it thin: call `svc.<controller>` and wrap the outcome. Example
shape (see `browser_handlers.py`, `system_handlers.py` for real code):

```python
result = svc.my_controller.do_thing(arg)
return CommandResult(
    intent="MY_INTENT", success=result.ok,
    message=result.spoken_message, data=result.details,
)
```

For destructive operations return `confirmation_required=True` instead
of executing immediately — the session controller asks "yes/no".

## Step 3 — Register it

In `src/commands/app_handlers.py::create_app_registry(svc)`, import your
`create_*_handlers` and include it in the composed handler list.
If the feature needs a new service, add it to the `_Svc` bundle and
construct/wire it in `src/main.py` (`_build_services`), including
shutdown ordering.

## Step 4 — Controller (only if needed)

Put OS logic in `src/controllers/`. Follow existing patterns:
small class, ctypes/pycaw/subprocess isolated in methods, verify before
acting, honest return values. Never import Qt.

## Step 5 — Tests

- Intent: add cases to `tests/test_intent_accuracy.py` /
  `tests/fixtures/command_corpus.json` style coverage.
- Handler: mock `svc` (see `tests/test_browser_control.py`,
  `test_p0_p1_system_ops.py` for fake-service patterns).
- Controller: mock the Win32/COM boundary.
- Check real dataclass/constructor signatures before writing fakes.

## Step 6 — Verify

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_intent_accuracy.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

The suite must not regress (current baseline: 1445 passed / 10 failed —
see [testing.md](testing.md)).

## Checklist

- [ ] Intent string + recognizer rule + entity extraction
- [ ] Handler with correct `permission` and `CommandResult` contract
- [ ] Registered in `create_app_registry()`
- [ ] New service wired in `main.py`/`_Svc` if required
- [ ] `confirmation_required` for destructive ops
- [ ] Tests: intent + handler (+ controller if new)
- [ ] No Qt off the GUI thread; no repo-tree writes; offline-only

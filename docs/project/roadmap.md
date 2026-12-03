# Roadmap & Pending Work

There is no formal roadmap document in the repository; this page
collects the verified pending items from
[known-limitations.md](known-limitations.md),
[development/testing.md](../development/testing.md) and the archived
reports. Items are grouped by theme — nothing here is a commitment,
just the current state of known follow-ups.

## Physical validation pending

- **HUD appearance (balanced preset)** — automated tests + one
  real-GPU smoke test; complete physical visual validation pending.
- **HUD above Chrome** — previously reported not working; no
  successful physical re-test on record.
- **HUD click-through and dragging** — implemented and unit-tested;
  full desktop interaction validation pending.
- **Chrome browser/tab commands** — implemented and unit-tested with
  mocks; physical validation on a real desktop pending.
- **STT accuracy on physical mics** — Intel-array recordings decode
  poorly for tested models; capture conditions suspected
  (see archived baseline report).

## Test suite health

- 10 failing tests at last full run (2026-11-21): 7 browser-fixture
  mismatches (`AppInfo(exe_name=)` vs `exe_path`), 1 STT fixture
  mishearing (documented), 2 microphone standby-handover regressions
  around detector generations/`_retiring_detectors`.
- Rotating-log `PermissionError` on rollover when another process
  holds `voiceos.log`; shutdown-time closed-file logging errors.

## Engineering debt (documented, not scheduled)

- `pyproject.toml` declares no dependencies — `requirements.txt` is
  the authoritative list; consider declaring deps properly.
- `src/commands/handlers.py` is a legacy stub module — only three of
  its handlers are live at runtime.
- `src/ui/hologram/hud_window.py` (`HologramHUD`, V10.7) is superseded
  by `CompactHologramHUD` but retained for diagnostics/tests.
- "Laptop screen" monitor selection is heuristic (Windows exposes no
  panel type).
- English-only models; no other languages supported.

## Explicitly not planned/implemented

- No cloud AI, external APIs, auth or telemetry — offline-first is a
  design goal, not a gap.
- No "duplicate tab" browser command (no reliable Chrome shortcut).
- No Linux/macOS support.
- V11 desktop-awareness / future AI integration ideas mentioned in old
  notes are **not** implemented — do not assume they exist.

## Historical context

Dated investigation reports (wake-word recovery, phase-1 reliability,
Windows system control, voice baseline, release readiness, cleanup)
live in [archive/](archive/) — useful background, not current-state
documentation.

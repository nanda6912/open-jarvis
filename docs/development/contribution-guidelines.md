# Contributing

VoiceOS is a personal/offline project currently published on GitHub
without a license file — check with the repository owner before
reusing code (see root README §License).

## Before you start

1. Read [coding-guidelines.md](coding-guidelines.md) — the Qt-free
   core boundary, thin-handlers/thick-controllers rule, registry
   allowlist and graceful-degradation patterns are architectural
   invariants, not style preferences.
2. Check [project/known-limitations.md](../project/known-limitations.md)
   and [development/testing.md](testing.md) for the current failure
   baseline so you can tell your changes apart from pre-existing
   failures.
3. If the working tree has uncommitted changes (e.g. the browser
   feature work), do not overwrite or revert them — they are
   authoritative work in progress.

## Workflow

1. Fork/branch from `main`.
2. Set up per [development-setup.md](development-setup.md).
3. Keep changes scoped; prefer small, reviewable commits.
4. Add tests for new behavior (intent + handler at minimum; see
   [adding-a-command.md](adding-a-command.md)).
5. Run `python -m pytest` — the suite must not regress below the
   documented baseline.
6. Update docs when behavior, commands, configuration or limitations
   change — this `docs/` tree is the authoritative reference.

## What makes a good contribution

- New commands following the intent → handler → controller →
  `CommandResult` pipeline.
- Bug fixes with a regression test where practical.
- Documentation corrections (the docs are verified against source —
  keep them that way).
- Hardware/driver reports with reproduction steps — several features
  are only partially physically validated.

## What to avoid

- Cloud/API-dependent features (offline-first is a design goal).
- New required dependencies without discussion.
- Weakening or deleting tests/fixtures to make failures disappear.
- Machine-specific paths, credentials, or personal data in code/docs.
- Claiming physical validation you haven't performed — the project
  carefully distinguishes automated vs. physical evidence.

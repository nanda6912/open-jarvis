# File and Folder Management

Local file/folder discovery, search and safe opening — fully offline.
Handlers: `src/commands/file_handlers.py`; services:
`FileSystemIndexer`, `FileIndexStore`, `FileSystemService`
(`src/controllers/file_system_discovery.py`), `FolderOpener`
(`src/controllers/folder_opener.py`).

## Supported intents

| Intent | Example phrases | Behavior |
|---|---|---|
| `OPEN_FOLDER` | "Open my Downloads folder." | Allowlisted known folders via `SHGetKnownFolderPath` + fallbacks |
| `OPEN_FILE` | "Open report.pdf." | Resolves via index or live fallback, safe open |
| `SEARCH_FILES` | "Find report.pdf." | Queries the SQLite file index |
| `SEARCH_FOLDERS` | "Find the Projects folder." | Folder-scoped search |
| `SEARCH_LOCAL_ITEMS` | "Search for budget.xlsx." | Combined file/folder search |
| `OPEN_LOCAL_ITEM` | "Open the first one." / "Open it." | Contextual follow-up to a prior search |

Known-folder aliases include desktop, documents, downloads, pictures/
photos, music and videos/movies. "Open this PC"/"my computer" resolve
to File Explorer — never to an app literally named "PC Manager".

## How it works

- `FileSystemIndexer` maintains `file_index.db` (SQLite, `fs_items`
  table) under the runtime dir — **names and metadata only, never file
  contents**. Scans are bounded; a live filesystem fallback covers
  items not yet indexed.
- `FileSystemService` remembers the last search context so follow-up
  phrases ("open the first one", ordinal selection, parent navigation)
  resolve without repeating the query.
- Opens use validated absolute paths through the shell; **dangerous
  file types require spoken confirmation** (`confirmation_required`).
- The legacy project-local `data\file_index.db` is migrated once to the
  runtime dir via the SQLite backup API + integrity check; the source
  file is never deleted.

## Limitations

- Index coverage depends on scan scope/freshness; very recent files may
  require the live fallback (slightly slower first match).
- Search is name/metadata based — no content indexing.

## Tests

`test_p0_p1_system_ops.py`, `test_p2_awareness.py`, `test_task5.py`,
`test_intent_accuracy.py`, `test_command_corpus.py`;
`scripts/test_file_folder_discovery.py` for manual validation.

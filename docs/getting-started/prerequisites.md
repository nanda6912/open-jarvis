# Prerequisites

VoiceOS has a small set of hard requirements and one large optional-but-practical one (speech models).

## Required

| Requirement | Details |
|---|---|
| OS | Windows 10 or 11, 64-bit. This is the only supported platform — several controllers use Win32 APIs (`EnumWindows`, Toolhelp32, `WM_POWERBROADCAST`, pycaw endpoint audio) with no fallback. |
| Python | 3.12 or newer (`pyproject.toml`: `requires-python = ">=3.12"`). Developed and verified on CPython 3.13. |
| Audio input | Any input-capable microphone. The development machine uses an Intel Smart Mic Array plus a Realtek headset microphone; both are supported reference configurations. |
| Disk space | ~1.5 GB free for the three offline speech-model families (not included in the repo). |
| GPU | Not required — all inference runs on CPU via ONNX Runtime (sherpa-onnx). |

## Installed by the setup script

`scripts/setup.ps1` creates `.venv/` and installs the dependencies from
`requirements.txt`:

| Package | Constraint | Used for |
|---|---|---|
| PySide6 | `>=6.6,<7` | Qt UI, system tray, OpenGL HUD |
| sherpa-onnx | `>=1.13,<2.1` | KWS, STT, TTS inference |
| sounddevice | `>=0.5,<0.6` | Microphone capture and TTS playback (PortAudio) |
| numpy | `>=1.26,<3` | Audio buffers |
| pycaw | `>=2024` | Windows endpoint volume control (COM) |
| python-dotenv | `>=1.0,<2` | Optional `.env` loading |

Dev dependencies (`requirements-dev.txt`): `pytest>=8,<9`.

> **Note:** `pyproject.toml` currently declares package metadata only —
> it has no `dependencies` list. The authoritative dependency list is
> `requirements.txt`. See [project/roadmap.md](../project/roadmap.md).

## Optional

- **Speech models** (~1.5 GB): required for wake-word, recognition and
  speech to actually work. Without them the app still launches but runs
  "null" engines — see [speech model setup](../configuration/speech-models.md).
- **PowerShell execution policy**: `scripts/*.ps1` are local scripts;
  run `Set-ExecutionPolicy -Scope Process Bypass` in the session first
  (documented in the README).

## Not required

- No internet connection for normal operation.
- No API keys, accounts, or cloud services.
- No administrator rights (per-user Startup folder registration only).

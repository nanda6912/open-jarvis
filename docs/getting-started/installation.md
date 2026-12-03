# Installation

## 1. Clone and set up

From PowerShell in the repository directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass   # allow local scripts this session
.\scripts\setup.ps1                        # runtime deps
.\scripts\setup.ps1 -Dev                   # also installs pytest & dev deps
```

`setup.ps1` is idempotent: it creates `.venv/` if missing, installs
`requirements.txt` (and `requirements-dev.txt` with `-Dev`), and works
from any working directory or path containing spaces.

Equivalent manual steps:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# dev: also -r requirements-dev.txt
```

## 2. Verify the installation

```powershell
.\.venv\Scripts\python.exe scripts\verify_installation.py
```

The verifier reports PASS/WARNING/FAIL for dependencies, configuration,
model files, microphone visibility and Qt/OpenGL availability, and names
the exact missing model files when models are absent.

## 3. Install speech models

VoiceOS ships **without** model binaries. Download the three model
families and place them under the runtime models directory (default
`%LOCALAPPDATA%\VoiceOS\models\`):

- KWS: `sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01`
- STT: `sherpa-onnx-moonshine-base-en-int8`
- TTS: `vits-piper-en_US-lessac-medium-int8` + `lexicon-en-us.txt`

Exact URLs, required files and validation rules:
[configuration/speech-models.md](../configuration/speech-models.md).
Re-run `verify_installation.py` afterwards — it should report all PASS.

## 4. First run

```powershell
.\scripts\run.ps1            # detached (no console window)
.\scripts\run.ps1 -Console   # with console + debug logging
```

or directly:

```powershell
.\.venv\Scripts\python.exe run.py
```

On first launch VoiceOS starts minimized to the system tray (see
[startup settings](../configuration/settings.md)). Install the models
before first real use — without them the assistant is inert by design.

## Upgrading an existing install

Runtime data (`voiceos.db`, `file_index.db`, models, settings) lives in
`%LOCALAPPDATA%\VoiceOS\` outside the repo, so `git pull` + re-running
`setup.ps1` preserves everything. The legacy project-local
`data\file_index.db` is migrated once, automatically, on first run —
the old file is never deleted. Details:
[environment variables](../configuration/environment-variables.md).

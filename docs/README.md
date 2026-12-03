# VoiceOS Documentation

VoiceOS is an offline-first Windows voice assistant ("Jarvis"). It listens
for the wake phrase **"Hello Jarvis"**, transcribes spoken commands with
local speech models, executes allowlisted Windows operations, and replies
by synthesized voice — no cloud services, API keys, or internet
connection required.

This index groups all project documentation by task.

## Getting started

- [Prerequisites](getting-started/prerequisites.md) — what you need before installing.
- [Installation](getting-started/installation.md) — clone, dependencies, first run.
- [Speech model setup](configuration/speech-models.md) — downloading the offline KWS/STT/TTS models.
- [Running VoiceOS](getting-started/running-voiceos.md) — launch modes, tray, auto-start, single instance.

## Architecture

- [Architecture overview](architecture/overview.md) — process model, layers, failure isolation.
- [Application lifecycle](architecture/application-lifecycle.md) — startup, state machine, shutdown.
- [Voice processing pipeline](architecture/voice-processing-pipeline.md) — capture → KWS → VAD → STT → TTS.
- [Command processing](architecture/command-processing.md) — intent recognition, registry, permissions, confirmations.
- [Desktop and browser automation](architecture/desktop-and-browser-automation.md) — controllers and Windows APIs.
- [Project structure](architecture/project-structure.md) — repository layout and module map.

## Features

- [Voice recognition](features/voice-recognition.md) — wake word, STT, TTS, sessions.
- [Application management](features/application-management.md) — open/close/switch/find apps and windows.
- [File and folder management](features/file-and-folder-management.md) — search and open local items.
- [Windows controls](features/windows-controls.md) — desktop, window, snap, virtual-desktop, lock.
- [Browser controls](features/browser-controls.md) — Chrome tabs, navigation, zoom, web search.
- [Monitor management](features/monitor-management.md) — multi-display listing, moving, opening apps.
- [System controls](features/system-controls.md) — volume, power, battery/network status, screenshot, notifications.
- [Desktop awareness](features/desktop-awareness.md) — HUD, tray, main window, auto-start.

## Development

- [Development setup](development/development-setup.md) — environment, running from source, debugging.
- [Coding guidelines](development/coding-guidelines.md) — conventions and architectural rules.
- [Adding a command](development/adding-a-command.md) — end-to-end recipe for new intents/handlers.
- [Testing](development/testing.md) — suite layout, running tests, fixtures, benchmarks.
- [Contributing](development/contribution-guidelines.md) — workflow and expectations.

## Configuration

- [Settings](configuration/settings.md) — `default_settings.json` keys and `user_settings`.
- [Environment variables](configuration/environment-variables.md) — `VOICEOS_*` variables and runtime directories.
- [Speech models](configuration/speech-models.md) — model families, download sources, verification.

## Troubleshooting

- [Common issues](troubleshooting/common-issues.md) — startup, models, single instance.
- [Audio and microphone](troubleshooting/audio-and-microphone.md) — capture, devices, wake-word problems.
- [Speech recognition](troubleshooting/speech-recognition.md) — STT accuracy, mishearings, VAD.
- [Browser issues](troubleshooting/browser-issues.md) — Chrome commands not working.
- [Diagnostics](troubleshooting/diagnostics.md) — logs, boot diag, parity diagnostic, scripts.

## Reference

- [Command reference](reference/command-reference.md) — every supported intent and example phrases.
- [Configuration reference](reference/configuration-reference.md) — consolidated key/variable tables.
- [Module reference](reference/module-reference.md) — per-file responsibilities.
- [Glossary](reference/glossary.md) — project terminology.

## Project

- [Known limitations](project/known-limitations.md) — verified vs. partially validated status.
- [Changelog](project/changelog.md) — milestone history.
- [Roadmap](project/roadmap.md) — pending validation and known follow-ups.
- [Historical reports](project/archive/) — dated investigation and cleanup reports.

## Conventions used in these docs

- Paths are relative to the repository root unless stated otherwise.
- "Verified" claims come from source inspection or automated tests;
  physical-hardware validation is called out explicitly.

"""V11 wake->command handoff tests.

Covers the bounded rolling handoff ring in AudioCaptureService, the
STT pre-activation seeding (``_segment_seed`` / ``_prime_utterance``),
the session-controller wiring that passes ``prime_audio`` to
``stt.start()``, and transcript-level wake-prefix stripping.
"""

from __future__ import annotations

import queue
import threading
import time
import types
from collections import deque

import numpy as np
import pytest

from src.core.session_manager import SessionManager
from src.core.state_manager import AppState, StateManager
from src.voice.audio_capture_service import AudioCaptureService
from src.voice.speech_recognition_service import (
    SAMPLE_RATE,
    SpeechRecognitionService,
)
from src.voice.voice_session_controller import VoiceSessionController


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def tone(seconds: float, level: float = 0.2) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    return (level * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


class FakeRecognizer:
    name = "fake-stt"

    def __init__(self, text=""):
        self.text = text
        self.calls = []

    def transcribe(self, audio):
        self.calls.append(len(audio))
        return self.text

    def close(self):
        pass


class FakeCapture:
    def __init__(self):
        self._q = queue.Queue()
        self.device = types.SimpleNamespace(name="Test Mic")
        self.sample_rate = SAMPLE_RATE
        self._stream = types.SimpleNamespace(active=True)
        self.paused = False

    def get_frame(self, timeout=0.5):
        try:
            return self._q.get(timeout=min(timeout, 0.05))
        except queue.Empty:
            return None

    def stats(self):
        return {"device": "Test Mic", "running": True,
                "frames_queued": 0}

    def push(self, audio: np.ndarray, chunk: int = 1600):
        for off in range(0, audio.size, chunk):
            self._q.put(audio[off:off + chunk].astype(np.float32))


def make_stt(**kw):
    params = dict(
        speech_threshold=0.01,
        silence_hangover=0.3,
        min_utterance=0.1,
        frame_timeout=0.05,
        vad_min_threshold=0.003,
        vad_max_threshold=0.05,
    )
    params.update(kw)
    cap = FakeCapture()
    rec = FakeRecognizer()
    svc = SpeechRecognitionService(cap, rec, **params)
    svc._starvation_emit_after = 30.0
    return cap, rec, svc


# ----------------------------------------------------------------------
# Handoff ring (AudioCaptureService.handoff_audio / clear_handoff_audio)
# ----------------------------------------------------------------------
class TestHandoffRing:
    def _svc(self):
        # Build without __init__ (sounddevice stream is not required to
        # exercise the pure ring accessors).
        svc = object.__new__(AudioCaptureService)
        svc._target_rate = SAMPLE_RATE
        svc._handoff_ring = deque()
        svc._handoff_samples = 0
        svc._handoff_max_samples = int(4.0 * SAMPLE_RATE)
        return svc

    def test_handoff_audio_concatenates_and_trims(self):
        svc = self._svc()
        a = tone(0.5, 0.1)
        b = tone(0.5, 0.2)
        svc._handoff_ring.extend([a, b])
        svc._handoff_samples = a.size + b.size
        out = svc.handoff_audio()
        assert out is not None
        assert out.size == a.size + b.size
        np.testing.assert_allclose(out[: a.size], a, atol=1e-6)
        # max_seconds keeps only the newest tail.
        out2 = svc.handoff_audio(max_seconds=0.5)
        assert out2 is not None
        assert out2.size == pytest.approx(int(0.5 * SAMPLE_RATE), abs=1600)

    def test_handoff_audio_empty_returns_none(self):
        svc = self._svc()
        assert svc.handoff_audio() is None

    def test_clear_handoff_audio(self):
        svc = self._svc()
        svc._handoff_ring.append(tone(0.2))
        svc._handoff_samples = int(0.2 * SAMPLE_RATE)
        svc.clear_handoff_audio()
        assert svc._handoff_ring == deque()
        assert svc._handoff_samples == 0
        assert svc.handoff_audio() is None


# ----------------------------------------------------------------------
# STT seed segmentation
# ----------------------------------------------------------------------
class TestSeedSegmentation:
    def test_seed_drops_wake_phrase_after_pause(self):
        """Silence gap before the command: seed starts after the gap."""
        _, _, stt = make_stt()
        audio = np.concatenate([
            tone(0.6, 0.15),      # wake phrase
            silence(0.8),         # clear gap (> _SEED_GAP_SECONDS)
            tone(0.5, 0.2),       # command
            silence(0.3),
        ])
        seed = stt._segment_seed(audio)
        assert seed is not None
        # Seed must not contain the wake-phrase region: it begins well
        # after the 0.6 s mark (gap end ~1.4 s, minus margin).
        assert seed.size < audio.size - int(1.0 * SAMPLE_RATE)
        # And it must contain command-level energy.
        assert float(np.sqrt(np.mean(seed * seed))) > 0.02

    def test_seed_caps_at_max_seconds(self):
        _, _, stt = make_stt()
        audio = tone(6.0, 0.15)  # continuous speech, no gap
        seed = stt._segment_seed(audio)
        assert seed is not None
        assert seed.size <= int(stt._SEED_MAX_SECONDS * SAMPLE_RATE) + 1600

    def test_seed_none_for_silence(self):
        _, _, stt = make_stt()
        assert stt._segment_seed(silence(2.0)) is None
        assert stt._segment_seed(np.zeros(100, dtype=np.float32)) is None

    def test_prime_utterance_collects(self):
        cap, rec, stt = make_stt()
        audio = np.concatenate([tone(0.4, 0.15), silence(0.5),
                                tone(0.4, 0.2)])
        stt._prime_utterance(audio)
        assert stt._collecting is True
        assert stt._utterance
        assert stt._utterance_samples > 0
        assert stt._utterance_voiced > 0
        # _last_voiced pinned to ~now so hangover starts at activation.
        assert time.monotonic() - stt._last_voiced < 1.0

    def test_prime_utterance_silence_is_noop(self):
        _, _, stt = make_stt()
        stt._prime_utterance(silence(2.0))
        assert stt._collecting is False
        assert stt._utterance == []


# ----------------------------------------------------------------------
# Session controller wiring: prime_audio reaches stt.start()
# ----------------------------------------------------------------------
class RecordingSTT:
    def __init__(self):
        self._cb = {}
        self.start_calls = []

    def set_callbacks(self, **kw):
        self._cb.update(kw)

    def start(self, prime_audio=None):
        self.start_calls.append(prime_audio)

    def stop(self):
        pass

    @property
    def is_running(self):
        return True

    def emit(self, text):
        self._cb["on_transcript"](text)


class FakeTTS:
    def __init__(self):
        self.spoken = []
        self._cb = {}

    def set_callbacks(self, **kw):
        self._cb.update(kw)

    def start(self):
        pass

    def stop(self):
        pass

    @property
    def is_running(self):
        return True

    def speak(self, text):
        self.spoken.append(text)
        if self._cb.get("on_started"):
            self._cb["on_started"](text)
        self._cb["on_finished"](text)


class HandoffCap:
    """Capture double exposing the V11 handoff surface."""

    def __init__(self, audio):
        self._audio = audio
        self.calls = []

    def pause(self):
        self.calls.append("pause")

    def resume(self):
        self.calls.append("resume")

    def flush(self):
        self.calls.append("flush")

    def handoff_audio(self):
        self.calls.append("handoff")
        return self._audio


class HandoffMic:
    def __init__(self, cap):
        self.capture = cap
        self.suspended = 0

    def suspend_detection(self, pause_capture=True):
        self.suspended += 1
        self.capture.pause()

    def resume_detection(self):
        pass


def make_session(**kw):
    state = StateManager()
    state.transition_to(AppState.STANDBY)
    stt, tts = RecordingSTT(), FakeTTS()
    cap = kw.pop("cap", HandoffCap(tone(1.0)))
    mic = HandoffMic(cap)
    params = dict(
        state_manager=state,
        session_manager=SessionManager(timeout_seconds=60),
        speech_recognition=stt,
        speech_output=tts,
        microphone_controller=mic,
        ack_mode="silent",
    )
    params.update(kw)
    ctl = VoiceSessionController(**params)
    return ctl, stt, tts, mic, cap


class TestSessionHandoff:
    def test_prime_audio_passed_to_stt_start(self):
        seed = tone(1.0, 0.2)
        ctl, stt, tts, mic, cap = make_session(cap=HandoffCap(seed))
        assert ctl.handle_wake_word("hello jarvis") is True
        assert len(stt.start_calls) == 1
        prime = stt.start_calls[0]
        assert prime is not None
        np.testing.assert_allclose(prime, seed, atol=1e-6)
        ctl.shutdown()

    def test_handoff_ordering_flush_then_seed_then_resume(self):
        ctl, stt, tts, mic, cap = make_session()
        ctl.handle_wake_word("hello jarvis")
        # flush() must run before handoff_audio() so the queue drop
        # and the ring snapshot describe the same instant; resume()
        # reopens capture only after STT consumed the snapshot.
        assert cap.calls == ["pause", "pause", "flush", "handoff",
                             "resume"]
        ctl.shutdown()

    def test_no_cap_handoff_still_starts_stt(self):
        class BareCap:
            def pause(self):
                pass

            def resume(self):
                pass

            def flush(self):
                pass

        ctl, stt, tts, mic, cap = make_session(cap=BareCap())
        assert ctl.handle_wake_word("hello jarvis") is True
        assert stt.start_calls == [None]
        ctl.shutdown()


# ----------------------------------------------------------------------
# Wake-prefix stripping
# ----------------------------------------------------------------------
class RecordingIntent:
    def __init__(self):
        self.seen = []

    def recognize(self, text):
        self.seen.append(text)
        return types.SimpleNamespace(name="UNKNOWN", entities={})


class TestWakePrefixStrip:
    def _ctl(self):
        intent = RecordingIntent()
        ctl, stt, tts, mic, cap = make_session(
            intent_recognizer=intent, ack_mode="silent",
        )
        return ctl, stt, tts, intent

    def test_leading_wake_phrase_stripped(self):
        ctl, stt, tts, intent = self._ctl()
        ctl.handle_wake_word("hello jarvis")
        stt.emit("Hello Jarvis, open chrome")
        assert intent.seen == ["open chrome"]
        ctl.shutdown()

    def test_hey_jarvis_variant_stripped(self):
        ctl, stt, tts, intent = self._ctl()
        ctl.handle_wake_word("hello jarvis")
        stt.emit("Hey Jarvis! what time is it")
        assert intent.seen == ["what time is it"]
        ctl.shutdown()

    def test_bare_wake_phrase_not_stripped(self):
        ctl, stt, tts, intent = self._ctl()
        ctl.handle_wake_word("hello jarvis")
        stt.emit("Hello Jarvis")
        # Bare wake phrase routes to the wake-repeat path, never to
        # intent recognition.
        assert intent.seen == []
        assert "Yes?" in tts.spoken
        ctl.shutdown()

    def test_command_without_wake_prefix_untouched(self):
        ctl, stt, tts, intent = self._ctl()
        ctl.handle_wake_word("hello jarvis")
        stt.emit("open chrome")
        assert intent.seen == ["open chrome"]
        ctl.shutdown()

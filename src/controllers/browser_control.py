"""Chrome browser control: launch/focus, URL opening and tab chords.

Follows the same safety pattern as :mod:`desktop_control`: every
keyboard chord is a fixed, reviewed combo — never text derived from
speech — and chords are only sent after the foreground window has been
verified to belong to Chrome. All Win32/launch/key access is
injectable so tests never touch real windows or launch a browser.
"""

from __future__ import annotations

import logging
import re
import subprocess
import time
from typing import Callable, Optional
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------
# URL normalization (shared by handlers and the controller)
# ----------------------------------------------------------------------
_DOMAIN_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
# A registrable host: one or more labels plus an alphabetic TLD, with
# optional port and path/query/fragment. Any valid public suffix is
# accepted — there is no fixed TLD list.
_HOST_RE = re.compile(
    rf"^(?:{_DOMAIN_LABEL}\.)+[a-z]{{2,}}(?::\d{{1,5}})?"
    rf"(?:[/?#]\S*)?$",
    re.IGNORECASE,
)
_LOCAL_RE = re.compile(
    r"^(?:localhost|127\.0\.0\.1)(?::\d{1,5})?(?:[/?#]\S*)?$",
    re.IGNORECASE,
)
_IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def _host_ok(host: str) -> bool:
    return bool(
        _HOST_RE.match(host)
        or _LOCAL_RE.match(host)
        or _IP_RE.match(host)
    )


def normalize_url(destination) -> Optional[str]:
    """Normalize a spoken/typed website destination into a URL.

    Accepts full ``http(s)://`` URLs, bare domains with any valid TLD
    (``example.org``, ``amazon.in``, ``developer.mozilla.org``),
    ``localhost``/``127.0.0.1`` with optional ports, and spoken
    "dot" notation (``example dot com``). Adds ``https://`` to bare
    domains and ``http://`` to local development addresses.

    Returns the normalized URL, or ``None`` for empty/malformed input.
    Never executes or interprets the destination — validation only.
    """
    d = (destination or "").strip()
    if not d:
        return None
    # Spoken form: "example dot com" -> "example.com".
    d = re.sub(r"\s+dot\s+", ".", d, flags=re.I)
    if any(c.isspace() for c in d):
        return None
    d = d.strip(".,!?")
    if not d:
        return None
    low = d.lower()
    if low.startswith(("http://", "https://")):
        try:
            parts = urlsplit(d)
        except ValueError:
            return None
        host = parts.hostname or ""
        if not host or not _host_ok(host):
            return None
        return d
    if "://" in d:
        # Unsupported scheme (ftp://, file://, javascript:, ...).
        return None
    if _LOCAL_RE.match(d):
        # Local dev servers are plain HTTP far more often than TLS.
        return "http://" + d
    if _HOST_RE.match(d):
        return "https://" + d
    return None

# Virtual-key codes for the fixed chords Jarvis sends to Chrome.
_VK = {
    "ctrl": 0x11,
    "shift": 0x10,
    "alt": 0x12,
    "tab": 0x09,
    "left": 0x25,
    "right": 0x27,
    "up": 0x26,
    "down": 0x28,
    "oem_plus": 0xBB,    # = / +
    "oem_minus": 0xBD,   # - / _
    "oem_comma": 0xBC,
    "oem_period": 0xBE,
    "space": 0x20,
    "enter": 0x0D,
    "esc": 0x1B,
}
for _ch in "abcdefghijklmnopqrstuvwxyz":
    _VK[_ch] = ord(_ch.upper())
for _d in "0123456789":
    _VK[_d] = ord(_d)
_KEYUP = 0x0002

# Fixed Chrome chords. Every entry is a complete, reviewed key
# sequence — nothing here is built from user speech.
_CHORDS = {
    "new_tab": ("ctrl", "t"),
    "close_tab": ("ctrl", "w"),
    "reopen_closed_tab": ("ctrl", "shift", "t"),
    "next_tab": ("ctrl", "tab"),
    "previous_tab": ("ctrl", "shift", "tab"),
    "refresh_page": ("ctrl", "r"),
    "navigate_back": ("alt", "left"),
    "navigate_forward": ("alt", "right"),
    "zoom_in": ("ctrl", "oem_plus"),
    "zoom_out": ("ctrl", "oem_minus"),
    "zoom_reset": ("ctrl", "0"),
}

# Chrome supports Ctrl+1..Ctrl+8 for direct tab selection and
# Ctrl+9 for the last tab; there is no Ctrl+10+.
MAX_TAB_NUMBER = 9

# How long to wait for a Chrome window after launch (bounded).
_LAUNCH_WAIT_SECONDS = 5.0
_LAUNCH_POLL_SECONDS = 0.1


def _default_send_chord(keys) -> bool:
    """Send a fixed key chord via ``keybd_event`` (Win32 only).

    ``keys`` is a sequence of names from :data:`_VK` (modifiers and
    the final key). Returns False on non-Windows hosts or API errors.
    """
    import ctypes

    if not hasattr(ctypes, "windll"):
        return False
    try:
        user32 = ctypes.windll.user32
        vks = [_VK[k] for k in keys]
    except (KeyError, AttributeError):
        logger.warning("Unknown chord keys %r", keys)
        return False
    try:
        for vk in vks:
            user32.keybd_event(vk, 0, 0, None)
        for vk in reversed(vks):
            user32.keybd_event(vk, 0, _KEYUP, None)
        return True
    except Exception:  # noqa: BLE001
        logger.exception("keybd_event chord %r failed", keys)
        return False


def _default_opener(url: str) -> bool:
    """Fallback URL opener — the OS default browser, new tab."""
    import webbrowser

    return bool(webbrowser.open(url, new=2))


class BrowserController:
    """Chrome launch/focus/URL/tab operations with verified foreground.

    Injectables (all optional, all default to real implementations):

    - ``windows``: a :class:`WindowManager`-compatible object.
    - ``monitor``: a :class:`ProcessMonitor`-compatible object.
    - ``launcher``: an :class:`ApplicationLauncher`-compatible object
      used to resolve and launch Chrome when it is not running.
    - ``popen``: process starter for ``chrome.exe --new-tab <url>``.
    - ``opener``: fallback URL opener (default: ``webbrowser`` new tab).
    - ``send_chord``: fixed-chord sender ``(keys) -> bool``.
    - ``sleep``: sleep function (tests pass a no-op).
    """

    def __init__(
        self,
        windows=None,
        monitor=None,
        launcher=None,
        popen: Optional[Callable] = None,
        opener: Optional[Callable[[str], bool]] = None,
        send_chord: Optional[Callable] = None,
        sleep: Optional[Callable[[float], None]] = None,
        chrome_names=("google chrome", "chrome", "google-chrome"),
    ) -> None:
        self._windows = windows
        self._monitor = monitor
        self._launcher = launcher
        self._popen = popen or subprocess.Popen
        self._opener = opener or _default_opener
        self._send_chord = send_chord or _default_send_chord
        self._sleep = sleep or time.sleep
        self._chrome_names = tuple(chrome_names)

    # -- Chrome process / window discovery --------------------------------
    def chrome_running(self) -> bool:
        """True when a chrome/chromium process exists."""
        monitor = self._monitor
        if monitor is None:
            return False
        try:
            return bool(monitor.find("chrome"))
        except Exception:  # noqa: BLE001
            logger.exception("Chrome process check failed")
            return False

    def _resolve_chrome(self):
        """Resolve Chrome to a validated AppInfo, or None."""
        launcher = self._launcher
        if launcher is None:
            return None
        for name in self._chrome_names:
            try:
                app = launcher.resolve(name)
            except Exception:  # noqa: BLE001
                logger.debug("Chrome resolve %r failed", name,
                             exc_info=True)
                continue
            if app is not None:
                return app
        return None

    def chrome_exe_path(self) -> str:
        """Best-known chrome.exe path, or "" when unresolvable."""
        app = self._resolve_chrome()
        return str(getattr(app, "exe_path", "") or "")

    # -- launch / focus ----------------------------------------------------
    def ensure_chrome(self):
        """Make sure Chrome is running; launch it when needed.

        Returns ``(ok, detail)``. ``detail`` is ``"ok"``,
        ``"chrome_not_found"``, ``"launch_failed"`` or the launcher's
        own detail string.
        """
        if self.chrome_running():
            return True, "ok"
        launcher = self._launcher
        app = self._resolve_chrome()
        if launcher is None or app is None:
            logger.warning("Chrome is not running and cannot be resolved")
            return False, "chrome_not_found"
        try:
            ok, detail = launcher.launch(app)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Chrome launch failed")
            return False, f"launch_failed: {exc}"
        if not ok:
            return False, detail or "launch_failed"
        # Bounded wait for the first Chrome window to appear.
        deadline = time.monotonic() + _LAUNCH_WAIT_SECONDS
        while time.monotonic() < deadline:
            try:
                if self._chrome_windows():
                    return True, "ok"
            except Exception:  # noqa: BLE001
                pass
            self._sleep(_LAUNCH_POLL_SECONDS)
        return True, "ok"  # process launched; window may still appear

    def _chrome_windows(self) -> list:
        """Visible windows belonging to Chrome, topmost first."""
        windows = self._windows
        if windows is None:
            return []
        try:
            wins = windows.windows_for("chrome")
        except Exception:  # noqa: BLE001
            logger.exception("Chrome window enumeration failed")
            return []
        # Prefer windows whose process name evidences Chrome; a window
        # merely *titled* "...Chrome..." in another browser must never
        # receive browser chords.
        strong = [
            w for w in wins
            if "chrome" in (getattr(w, "process", "") or "").lower()
        ]
        return strong or list(wins)

    def focus_chrome(self):
        """Focus the topmost Chrome window and verify it is foreground.

        Returns ``(ok, detail, title)``. ``detail`` is ``"ok"``,
        ``"chrome_not_running"``, ``"no_window"``, ``"focus_failed"``
        or ``"foreground_unverified"`` — chords are never sent unless
        the foreground window is verified to be Chrome's.
        """
        ok, detail = self.ensure_chrome()
        if not ok:
            return False, detail, ""
        wins = self._chrome_windows()
        if not wins:
            return False, "no_window", ""
        target = wins[0]
        hwnd = getattr(target, "hwnd", 0)
        title = getattr(target, "title", "") or ""
        try:
            focused = bool(self._windows.focus(hwnd))
        except Exception:  # noqa: BLE001
            logger.exception("Chrome focus failed for hwnd %s", hwnd)
            return False, "focus_failed", title
        if not focused:
            return False, "focus_failed", title
        # Verified-foreground gate: the window we just focused must
        # actually own the foreground AND belong to a chrome process.
        try:
            fg = self._windows.foreground_window()
        except Exception:  # noqa: BLE001
            logger.exception("Foreground lookup failed")
            return False, "foreground_unverified", title
        fg_hwnd = getattr(fg, "hwnd", 0) if fg is not None else 0
        fg_proc = (
            (getattr(fg, "process", "") or "").lower() if fg else ""
        )
        if fg_hwnd != hwnd or (
            fg_proc and "chrome" not in fg_proc
        ):
            logger.warning(
                "Foreground verification failed: hwnd=%s proc=%r",
                fg_hwnd, fg_proc,
            )
            return False, "foreground_unverified", title
        return True, "ok", title or "Chrome"

    # -- key-driven tab/page operations ------------------------------------
    def _key_op(self, chord_name: str):
        """Focus Chrome, verify foreground, then send a fixed chord."""
        ok, detail, _title = self.focus_chrome()
        if not ok:
            return False, detail
        chord = _CHORDS.get(chord_name)
        if chord is None:
            return False, "unknown_operation"
        try:
            sent = bool(self._send_chord(chord))
        except Exception:  # noqa: BLE001
            logger.exception("Chord %s failed", chord_name)
            return False, "key_send_failed"
        if not sent:
            return False, "key_send_failed"
        return True, "ok"

    def new_tab(self):
        return self._key_op("new_tab")

    def close_tab(self):
        return self._key_op("close_tab")

    def reopen_closed_tab(self):
        return self._key_op("reopen_closed_tab")

    def next_tab(self):
        return self._key_op("next_tab")

    def previous_tab(self):
        return self._key_op("previous_tab")

    def refresh_page(self):
        return self._key_op("refresh_page")

    def navigate_back(self):
        return self._key_op("navigate_back")

    def navigate_forward(self):
        return self._key_op("navigate_forward")

    def zoom_in(self):
        return self._key_op("zoom_in")

    def zoom_out(self):
        return self._key_op("zoom_out")

    def reset_zoom(self):
        return self._key_op("zoom_reset")

    def switch_to_tab(self, number):
        """Select tab ``number`` (1-8 direct, 9 = last tab)."""
        try:
            n = int(number)
        except (TypeError, ValueError):
            return False, "invalid_tab_number"
        if n < 1 or n > MAX_TAB_NUMBER:
            return False, "invalid_tab_number"
        ok, detail, _title = self.focus_chrome()
        if not ok:
            return False, detail
        chord = ("ctrl", str(n))
        try:
            sent = bool(self._send_chord(chord))
        except Exception:  # noqa: BLE001
            logger.exception("Tab-select chord failed")
            return False, "key_send_failed"
        if not sent:
            return False, "key_send_failed"
        return True, "ok"

    # -- URL opening --------------------------------------------------------
    def open_url(self, url: str, new_tab: bool = True):
        """Open ``url`` in a Chrome tab, reusing the running instance.

        Returns ``(ok, detail)`` where detail is ``"ok"``,
        ``"default_browser"``, ``"invalid_url"``, a window-activation
        detail (``focus_failed``/``foreground_unverified``) or an
        error string.

        When Chrome is already running its window is activated and a
        single ``chrome.exe --new-tab`` call asks the *existing*
        instance to open the URL — no second browser process, no lost
        tabs. When Chrome is not running it is launched exactly once,
        directly with the requested URL.
        """
        url = (url or "").strip()
        if not url.lower().startswith("chrome://"):
            url = normalize_url(url)
            if url is None:
                return False, "invalid_url"
        exe = self.chrome_exe_path()
        if exe:
            if self.chrome_running():
                # Activate the existing window so the new tab lands
                # where the user is looking. ``--new-tab`` is
                # process-scoped — it can never type into or disturb
                # another application's foreground window.
                ok, detail, _title = self.focus_chrome()
                if not ok and detail != "no_window":
                    logger.warning(
                        "Chrome window activation failed (%s); "
                        "not opening %s", detail, url,
                    )
                    return False, detail
                args = [exe, "--new-tab", url]
            else:
                # First launch: start Chrome once, directly with the
                # requested URL — never a bare launch plus a second
                # --new-tab process.
                args = [exe]
                if new_tab:
                    args.append("--new-tab")
                args.append(url)
            try:
                self._popen(args)
                logger.info("Opened URL in Chrome: %s", url)
                return True, "ok"
            except Exception as exc:  # noqa: BLE001
                logger.exception("Chrome URL launch failed")
                return False, f"launch_failed: {exc}"
        # No Chrome executable resolvable: fall back to the OS default
        # browser (which opens a new tab/window per the opener).
        try:
            opened = bool(self._opener(url))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Fallback browser open failed")
            return False, f"open_failed: {exc}"
        if not opened:
            return False, "browser_unavailable"
        logger.info("Opened URL via default browser: %s", url)
        return True, "default_browser"

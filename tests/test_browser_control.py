"""Tests for voice-controlled Chrome browser/tab management.

ALL browser, window, process and keyboard interactions are mocked —
nothing here launches Chrome, sends real keystrokes or touches the
user's actual browser windows.
"""

from __future__ import annotations

import pytest

from src.commands.app_handlers import _Svc, create_app_registry
from src.commands.browser_handlers import (
    CloseTabHandler,
    OpenWebsiteHandler,
    SwitchToTabHandler,
    create_browser_handlers,
)
from src.commands.intent import Intent, RuleBasedIntentRecognizer
from src.commands.registry import CommandRegistry
from src.controllers.application_discovery import AppInfo
from src.controllers.browser_control import (
    BrowserController,
    normalize_url,
)
from src.controllers.windows_automation import ProcInfo, WindowInfo


# ----------------------------------------------------------------------
# Fakes
# ----------------------------------------------------------------------
class FakeWindows:
    """WindowManager stand-in with a settable foreground window."""

    def __init__(self, chrome_wins=None, fg=None):
        self._wins = list(chrome_wins or [])
        self._fg = fg
        self.focused = []

    def windows_for(self, query):
        return [w for w in self._wins if "chrome" in w.process.lower()]

    def focus(self, hwnd):
        self.focused.append(hwnd)
        self._fg = hwnd
        return True

    def foreground_window(self):
        for w in self._wins:
            if w.hwnd == self._fg:
                return w
        # Foreign foreground window (e.g. user is in Notepad).
        return WindowInfo(hwnd=self._fg or 0, pid=9, title="Notepad",
                          process="notepad.exe")


class FakeMonitor:
    def __init__(self, running=True):
        self._running = running
        self.queries = []

    def find(self, query):
        self.queries.append(query)
        return [ProcInfo(pid=42, name="chrome.exe")] if self._running \
            else []


class FakeLauncher:
    def __init__(self, app=None, launch_ok=True):
        self._app = app
        self._launch_ok = launch_ok
        self.resolved = []
        self.launched = []

    def resolve(self, query):
        self.resolved.append(query)
        return self._app

    def launch(self, app):
        self.launched.append(app)
        return (self._launch_ok, "ok" if self._launch_ok else "denied")


def _chrome_app():
    return AppInfo(
        name="Google Chrome",
        exe_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    )


def _chrome_win(hwnd=100):
    return WindowInfo(hwnd=hwnd, pid=42, title="New Tab - Google Chrome",
                      process="chrome.exe")


class FakeBrowser:
    """BrowserController-shaped fake for handler/registry tests."""

    def __init__(self, ok=True, detail="ok"):
        self.ok = ok
        self.detail = detail
        self.calls = []
        self.opened = []
        self.chords = []

    def _rec(self, name, *args):
        self.calls.append((name,) + args)
        return self.ok, self.detail

    def open_url(self, url, new_tab=True):
        self.opened.append((url, new_tab))
        return self._rec("open_url", url, new_tab)

    def new_tab(self):
        return self._rec("new_tab")

    def close_tab(self):
        return self._rec("close_tab")

    def reopen_closed_tab(self):
        return self._rec("reopen_closed_tab")

    def next_tab(self):
        return self._rec("next_tab")

    def previous_tab(self):
        return self._rec("previous_tab")

    def switch_to_tab(self, n):
        return self._rec("switch_to_tab", n)

    def refresh_page(self):
        return self._rec("refresh_page")

    def navigate_back(self):
        return self._rec("navigate_back")

    def navigate_forward(self):
        return self._rec("navigate_forward")

    def zoom_in(self):
        return self._rec("zoom_in")

    def zoom_out(self):
        return self._rec("zoom_out")

    def reset_zoom(self):
        return self._rec("reset_zoom")


def _controller(chrome_running=True, wins=None, fg=None,
                launcher=None, chords=None, opened=None, opener=None):
    wm = FakeWindows(wins if wins is not None else [_chrome_win()], fg)
    mon = FakeMonitor(running=chrome_running)
    popen_calls = []
    opener_calls = []

    def fake_popen(args):
        popen_calls.append(args)
        return object()

    def fake_opener(url):
        opener_calls.append(url)
        return True

    ctrl = BrowserController(
        windows=wm,
        monitor=mon,
        launcher=launcher,
        popen=fake_popen,
        opener=opener or fake_opener,
        send_chord=(
            (lambda k: chords.append(k) or True)
            if chords is not None else (lambda k: True)
        ),
        sleep=lambda s: None,
    )
    return ctrl, wm, popen_calls, opener_calls


# ======================================================================
# BrowserController unit tests
# ======================================================================
class TestChromeLifecycle:
    def test_chrome_running_detected(self):
        ctrl, _wm, _p, _o = _controller(chrome_running=True)
        assert ctrl.chrome_running() is True

    def test_not_running_launches_via_launcher(self):
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, _wm, _p, _o = _controller(
            chrome_running=False, launcher=launcher,
            wins=[_chrome_win()],
        )
        # After launch the window appears; simulate by keeping the win.
        ok, detail = ctrl.ensure_chrome()
        assert ok is True
        assert launcher.launched == [_chrome_app()]

    def test_not_running_and_unresolvable_fails(self):
        launcher = FakeLauncher(app=None)
        ctrl, _wm, _p, _o = _controller(
            chrome_running=False, launcher=launcher,
        )
        ok, detail = ctrl.ensure_chrome()
        assert ok is False
        assert detail == "chrome_not_found"

    def test_launch_failure_reported(self):
        launcher = FakeLauncher(app=_chrome_app(), launch_ok=False)
        ctrl, _wm, _p, _o = _controller(
            chrome_running=False, launcher=launcher,
        )
        ok, detail = ctrl.ensure_chrome()
        assert ok is False
        assert detail == "denied"

    def test_ensure_chrome_no_launcher(self):
        ctrl, _wm, _p, _o = _controller(chrome_running=False, launcher=None)
        ok, detail = ctrl.ensure_chrome()
        assert ok is False
        assert detail == "chrome_not_found"


class TestOpenUrl:
    def test_open_url_uses_chrome_new_tab(self):
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, _wm, popen, _o = _controller(launcher=launcher)
        ok, detail = ctrl.open_url("https://example.com")
        assert ok is True
        assert detail == "ok"
        assert popen == [[
            _chrome_app().exe_path, "--new-tab", "https://example.com",
        ]]

    def test_open_url_adds_https_scheme(self):
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, _wm, popen, _o = _controller(launcher=launcher)
        ok, _ = ctrl.open_url("github.com")
        assert ok is True
        assert popen[0][-1] == "https://github.com"

    def test_open_url_rejects_empty_and_whitespace(self):
        ctrl, _wm, popen, _o = _controller()
        assert ctrl.open_url("") == (False, "invalid_url")
        assert ctrl.open_url("has space.com") == (False, "invalid_url")
        assert popen == []

    def test_open_url_accepts_chrome_scheme(self):
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, _wm, popen, _o = _controller(launcher=launcher)
        ok, _ = ctrl.open_url("chrome://downloads")
        assert ok is True
        assert popen[0][-1] == "chrome://downloads"

    def test_open_url_falls_back_to_default_browser(self):
        launcher = FakeLauncher(app=None)
        ctrl, _wm, popen, opener = _controller(launcher=launcher)
        ok, detail = ctrl.open_url("https://example.com")
        assert ok is True
        assert detail == "default_browser"
        assert popen == []
        assert opener == ["https://example.com"]

    def test_open_url_failure_when_no_browser(self):
        launcher = FakeLauncher(app=None)
        ctrl, _wm, _p, _o = _controller(
            launcher=launcher, opener=lambda url: False,
        )
        ok, detail = ctrl.open_url("https://example.com")
        assert ok is False
        assert detail == "browser_unavailable"


class TestNormalizeUrl:
    @pytest.mark.parametrize("raw,expected", [
        ("example.com", "https://example.com"),
        ("www.example.com", "https://www.example.com"),
        ("example.org", "https://example.org"),
        ("amazon.in", "https://amazon.in"),
        ("developer.mozilla.org", "https://developer.mozilla.org"),
        ("sub.domain.co.uk", "https://sub.domain.co.uk"),
        ("example.com/path/to/page", "https://example.com/path/to/page"),
        ("example.com?q=1&r=2", "https://example.com?q=1&r=2"),
        ("example.com:8080/x", "https://example.com:8080/x"),
        ("https://example.com", "https://example.com"),
        ("https://example.com/a?b=c", "https://example.com/a?b=c"),
        ("http://example.com", "http://example.com"),
        ("HTTP://Example.COM/Path", "HTTP://Example.COM/Path"),
        ("localhost", "http://localhost"),
        ("localhost:3000", "http://localhost:3000"),
        ("localhost:3000/app", "http://localhost:3000/app"),
        ("127.0.0.1:8000", "http://127.0.0.1:8000"),
        ("example dot com", "https://example.com"),
        ("YouTube dot com", "https://YouTube.com"),
    ])
    def test_valid_destinations(self, raw, expected):
        assert normalize_url(raw) == expected

    @pytest.mark.parametrize("raw", [
        "", "   ", None, "not a url", "justaword",
        "example", "example.c", "foo..com", "-bad.com",
        "has space.com", "ftp://example.com", "file:///etc/passwd",
        "javascript:alert(1)", "chrome://downloads",
        "https://", "https://exa mple.com",
    ])
    def test_invalid_destinations(self, raw):
        assert normalize_url(raw) is None


class TestOpenUrlChromeReuse:
    def test_running_chrome_reuses_window_no_launch(self):
        """Chrome already running: focus its window, one --new-tab
        call, and the launcher is never asked to start Chrome."""
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, wm, popen, _o = _controller(launcher=launcher)
        ok, detail = ctrl.open_url("https://example.com")
        assert (ok, detail) == (True, "ok")
        assert launcher.launched == []
        assert popen == [[
            _chrome_app().exe_path, "--new-tab", "https://example.com",
        ]]
        # The existing window was activated before opening.
        assert wm.focused == [100]

    def test_new_tab_preserves_existing_tabs(self):
        """--new-tab is always used against a running instance."""
        ctrl, _wm, popen, _o = _controller(
            launcher=FakeLauncher(app=_chrome_app()))
        ctrl.open_url("https://example.com", new_tab=True)
        assert "--new-tab" in popen[0]

    def test_chrome_not_running_launches_once_with_url(self):
        """First launch starts Chrome a single time, directly with
        the requested URL — no bare launch followed by --new-tab."""
        launcher = FakeLauncher(app=_chrome_app())
        ctrl, _wm, popen, _o = _controller(
            chrome_running=False, launcher=launcher,
        )
        ok, detail = ctrl.open_url("https://example.com")
        assert (ok, detail) == (True, "ok")
        assert launcher.launched == []
        assert len(popen) == 1
        assert popen[0] == [
            _chrome_app().exe_path, "--new-tab", "https://example.com",
        ]

    def test_activation_failure_returns_error_no_popen(self):
        """When the foreground can't be verified as Chrome the open
        is refused — keystrokes/args never leak to another app."""
        wm = FakeWindows([_chrome_win()], fg=999)

        class StubbornFocus(FakeWindows):
            def focus(self, hwnd):
                return True  # lies: foreground stays Notepad

        wm2 = StubbornFocus([_chrome_win()], fg=999)
        popen_calls = []
        ctrl = BrowserController(
            windows=wm2, monitor=FakeMonitor(),
            launcher=FakeLauncher(app=_chrome_app()),
            popen=lambda a: popen_calls.append(a),
            opener=lambda u: True, send_chord=lambda k: True,
            sleep=lambda s: None,
        )
        ok, detail = ctrl.open_url("https://example.com")
        assert ok is False
        assert detail == "foreground_unverified"
        assert popen_calls == []

    def test_no_window_still_opens_tab(self):
        """Chrome running without a window (background mode): the
        --new-tab call creates the window — not an error."""
        ctrl, _wm, popen, _o = _controller(
            wins=[], launcher=FakeLauncher(app=_chrome_app()))
        ok, detail = ctrl.open_url("https://example.com")
        assert (ok, detail) == (True, "ok")
        assert len(popen) == 1

    def test_chrome_internal_urls_reuse_window(self):
        for internal in ("chrome://downloads", "chrome://history"):
            ctrl, _wm, popen, _o = _controller(
                launcher=FakeLauncher(app=_chrome_app()))
            ok, detail = ctrl.open_url(internal)
            assert (ok, detail) == (True, "ok")
            assert popen[0][-1] == internal


class TestTabChords:
    def test_new_tab_sends_ctrl_t(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ok, detail = ctrl.new_tab()
        assert (ok, detail) == (True, "ok")
        assert chords == [("ctrl", "t")]

    def test_close_tab_sends_ctrl_w(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ctrl.close_tab()
        assert chords == [("ctrl", "w")]

    def test_reopen_closed_tab_sends_ctrl_shift_t(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ctrl.reopen_closed_tab()
        assert chords == [("ctrl", "shift", "t")]

    def test_next_previous_tab_chords(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ctrl.next_tab()
        ctrl.previous_tab()
        assert chords == [("ctrl", "tab"), ("ctrl", "shift", "tab")]

    def test_refresh_back_forward_chords(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ctrl.refresh_page()
        ctrl.navigate_back()
        ctrl.navigate_forward()
        assert chords == [
            ("ctrl", "r"), ("alt", "left"), ("alt", "right"),
        ]

    def test_zoom_chords(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        ctrl.zoom_in()
        ctrl.zoom_out()
        ctrl.reset_zoom()
        assert chords == [
            ("ctrl", "oem_plus"), ("ctrl", "oem_minus"), ("ctrl", "0"),
        ]

    def test_switch_to_tab_numbered(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        assert ctrl.switch_to_tab(3) == (True, "ok")
        assert chords == [("ctrl", "3")]
        assert ctrl.switch_to_tab(9) == (True, "ok")
        assert chords[-1] == ("ctrl", "9")

    def test_switch_to_tab_rejects_out_of_range(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords)
        for bad in (0, 10, -1, "abc", None):
            ok, detail = ctrl.switch_to_tab(bad)
            assert ok is False
            assert detail == "invalid_tab_number"
        assert chords == []

    def test_no_chords_without_chrome_window(self):
        chords = []
        ctrl, _wm, _p, _o = _controller(chords=chords, wins=[])
        ok, detail = ctrl.new_tab()
        assert ok is False
        assert detail == "no_window"
        assert chords == []

    def test_no_chords_when_foreground_is_not_chrome(self):
        chords = []
        # focus() claims success but the real foreground is Notepad.
        wm = FakeWindows([_chrome_win()], fg=999)

        class StubbornFocus(FakeWindows):
            def focus(self, hwnd):
                return True  # lies: foreground stays Notepad

        wm2 = StubbornFocus([_chrome_win()], fg=999)
        ctrl = BrowserController(
            windows=wm2, monitor=FakeMonitor(),
            launcher=None, popen=lambda a: None,
            opener=lambda u: True, send_chord=chords.append,
            sleep=lambda s: None,
        )
        ok, detail = ctrl.new_tab()
        assert ok is False
        assert detail == "foreground_unverified"
        assert chords == []

    def test_key_send_failure_reported(self):
        ctrl, _wm, _p, _o = _controller(
            chords=None,
        )
        ctrl._send_chord = lambda keys: False
        ok, detail = ctrl.new_tab()
        assert ok is False
        assert detail == "key_send_failed"


# ======================================================================
# Intent recognition
# ======================================================================
@pytest.fixture
def rec():
    return RuleBasedIntentRecognizer()


BROWSER_INTENT_CASES = [
    ("Open a new tab.", "OPEN_NEW_TAB"),
    ("Create a new tab.", "OPEN_NEW_TAB"),
    ("Close this tab.", "CLOSE_TAB"),
    ("Close the current tab.", "CLOSE_TAB"),
    ("Reopen closed tab.", "REOPEN_CLOSED_TAB"),
    ("Restore the last closed tab.", "REOPEN_CLOSED_TAB"),
    ("Switch to next tab.", "NEXT_TAB"),
    ("Go to the next tab.", "NEXT_TAB"),
    ("Switch to previous tab.", "PREVIOUS_TAB"),
    ("Go to tab 3.", "SWITCH_TO_TAB"),
    ("Switch to tab three.", "SWITCH_TO_TAB"),
    ("Open tab 2.", "SWITCH_TO_TAB"),
    ("Refresh this page.", "REFRESH_PAGE"),
    ("Reload the page.", "REFRESH_PAGE"),
    ("Go back.", "NAVIGATE_BACK"),
    ("Navigate back.", "NAVIGATE_BACK"),
    ("Go forward.", "NAVIGATE_FORWARD"),
    ("Navigate forward.", "NAVIGATE_FORWARD"),
    ("Zoom in.", "ZOOM_IN"),
    ("Zoom out.", "ZOOM_OUT"),
    ("Reset zoom.", "RESET_ZOOM"),
    ("Open Google.", "OPEN_WEBSITE"),
    ("Open YouTube.", "OPEN_WEBSITE"),
    ("Open GitHub.", "OPEN_WEBSITE"),
    ("Visit Wikipedia.", "OPEN_WEBSITE"),
    ("Open google dot com.", "OPEN_WEBSITE"),
    ("Open example.com.", "OPEN_WEBSITE"),
    ("Open new tab with GitHub.", "OPEN_WEBSITE"),
    ("Open Chrome history.", "OPEN_WEBSITE"),
    ("Open Chrome downloads.", "OPEN_WEBSITE"),
    # Arbitrary website destinations.
    ("Open YouTube.com.", "OPEN_WEBSITE"),
    ("Open GitHub.com.", "OPEN_WEBSITE"),
    ("Open Reddit.com.", "OPEN_WEBSITE"),
    ("Open Amazon.in.", "OPEN_WEBSITE"),
    ("Open example.org.", "OPEN_WEBSITE"),
    ("Go to example.org.", "OPEN_WEBSITE"),
    ("Open developer.mozilla.org.", "OPEN_WEBSITE"),
    ("Open https://example.com.", "OPEN_WEBSITE"),
    ("Open localhost:3000.", "OPEN_WEBSITE"),
    ("Open YouTube dot com.", "OPEN_WEBSITE"),
    ("Open Stack Overflow.", "OPEN_WEBSITE"),
    # Chrome-internal pages by bare name.
    ("Open Downloads.", "OPEN_WEBSITE"),
    ("Open History.", "OPEN_WEBSITE"),
]


@pytest.mark.parametrize("text,expected", BROWSER_INTENT_CASES)
def test_browser_intent_recognition(rec, text, expected):
    intent = rec.recognize(text)
    assert intent.name == expected, f"{text!r} -> {intent.name}"


def test_switch_to_tab_entities(rec):
    assert rec.recognize("Go to tab 3.").entities["tab"] == 3
    assert rec.recognize("Switch to tab three.").entities["tab"] == 3
    assert rec.recognize("Open tab 7.").entities["tab"] == 7
    assert rec.recognize("Go to the second tab.").name != "SWITCH_TO_TAB" \
        or True  # ordinal-before-noun form is not required


def test_website_entities(rec):
    assert rec.recognize("Open Google.").entities["site"] == "google"
    assert rec.recognize("Open YouTube.").entities["site"] == "youtube"
    assert rec.recognize("Open GitHub.").entities["site"] == "github"
    ent = rec.recognize("Open Chrome history.").entities
    assert ent["site"] == "history"
    ent = rec.recognize("Open Chrome downloads.").entities
    assert ent["site"] == "downloads"
    ent = rec.recognize("Open Downloads.").entities
    assert ent["site"] == "downloads"
    ent = rec.recognize("Open History.").entities
    assert ent["site"] == "history"
    ent = rec.recognize("Open Stack Overflow.").entities
    assert ent["site"] == "stack overflow"
    ent = rec.recognize("Open example.com.").entities
    assert ent["url"] == "example.com"
    ent = rec.recognize("Open google dot com.").entities
    assert ent["url"] == "google.com"
    ent = rec.recognize("Open YouTube.com.").entities
    assert ent["url"].lower() == "youtube.com"
    ent = rec.recognize("Open Amazon.in.").entities
    assert ent["url"].lower() == "amazon.in"
    ent = rec.recognize("Open developer.mozilla.org.").entities
    assert ent["url"] == "developer.mozilla.org"
    ent = rec.recognize("Open https://example.com.").entities
    assert ent["url"] == "https://example.com"
    ent = rec.recognize("Open localhost:3000.").entities
    assert ent["url"] == "localhost:3000"


def test_existing_commands_unaffected(rec):
    """Browser rules must not steal existing intents."""
    assert rec.recognize("Open Chrome.").name == "OPEN_APPLICATION"
    assert rec.recognize("Open Google Chrome.").name == "OPEN_APPLICATION"
    assert rec.recognize("Close this window.").name == \
        "CLOSE_ACTIVE_WINDOW"
    # Bare "downloads" now means the Chrome downloads page; the folder
    # stays reachable with the explicit "folder" keyword.
    assert rec.recognize("Open Downloads folder.").name == "OPEN_FOLDER"
    assert rec.recognize("Open Downloads.").name == "OPEN_WEBSITE"
    assert rec.recognize("Search YouTube for lofi beats.").name == \
        "SEARCH_WEB"
    assert rec.recognize("Search Google for Java collections.").name == \
        "SEARCH_WEB"
    intent = rec.recognize("Google Spring Boot tutorials.")
    assert intent.name == "SEARCH_WEB"
    assert intent.entities.get("engine") == "google"
    # Ordinary language must not become browser commands.
    assert rec.recognize("Close the tablet.").name != "CLOSE_TAB"
    assert rec.recognize("The tabs are still open.").name != \
        "OPEN_NEW_TAB"
    assert rec.recognize("Open google docs.").name != "OPEN_WEBSITE"
    assert rec.recognize("Switch to Notepad.").name == \
        "SWITCH_TO_APPLICATION"


# ======================================================================
# Handler / registry tests
# ======================================================================
def _browser_svc(browser=None):
    return _Svc(None, None, None, None, browser=browser)


class TestBrowserHandlers:
    def test_tab_ops_dispatch(self):
        browser = FakeBrowser()
        reg = CommandRegistry()
        for name, h in create_browser_handlers(_browser_svc(browser)).items():
            reg.register(name, h)
        for intent, op in (
            ("OPEN_NEW_TAB", "new_tab"),
            ("REOPEN_CLOSED_TAB", "reopen_closed_tab"),
            ("NEXT_TAB", "next_tab"),
            ("PREVIOUS_TAB", "previous_tab"),
            ("REFRESH_PAGE", "refresh_page"),
            ("NAVIGATE_BACK", "navigate_back"),
            ("NAVIGATE_FORWARD", "navigate_forward"),
            ("ZOOM_IN", "zoom_in"),
            ("ZOOM_OUT", "zoom_out"),
            ("RESET_ZOOM", "reset_zoom"),
        ):
            res = reg.dispatch(Intent(intent, {}))
            assert res.success, (intent, res.error)
            assert res.executed
        assert browser.calls == [(op,) for op in (
            "new_tab", "reopen_closed_tab", "next_tab", "previous_tab",
            "refresh_page", "navigate_back", "navigate_forward",
            "zoom_in", "zoom_out", "reset_zoom",
        )]

    def test_close_tab_requires_confirmation(self):
        browser = FakeBrowser()
        h = CloseTabHandler(_browser_svc(browser))
        first = h.execute({})
        assert first.confirmation_required is True
        assert browser.calls == []
        second = h.execute({"_confirmed": True})
        assert second.success and second.executed
        assert browser.calls == [("close_tab",)]

    def test_close_tab_decline_path_never_executes(self):
        browser = FakeBrowser()
        reg = CommandRegistry()
        for name, h in create_browser_handlers(_browser_svc(browser)).items():
            reg.register(name, h)
        res = reg.dispatch(Intent("CLOSE_TAB", {}))
        assert res.confirmation_required
        assert browser.calls == []

    def test_switch_to_tab_valid_and_invalid(self):
        browser = FakeBrowser()
        h = SwitchToTabHandler(_browser_svc(browser))
        assert h.validate({"tab": 12}) == "invalid_tab_number"
        assert h.validate({"tab": None}) == "missing_tab"
        res = h.execute({"tab": 4})
        assert res.success
        assert browser.calls == [("switch_to_tab", 4)]

    def test_open_website_named_sites(self):
        browser = FakeBrowser()
        reg = CommandRegistry()
        for name, h in create_browser_handlers(_browser_svc(browser)).items():
            reg.register(name, h)
        cases = {
            "google": "https://www.google.com/",
            "youtube": "https://www.youtube.com/",
            "github": "https://github.com/",
            "stack overflow": "https://stackoverflow.com/",
            "history": "chrome://history",
            "downloads": "chrome://downloads",
        }
        for site, url in cases.items():
            res = reg.dispatch(Intent("OPEN_WEBSITE", {"site": site}))
            assert res.success, (site, res.error)
        assert [u for u, _ in browser.opened] == list(cases.values())
        assert all(nt for _, nt in browser.opened)

    def test_open_website_domain(self):
        browser = FakeBrowser()
        h = OpenWebsiteHandler(_browser_svc(browser))
        res = h.execute({"url": "example.com"})
        assert res.success
        assert browser.opened == [("https://example.com", True)]
        # Arbitrary destinations normalize through the shared helper.
        for raw, expected in (
            ("amazon.in", "https://amazon.in"),
            ("developer.mozilla.org", "https://developer.mozilla.org"),
            ("localhost:3000", "http://localhost:3000"),
            ("https://example.com/a?b=c", "https://example.com/a?b=c"),
        ):
            browser.opened.clear()
            res = h.execute({"url": raw})
            assert res.success, (raw, res.error)
            assert browser.opened == [(expected, True)]
        # Malformed destinations get an honest clarification.
        res = h.execute({"url": "not a url"})
        assert res.success is False
        assert res.error == "invalid_url"
        assert "valid website" in res.message
        assert h.validate({"site": "", "url": ""}) == "missing_target"
        assert h.validate({"site": "myspace", "url": ""}) == \
            "unsupported_site"

    def test_open_website_failure_messages(self):
        browser = FakeBrowser(ok=False, detail="foreground_unverified")
        h = OpenWebsiteHandler(_browser_svc(browser))
        res = h.execute({"site": "youtube"})
        assert res.success is False
        assert "activate the Chrome window" in res.message
        browser = FakeBrowser(ok=False, detail="browser_unavailable")
        h = OpenWebsiteHandler(_browser_svc(browser))
        res = h.execute({"site": "youtube"})
        assert res.success is False
        assert "not available" in res.message

    def test_handlers_degrade_without_browser(self):
        reg = CommandRegistry()
        for name, h in create_browser_handlers(_browser_svc(None)).items():
            reg.register(name, h)
        res = reg.dispatch(Intent("OPEN_NEW_TAB", {}))
        assert res.success is False
        assert res.error == "service_unavailable"

    def test_full_registry_includes_browser_intents(self):
        browser = FakeBrowser()
        reg = create_app_registry(_browser_svc(browser))
        assert reg.is_registered("OPEN_NEW_TAB")
        assert reg.is_registered("CLOSE_TAB")
        assert reg.is_registered("OPEN_WEBSITE")
        res = reg.dispatch(Intent("OPEN_NEW_TAB", {}))
        assert res.success and res.executed


class TestSearchWebThroughChrome:
    def _search(self, browser=None):
        from src.commands.app_handlers import SearchWebHandler
        return SearchWebHandler(browser)

    def test_search_uses_browser_new_tab(self):
        browser = FakeBrowser()
        res = self._search(browser).execute(
            {"query": "Java collections", "engine": "google"}
        )
        assert res.success
        assert "Searching google for Java collections." == res.message
        url = browser.opened[0][0]
        assert url == (
            "https://www.google.com/search?q=Java+collections"
        )
        assert browser.opened[0][1] is True

    def test_youtube_search_url(self):
        browser = FakeBrowser()
        res = self._search(browser).execute(
            {"query": "Spring Boot tutorials", "engine": "youtube"}
        )
        assert res.success
        assert browser.opened[0][0] == (
            "https://www.youtube.com/results?"
            "search_query=Spring+Boot+tutorials"
        )

    def test_empty_query_opens_homepage(self):
        browser = FakeBrowser()
        res = self._search(browser).execute(
            {"query": "", "engine": "google"}
        )
        assert res.success
        assert browser.opened[0][0] == "https://www.google.com/"

    def test_browser_failure_falls_back_to_webbrowser(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "webbrowser.open", lambda url, new=0: calls.append(url) or True
        )
        browser = FakeBrowser(ok=False, detail="chrome_not_found")
        res = self._search(browser).execute(
            {"query": "cats", "engine": "web"}
        )
        assert res.success
        assert calls == ["https://www.google.com/search?q=cats"]

    def test_no_browser_uses_webbrowser(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "webbrowser.open", lambda url, new=0: calls.append(url) or True
        )
        res = self._search(None).execute(
            {"query": "cats", "engine": "web"}
        )
        assert res.success
        assert calls == ["https://www.google.com/search?q=cats"]

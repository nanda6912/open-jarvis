"""Chrome browser command handlers.

Tab/page operations go through ``svc.browser`` (a
:class:`BrowserController`) which verifies Chrome is foreground before
sending any fixed key chord. Website/search opening builds a URL and
hands it to Chrome's ``--new-tab`` mechanism, preserving the user's
current tab. CLOSE_TAB follows the project's confirmation convention —
it is disruptive but recoverable, so it asks once like
CLOSE_ACTIVE_WINDOW does.
"""

from __future__ import annotations

import logging
from src.commands.handlers import _BaseHandler
from src.commands.registry import CommandResult, PERMISSION_SYSTEM
from src.controllers.browser_control import normalize_url

logger = logging.getLogger(__name__)

# Canonical site key -> URL opened in a new Chrome tab.
SITE_URLS = {
    "google": "https://www.google.com/",
    "youtube": "https://www.youtube.com/",
    "github": "https://github.com/",
    "wikipedia": "https://www.wikipedia.org/",
    "gmail": "https://mail.google.com/",
    "maps": "https://maps.google.com/",
    "stack overflow": "https://stackoverflow.com/",
    # Chrome-internal pages (opened via chrome:// URLs).
    "history": "chrome://history",
    "downloads": "chrome://downloads",
}

def _unavailable(intent_name: str, what: str) -> CommandResult:
    return CommandResult(
        intent_name,
        False,
        message=f"I couldn't reach {what}.",
        error="service_unavailable",
    )


def _browser_result(intent_name: str, ok: bool, detail: str,
                    done_message: str, fail_message: str,
                    data: Optional[dict] = None) -> CommandResult:
    if not ok:
        return CommandResult(
            intent_name, False, message=fail_message,
            error=detail or "op_failed",
        )
    return CommandResult(
        intent_name, True, message=done_message,
        data=data or {}, executed=True,
    )


class _BrowserHandler(_BaseHandler):
    """Base for intents backed by svc.browser (BrowserController)."""

    permission = PERMISSION_SYSTEM
    executable = True
    intent_name = ""

    def __init__(self, svc):
        self._svc = svc

    def _browser(self):
        return getattr(self._svc, "browser", None)

    def validate(self, entities: dict) -> Optional[str]:
        return None


class _TabOpHandler(_BrowserHandler):
    """Simple one-chord tab/page operations."""

    op = ""
    doing = ""
    done = ""

    def execute(self, entities: dict) -> CommandResult:
        browser = self._browser()
        if browser is None:
            return _unavailable(self.intent_name, "the browser service")
        fn = getattr(browser, self.op, None)
        if fn is None:
            return _unavailable(self.intent_name, "the browser service")
        ok, detail = fn()
        if not ok:
            return CommandResult(
                self.intent_name, False,
                message=f"I couldn't {self.doing}.",
                error=detail or "op_failed",
            )
        return CommandResult(
            self.intent_name, True, message=self.done,
            executed=True,
        )


class OpenNewTabHandler(_TabOpHandler):
    intent_name = "OPEN_NEW_TAB"
    op = "new_tab"
    doing = "open a new tab"
    done = "Opening a new tab."


class ReopenClosedTabHandler(_TabOpHandler):
    intent_name = "REOPEN_CLOSED_TAB"
    op = "reopen_closed_tab"
    doing = "reopen the closed tab"
    done = "Restoring the last closed tab."


class NextTabHandler(_TabOpHandler):
    intent_name = "NEXT_TAB"
    op = "next_tab"
    doing = "switch to the next tab"
    done = "Switching to the next tab."


class PreviousTabHandler(_TabOpHandler):
    intent_name = "PREVIOUS_TAB"
    op = "previous_tab"
    doing = "switch to the previous tab"
    done = "Switching to the previous tab."


class RefreshPageHandler(_TabOpHandler):
    intent_name = "REFRESH_PAGE"
    op = "refresh_page"
    doing = "refresh the page"
    done = "Refreshing the page."


class NavigateBackHandler(_TabOpHandler):
    intent_name = "NAVIGATE_BACK"
    op = "navigate_back"
    doing = "go back"
    done = "Going back."


class NavigateForwardHandler(_TabOpHandler):
    intent_name = "NAVIGATE_FORWARD"
    op = "navigate_forward"
    doing = "go forward"
    done = "Going forward."


class ZoomInHandler(_TabOpHandler):
    intent_name = "ZOOM_IN"
    op = "zoom_in"
    doing = "zoom in"
    done = "Zooming in."


class ZoomOutHandler(_TabOpHandler):
    intent_name = "ZOOM_OUT"
    op = "zoom_out"
    doing = "zoom out"
    done = "Zooming out."


class ResetZoomHandler(_TabOpHandler):
    intent_name = "RESET_ZOOM"
    op = "reset_zoom"
    doing = "reset the zoom"
    done = "Resetting the zoom."


class CloseTabHandler(_BrowserHandler):
    """CLOSE_TAB — confirmation-gated like CLOSE_ACTIVE_WINDOW.

    Closing a tab is disruptive but recoverable (Ctrl+Shift+T), so it
    asks once before sending Ctrl+W to the verified Chrome window.
    """

    intent_name = "CLOSE_TAB"

    def execute(self, entities: dict) -> CommandResult:
        browser = self._browser()
        if browser is None:
            return _unavailable(self.intent_name, "the browser service")
        if not entities.get("_confirmed"):
            logger.info("Close-tab requested; awaiting confirmation")
            return CommandResult(
                self.intent_name,
                True,
                message="Should I close the current tab? Say yes to confirm.",
                confirmation_required=True,
                data={"decline_message": "Okay, I won't close it."},
            )
        if entities.get("_confirmed") is not True:
            return CommandResult(
                self.intent_name,
                False,
                message="That confirmation doesn't match this request.",
                error="confirmation_mismatch",
            )
        ok, detail = browser.close_tab()
        if not ok:
            return CommandResult(
                self.intent_name, False,
                message="I couldn't close the tab.",
                error=detail or "op_failed",
            )
        logger.info("Close-tab executed")
        return CommandResult(
            self.intent_name, True,
            message="Closing the current tab.",
            executed=True,
        )


class SwitchToTabHandler(_BrowserHandler):
    """SWITCH_TO_TAB — select tab N (Chrome supports 1-8, 9 = last)."""

    intent_name = "SWITCH_TO_TAB"

    def validate(self, entities: dict) -> Optional[str]:
        tab = entities.get("tab")
        if tab is None:
            return "missing_tab"
        try:
            n = int(tab)
        except (TypeError, ValueError):
            return "invalid_tab_number"
        if n < 1 or n > 9:
            return "invalid_tab_number"
        return None

    def execute(self, entities: dict) -> CommandResult:
        browser = self._browser()
        if browser is None:
            return _unavailable(self.intent_name, "the browser service")
        n = int(entities["tab"])
        ok, detail = browser.switch_to_tab(n)
        if not ok:
            if detail == "invalid_tab_number":
                message = (
                    "Chrome only supports switching to tabs 1 through 8, "
                    "or 9 for the last tab."
                )
            else:
                message = "I couldn't switch to that tab."
            return CommandResult(
                self.intent_name, False, message=message,
                error=detail or "op_failed",
            )
        label = "the last tab" if n == 9 else f"tab {n}"
        return CommandResult(
            self.intent_name, True,
            message=f"Switching to {label}.",
            data={"tab": n},
            executed=True,
        )


class OpenWebsiteHandler(_BrowserHandler):
    """OPEN_WEBSITE — open any website in a new Chrome tab.

    Accepts canonical site keys (``SITE_URLS``) and arbitrary
    destinations — domains with any TLD, subdomains, ports, paths,
    full ``http(s)://`` URLs and localhost addresses — normalized by
    :func:`normalize_url`. Invalid destinations get an honest
    clarification instead of an unrelated page.
    """

    intent_name = "OPEN_WEBSITE"

    def validate(self, entities: dict) -> Optional[str]:
        site = str(entities.get("site") or "").strip().lower()
        url = str(entities.get("url") or "").strip()
        if site and site not in SITE_URLS:
            return "unsupported_site"
        if not site and not url:
            return "missing_target"
        return None

    def _resolve_url(self, entities: dict):
        """Return ``(url, label)`` or ``(None, raw_destination)``."""
        site = str(entities.get("site") or "").strip().lower()
        if site:
            return SITE_URLS.get(site), site
        raw = str(entities.get("url") or "").strip()
        url = normalize_url(raw)
        return url, (raw or "the site")

    def execute(self, entities: dict) -> CommandResult:
        browser = self._browser()
        if browser is None:
            return _unavailable(self.intent_name, "the browser service")
        url, label = self._resolve_url(entities)
        if url is None:
            logger.info(
                "OPEN_WEBSITE rejected invalid destination %r",
                entities.get("url"),
            )
            return CommandResult(
                self.intent_name, False,
                message="I couldn't identify a valid website.",
                error="invalid_url",
            )
        logger.info(
            "OPEN_WEBSITE opening %s (normalized=%s)", label, url,
        )
        ok, detail = browser.open_url(url, new_tab=True)
        if not ok:
            if detail in ("focus_failed", "foreground_unverified"):
                message = "I couldn't activate the Chrome window."
            elif detail == "browser_unavailable":
                message = "Chrome is not available."
            elif detail == "invalid_url":
                message = "I couldn't identify a valid website."
            else:
                message = f"I couldn't open {label}."
            return CommandResult(
                self.intent_name, False, message=message,
                error=detail or "open_failed",
            )
        return CommandResult(
            self.intent_name, True,
            message=f"Opening {label}.",
            data={"url": url},
            executed=True,
        )


def create_browser_handlers(svc) -> dict:
    """All browser-intent handlers keyed by intent name."""
    return {
        "OPEN_WEBSITE": OpenWebsiteHandler(svc),
        "OPEN_NEW_TAB": OpenNewTabHandler(svc),
        "CLOSE_TAB": CloseTabHandler(svc),
        "REOPEN_CLOSED_TAB": ReopenClosedTabHandler(svc),
        "NEXT_TAB": NextTabHandler(svc),
        "PREVIOUS_TAB": PreviousTabHandler(svc),
        "SWITCH_TO_TAB": SwitchToTabHandler(svc),
        "REFRESH_PAGE": RefreshPageHandler(svc),
        "NAVIGATE_BACK": NavigateBackHandler(svc),
        "NAVIGATE_FORWARD": NavigateForwardHandler(svc),
        "ZOOM_IN": ZoomInHandler(svc),
        "ZOOM_OUT": ZoomOutHandler(svc),
        "RESET_ZOOM": ResetZoomHandler(svc),
    }

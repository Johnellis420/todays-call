"""Shared fixtures for the Today's Call browser tests.

Serves the repo folder on a local port and opens it in a phone-sized
headless Chromium. Run everything with:  python3 -m pytest tests -q
"""
import functools
import http.server
import pathlib
import socketserver
import threading

import pytest
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PHONE = {"width": 390, "height": 844}

# Closes the how-it-works guide and badge pop-up whenever they appear, so they
# don't block taps in tests that aren't about them.
DISMISS_OVERLAYS = """
setInterval(() => {
  try {
    if (window.__keepOverlays) return;
    const g = document.getElementById('guide');
    if (g && !g.classList.contains('hide') && typeof closeGuide === 'function') closeGuide();
    const b = document.getElementById('badgePop');
    if (b && !b.classList.contains('hide')) b.classList.add('hide');
  } catch (_) {}
}, 30);
"""


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


@pytest.fixture(scope="session")
def server():
    handler = functools.partial(_Quiet, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://localhost:{port}/"   # the app only registers its service worker on https or localhost
    httpd.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def new_ctx(browser, sw="block"):
    # Most tests block the service worker: its first activation reloads the page,
    # which races with the test. test_offline_reload turns it on.
    c = browser.new_context(viewport=PHONE, device_scale_factor=2, is_mobile=True, has_touch=True,
                            accept_downloads=True, service_workers=sw)
    c.add_init_script(DISMISS_OVERLAYS)
    return c


@pytest.fixture
def ctx(browser):
    c = new_ctx(browser)
    yield c
    c.close()


@pytest.fixture
def page(ctx, server):
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    yield pg
    assert not errors, f"JavaScript errors on the page: {errors}"


def finish_setup(pg, focus=None):
    """Walk the setup wizard with defaults. Returns when Today is showing."""
    pg.click("#wzNext")                       # Welcome -> Units
    pg.evaluate("suJump(8)")                  # jump to the last step
    pg.click("#wzNext")                       # I understand. Let's go
    pg.wait_for_selector("#viewToday:not(.hide)")


def check_in(pg, sleep_q=4, sore=2, energy=4, sleep_pick=4):
    """sleep_pick: which quick-pick chip (1-6); the 4th is the person's usual sleep need."""
    pg.click(f"#sleepPicks button:nth-child({sleep_pick})")
    for key, v in (("sleepQ", sleep_q), ("sore", sore), ("energy", energy)):
        pg.click(f'.seg[data-key="{key}"] button:nth-child({v})')
    pg.click("#saveBtn")

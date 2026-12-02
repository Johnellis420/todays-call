"""Install prompts that protect people's data in browser tabs."""
from conftest import PHONE, DISMISS_OVERLAYS, check_in, finish_setup

IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
STANDALONE = "Object.defineProperty(navigator, 'standalone', {get: () => true});"


def open_page(browser, server, ua=None, standalone=False):
    kw = dict(viewport=PHONE, is_mobile=True, has_touch=True, accept_downloads=True, service_workers="block")
    if ua:
        kw["user_agent"] = ua
    c = browser.new_context(**kw)
    c.add_init_script(DISMISS_OVERLAYS)
    if standalone:
        c.add_init_script(STANDALONE)
    pg = c.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    return c, pg, errors


def test_iphone_safari_asks_to_install_before_setup(browser, server):
    c, pg, errors = open_page(browser, server, IPHONE_UA)
    try:
        assert pg.is_visible("#iosFirst")
        assert "Add to Home Screen" in pg.text_content("#iosFirst")
        assert not errors
    finally:
        c.close()


def test_iphone_home_screen_app_shows_no_install_nag(browser, server):
    c, pg, errors = open_page(browser, server, IPHONE_UA, standalone=True)
    try:
        assert pg.inner_html("#suInstall") == ""
        finish_setup(pg)
        check_in(pg)
        assert pg.inner_html("#installGuard") == ""
        assert not errors
    finally:
        c.close()


def test_iphone_safari_with_data_gets_move_steps_and_snooze(browser, server):
    c, pg, errors = open_page(browser, server, IPHONE_UA)
    try:
        finish_setup(pg)
        assert pg.inner_html("#installGuard") == "", "no warning before there's anything to lose"
        check_in(pg)
        txt = pg.text_content("#installGuard")
        assert "isn't safe in Safari" in txt and "Restore a backup" in txt
        pg.click("#installGuard button:has-text('Later')")
        assert pg.inner_html("#installGuard") == ""
        pg.reload()
        pg.wait_for_selector("#viewToday:not(.hide)")
        assert pg.inner_html("#installGuard") == "", "snooze survives a reload"
        assert not errors
    finally:
        c.close()


def test_android_install_button_uses_browser_prompt(page):
    finish_setup(page)
    check_in(page)
    page.evaluate("""
      window.__prompted = 0;
      const e = new Event('beforeinstallprompt');
      e.prompt = () => { window.__prompted++; };
      e.userChoice = Promise.resolve({outcome: 'accepted'});
      window.dispatchEvent(e);
    """)
    assert "Install the app" in page.text_content("#installGuard")
    page.click("#installGuard button:has-text('Install')")
    page.wait_for_function("window.__prompted === 1")
    page.wait_for_function("document.querySelector('#installGuard button.btn:not(.ghost)') === null")

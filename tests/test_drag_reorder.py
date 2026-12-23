"""John, Dec 23: Reorder should let you drag, as well as use the arrows, so something at the bottom can go to the top easily."""
from conftest import finish_setup, check_in, DISMISS_OVERLAYS


def names(pg):
    return pg.evaluate("currentPlan.items.map(i=>i.orig)")


def setup(browser, server, height=844):
    c = browser.new_context(viewport={"width": 390, "height": height}, has_touch=True, is_mobile=True, device_scale_factor=2, service_workers="block")
    c.add_init_script(DISMISS_OVERLAYS)
    pg = c.new_page()
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(pg)
    check_in(pg)
    pg.wait_for_function("currentPlan && currentPlan.items.length>=4")
    pg.evaluate("toggleReorder()")
    return c, pg


def center(pg, i):
    b = pg.locator("#planCard .grip").nth(i).bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def touch(cdp, kind, x=None, y=None):
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": y}]})


def test_drag_bottom_to_top_and_back_by_touch(browser, server):
    c, pg = setup(browser, server)
    cdp = c.new_cdp_session(pg)
    before = names(pg)
    n = len(before)
    pg.locator("#planCard .ordbar").evaluate("e=>window.scrollTo(0, e.getBoundingClientRect().top+scrollY-150)")
    x, y = center(pg, n - 1)
    _, y0 = center(pg, 0)
    touch(cdp, "touchStart", x, y)
    for k in range(1, 9):
        touch(cdp, "touchMove", x, y + (y0 - 10 - y) * k / 8)
    assert pg.locator("#planCard .px.drag").count() == 1
    assert pg.evaluate("[...document.querySelectorAll('#planCard .px.ro')].every(r=>r.offsetHeight>30)")   # the other rows stay visible while dragging
    touch(cdp, "touchEnd")
    assert names(pg) == [before[-1]] + before[:-1]
    assert pg.evaluate("prefs.dayOrder[form.date]") == names(pg)          # saved
    # middle move, downward by one
    x, a = center(pg, 0)
    _, b = center(pg, 1)
    touch(cdp, "touchStart", x, a)
    for k in range(1, 6):
        touch(cdp, "touchMove", x, a + (b - a) * k / 5)
    touch(cdp, "touchEnd")
    assert names(pg)[:2] == [before[0], before[-1]]
    # arrows still work
    pg.locator("#planCard [aria-label='Move up']").nth(1).click()
    assert names(pg)[0] == before[-1]
    c.close()


def test_tap_or_cancel_changes_nothing(browser, server):
    c, pg = setup(browser, server)
    before = names(pg)
    pg.locator("#planCard .grip").nth(1).scroll_into_view_if_needed()
    pg.locator("#planCard .grip").nth(1).tap()
    assert names(pg) == before and pg.evaluate("!(prefs.dayOrder||{})[form.date]")
    cdp = c.new_cdp_session(pg)
    x, y = center(pg, 1)
    touch(cdp, "touchStart", x, y)
    touch(cdp, "touchMove", x, y + 120)
    touch(cdp, "touchCancel")
    assert names(pg) == before and pg.locator("#planCard .px.drag").count() == 0
    c.close()


def test_page_scrolls_while_dragging_on_a_short_screen(browser, server):
    c, pg = setup(browser, server, height=480)
    cdp = c.new_cdp_session(pg)
    before = names(pg)
    pg.locator("#planCard .px.ro").last.evaluate("e=>window.scrollTo(0, e.getBoundingClientRect().bottom+scrollY-320)")
    s0 = pg.evaluate("scrollY")
    x, y = center(pg, len(before) - 1)
    touch(cdp, "touchStart", x, y)
    touch(cdp, "touchMove", x, 60)
    pg.wait_for_timeout(1500)
    assert pg.evaluate("scrollY") < s0
    touch(cdp, "touchEnd")
    assert names(pg)[0] == before[-1]
    c.close()

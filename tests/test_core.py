"""Core flows: setup, check-in, logging, reload, backup/restore, units, offline."""
import json
import re

from conftest import ROOT, check_in, finish_setup, new_ctx


def test_versions_match_and_sw_intact():
    """Lesson from v1.4.0: sw.js was once emptied by a script. Never again."""
    html = (ROOT / "index.html").read_text()
    sw = (ROOT / "sw.js").read_text()
    app_v = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', html).group(1)
    sw_v = re.search(r'VERSION\s*=\s*"tc-([^"]+)"', sw).group(1)
    assert app_v == sw_v, f"index.html is {app_v} but sw.js is {sw_v}"
    for needed in ('addEventListener("install"', 'addEventListener("fetch"', "index.html"):
        assert needed in sw, f"sw.js is missing {needed}"
    for f in re.findall(r'"((?:icons|fonts)/[^"]+)"', sw):
        assert (ROOT / f).exists(), f"sw.js caches {f}, which doesn't exist"


def test_setup_lands_on_today(page):
    assert page.is_visible("#viewSetup")
    finish_setup(page)
    prof = page.evaluate("JSON.parse(localStorage.getItem('tc.profile'))")
    assert prof["split"], "setup saved no split"
    assert prof["units"] == "lb"


def test_checkin_saves_and_survives_reload(page):
    finish_setup(page)
    check_in(page)
    page.wait_for_function("document.getElementById('callCard').textContent.length > 20")
    call = page.text_content("#callCard")
    assert re.search(r"Rest|Hypertrophy|Heavy", call), call
    page.reload()
    page.wait_for_selector("#viewToday:not(.hide)")
    logs = page.evaluate("JSON.parse(localStorage.getItem('tc.logs'))")
    assert len(logs) == 1


def log_set(page, name="Barbell Bench Press", w="135", r="10"):
    page.click("#tabLifts")
    page.fill("#exName", name)
    page.dispatch_event("#exName", "change")   # let the auto-prefill run before typing the weight
    page.fill("#wIn", w)
    page.fill("#rIn", r)
    page.fill("#sIn", "1")
    page.evaluate("addSet()")


def test_log_set_survives_reload(page):
    finish_setup(page)
    log_set(page)
    page.reload()
    page.wait_for_selector("#viewToday:not(.hide)")
    lifts = page.evaluate("JSON.parse(localStorage.getItem('tc.lifts'))")
    sets = [s for day in lifts.values() for s in day['entries']]
    assert len(sets) == 1 and sets[0]["w"] == 135 and sets[0]["r"] == 10


def test_kg_switch_converts_lifts(page):
    finish_setup(page)
    log_set(page, w="100")
    page.evaluate("changeUnits('kg')")
    lifts = page.evaluate("JSON.parse(localStorage.getItem('tc.lifts'))")
    w = [s for day in lifts.values() for s in day['entries']][0]["w"]
    assert abs(w - 45.4) < 0.6, w


def test_backup_and_restore_round_trip(page, tmp_path):
    finish_setup(page)
    check_in(page)
    log_set(page)
    page.evaluate("navigator.canShare = undefined")      # force a download instead of the share sheet
    with page.expect_download() as dl:
        page.evaluate("exportData()")
    path = tmp_path / "backup.json"
    dl.value.save_as(path)
    data = json.loads(path.read_text())
    assert data["app"] == "todays-call" and data["logs"] and data["lifts"]

    page.evaluate("localStorage.clear()")
    page.reload()
    page.wait_for_selector("#viewSetup:not(.hide)")
    page.set_input_files("#importFile", str(path))
    page.wait_for_function("localStorage.getItem('tc.lifts') && localStorage.getItem('tc.lifts').length > 5")
    lifts = page.evaluate("JSON.parse(localStorage.getItem('tc.lifts'))")
    assert [s for day in lifts.values() for s in day['entries']][0]["w"] == 135


def test_offline_reload(browser, server):
    ctx = new_ctx(browser, sw="allow")
    pg = ctx.new_page()
    pg.goto(server)
    # The app reloads itself once when the worker takes control, which can cut off
    # whatever the test is doing at that moment. Keep checking until it settles.
    for _ in range(60):
        try:
            if pg.evaluate("!!navigator.serviceWorker.controller"):
                break
        except Exception:
            pass
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(1500)
    pg.wait_for_load_state("load")
    assert pg.evaluate("!!navigator.serviceWorker.controller"), "service worker never took control"
    ctx.set_offline(True)
    try:
        pg.reload()
        pg.wait_for_function("typeof renderSetup === 'function'", timeout=10000)
        assert pg.is_visible("#viewSetup") or pg.is_visible("#viewToday")
    finally:
        ctx.close()

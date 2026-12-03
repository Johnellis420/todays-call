"""Tapping a button while typing in a field must still hit the button.

On a barbell lift, leaving the weight box redraws the plate counter, which used to move
Add set by ~67 px between finger-down and finger-up, so edge taps missed.
"""
import pytest

from conftest import finish_setup

BTN = "[...document.querySelectorAll('#viewLifts button')].find(x => x.textContent.trim() === 'Add set')"


@pytest.mark.parametrize("fy", [0.12, 0.5, 0.88])
@pytest.mark.parametrize("fx", [0.05, 0.5, 0.95])
def test_add_set_works_anywhere_on_the_button_while_typing(page, fx, fy):
    page.set_viewport_size({"width": 430, "height": 932})
    finish_setup(page)
    page.click("#tabLifts")
    page.click("#exName")
    page.keyboard.type("Barbell Bench Press")
    page.click("#rIn")
    page.wait_for_timeout(50)
    page.keyboard.press("Control+A")
    page.keyboard.type("8")
    page.click("#wIn")
    page.wait_for_timeout(50)
    page.keyboard.press("Control+A")
    page.keyboard.type("137")                 # still typing in the weight box
    r = page.evaluate(f"(() => {{ const b = {BTN}; b.scrollIntoView({{block: 'center'}}); const r = b.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }})()")
    page.mouse.click(r[0] + r[2] * fx, r[1] + r[3] * fy)
    page.wait_for_timeout(150)
    sets = page.evaluate("Object.values(lifts).flatMap(d => d.entries).length")
    assert sets == 1, f"tap at {fx:.0%} across, {fy:.0%} down didn't add the set"
    assert page.evaluate("Object.values(lifts).flatMap(d => d.entries)[0].w") == 137, "the typed weight was used"


def test_touch_tap_at_edge_while_typing(page):
    page.set_viewport_size({"width": 430, "height": 932})
    finish_setup(page)
    page.click("#tabLifts")
    page.click("#exName")
    page.keyboard.type("Barbell Bench Press")
    page.fill("#rIn", "5")
    page.click("#wIn")
    page.wait_for_timeout(50)
    page.keyboard.press("Control+A")
    page.keyboard.type("185")
    r = page.evaluate(f"(() => {{ const b = {BTN}; b.scrollIntoView({{block: 'center'}}); const r = b.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }})()")
    page.touchscreen.tap(r[0] + r[2] * 0.95, r[1] + r[3] * 0.12)
    page.wait_for_timeout(150)
    assert page.evaluate("Object.values(lifts).flatMap(d => d.entries).map(e => e.w)") == [185]


def test_typed_value_is_kept_when_tapping_save(page):
    """The field's change handler still runs before the button's, so typed values aren't lost."""
    finish_setup(page)
    for key in ("sleepQ", "sore", "energy"):
        page.click(f'.seg[data-key="{key}"] button:nth-child(3)')
    page.click("#bwIn")
    page.wait_for_timeout(50)
    page.keyboard.press("Control+A")
    page.keyboard.type("227.4")                # still focused when Save is tapped
    page.click("#saveBtn")
    log = page.evaluate("Object.values(JSON.parse(localStorage.getItem('tc.logs')))[0]")
    assert log.get("bw") == 227.4, log

"""Tester feedback: the Lifts tab shows today's plan (order, sets, reps, weight), swaps included, and a tap fills it in."""
from conftest import check_in, finish_setup


def open_lifts(page):
    page.evaluate("showView('lifts')")
    page.wait_for_selector("#liftPlan .lpr")


def test_lifts_tab_lists_todays_plan_in_order(page):
    finish_setup(page)
    check_in(page)
    plan = page.evaluate("currentPlan.items.map(i=>i.name)")
    open_lifts(page)
    rows = page.evaluate("[...document.querySelectorAll('#liftPlan .lpr b')].map(b=>b.textContent)")
    assert rows == plan
    first = page.inner_text("#liftPlan .lpr >> nth=0")
    assert "×" in first                                        # sets × reps shown


def test_a_swap_on_today_shows_on_lifts_and_fills_in(page):
    finish_setup(page)
    check_in(page)
    orig = page.evaluate("currentPlan.items[1].name")
    page.evaluate("pickSwap(1, 'Goblet Squat')")
    assert page.evaluate("currentPlan.items[1].name") == "Goblet Squat", orig
    open_lifts(page)
    assert "Goblet Squat" in page.inner_text("#liftPlan .lpr >> nth=1")
    page.click("#liftPlan .lpr >> nth=1")
    assert page.input_value("#exName") == "Goblet Squat"
    page.fill("#wIn", "50")
    page.fill("#rIn", "12")
    page.click("button:has-text('Add set')")
    assert "✓" in page.inner_text("#liftPlan .lpr >> nth=1")

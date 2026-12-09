"""Beta tester: add exercises to today's plan before lifting, without logging a set or starting the timer."""
from conftest import check_in, finish_setup


def test_add_by_search_plans_without_starting_the_workout(page):
    finish_setup(page)
    check_in(page)
    page.click(".px.addx")
    page.fill("#addSearch", "hip abduction")
    page.wait_for_selector("#addRes button")
    page.click("#addRes button >> nth=0")
    page.fill("#addSearch", "leg kickback knee bent")
    page.click("#addRes button:has-text('Add “Leg Kickback Knee Bent”')")
    names = page.evaluate("currentPlan.items.map(i=>i.name)")
    assert any("Abduction" in n for n in names) and "Leg Kickback Knee Bent" in names, names
    assert page.evaluate("liftEntries(form.date).length") == 0          # nothing logged
    assert not page.evaluate("!!(sessions[form.date] && sessions[form.date].start)")   # timer not started
    assert page.is_visible("#addSearch")                                 # panel stays open for more

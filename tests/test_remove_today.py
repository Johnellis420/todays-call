"""John: a remove button on the suggested exercises too (today only, with a way back)."""
from conftest import check_in, finish_setup


def test_remove_a_suggested_exercise_for_today_and_put_it_back(page):
    finish_setup(page)
    check_in(page)
    first = page.evaluate("currentPlan.items[0].name")
    n = page.evaluate("currentPlan.items.length")
    page.click(".card.plan .px >> nth=0 >> button:has-text('Remove')")
    assert page.evaluate("currentPlan.items.length") == n - 1
    assert first not in page.evaluate("currentPlan.items.map(i=>i.name)")
    assert "Removed for today" in page.inner_text(".card.plan")
    # tomorrow's plan isn't affected
    assert page.evaluate("daySkips(shift(form.date,1)).length") == 0
    page.click(".card.plan button:has-text('put back')")
    assert page.evaluate("currentPlan.items.length") == n
    assert page.evaluate("currentPlan.items.map(i=>i.name)")[0] == first

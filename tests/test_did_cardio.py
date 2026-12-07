"""Tester: a Cardio choice in 'What did you train?' that doesn't move the lifting split."""
from conftest import check_in, finish_setup


def test_cardio_chip_counts_the_day_but_keeps_the_split(page):
    finish_setup(page)
    check_in(page)
    nxt = page.evaluate("plannedSplit(form.date)")
    page.evaluate("openSheet('shDid')")
    page.click("#didChips button:has-text('Cardio')")
    assert page.evaluate("logs[form.date].did") == "Cardio"
    assert page.evaluate("workedOut(form.date)") is True                    # ★ on the calendar
    assert page.evaluate("nextSplit(shift(form.date,1))") == nxt            # lifting split didn't move
    assert page.evaluate("splitFor(form.date)") == nxt
    assert "Log the cardio" in page.inner_text("#shDid")

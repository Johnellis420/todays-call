"""Beginner guardrails and warm-ups (Dec 3 review)."""
from conftest import check_in

TODAY = "2026-12-10"


def setup_as(page, exp):
    page.clock.install(time=TODAY + "T07:00:00")
    page.reload()
    page.wait_for_function("typeof renderSetup === 'function'")
    page.click("#wzNext")
    page.evaluate("suJump(3)")
    page.click(f"#suExp button[data-v='{exp}']")
    page.evaluate("suJump(8)")
    page.click("#wzNext")
    page.wait_for_selector("#viewToday:not(.hide)")


def great_morning(page):
    return page.evaluate(f"""(() => {{ const f = blankForm('{TODAY}'); f.sleepH = 9; f.sleepQ = 5; f.sore = 1; f.energy = 5; return assess(f); }})()""")


def test_experience_is_asked_and_saved(page):
    setup_as(page, "new")
    assert page.evaluate("profile.exp") == "new"


def test_new_lifter_gets_no_heavy_day_in_first_4_weeks(page):
    setup_as(page, "new")
    a = great_morning(page)
    assert a["call"] == "hyper"
    assert any("first 4 weeks" in w[0] for w in a["why"])


def test_after_4_weeks_heavy_is_allowed(page):
    setup_as(page, "new")
    page.evaluate("profile.acceptedAt = '2026-11-01T12:00:00Z'; store(KEYS.profile, profile)")
    assert great_morning(page)["call"] == "comp"


def test_experienced_lifter_can_go_heavy(page):
    setup_as(page, "exp")
    assert great_morning(page)["call"] == "comp"


def test_no_weighted_pullups_in_starter_plans(page):
    setup_as(page, "new")
    names = page.evaluate("Object.keys(DAYTYPES).flatMap(k => [...tmplFor(k, 'comp'), ...tmplFor(k, 'hyper')])")
    assert "Weighted Pull-up" not in names
    assert "Assisted Pull-up Machine" in names


def test_experienced_starter_plans_use_bodyweight_pullups(page):
    setup_as(page, "exp")
    names = page.evaluate("Object.keys(DAYTYPES).flatMap(k => tmplFor(k, 'comp'))")
    assert "Weighted Pull-up" not in names and "Pull-up" in names


def test_weighted_pullups_stay_if_you_already_do_them(page):
    setup_as(page, "exp")
    page.evaluate("""(() => { lifts['2026-12-01'] = {split: profile.split[0].name, entries: [{id: 'w', name: 'Weighted Pull-up', w: 25, r: 6, s: 3}]};
      store(KEYS.lifts, lifts); })()""")
    assert page.evaluate("tmplSub('Weighted Pull-up')") == "Weighted Pull-up"


def test_heavy_top_set_gets_warm_up_ramp(page):
    setup_as(page, "exp")
    assert page.evaluate("warmRamp('Barbell Bench Press', 225)") == "45×10, 115×5, 160×3, 190×1 lb"
    assert page.evaluate("warmRamp('DB Bench Press', 80)").startswith("40×5")

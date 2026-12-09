"""＋ Add an exercise: picking one puts it at the bottom of today's plan with a target."""
from conftest import check_in, finish_setup


def plan_names(page):
    return page.evaluate("currentPlan.items.map(it => it.name)")


def setup_with_history(page):
    finish_setup(page)
    # A past session on today's split day, so the plan and the add-list have real numbers
    page.evaluate("""(() => { const sp = plannedSplit(form.date) || profile.split[0].name;
      // Older session: Cable Fly done first, when fresh
      lifts['2026-10-25'] = {split: sp, entries: [
        {id: 'b1', name: 'Cable Fly', w: 40, r: 12, s: 3},
        {id: 'b2', name: 'Rear Delt Face Pulls', w: 40, r: 12, s: 3}]};
      // Latest session, which today's plan follows: chest work, no fly
      lifts['2026-11-01'] = {split: sp, entries: [
        {id: 'a1', name: 'Barbell Bench Press', w: 185, r: 8, s: 4},
        {id: 'a2', name: 'Incline DB Press', w: 70, r: 10, s: 3}]};
      store(KEYS.lifts, lifts);
      // logging moves the rotation on, so pin today to that split day
      prefs.dayPlan = {...(prefs.dayPlan || {}), [localDate(new Date())]: sp}; store(KEYS.prefs, prefs); })()""")
    check_in(page)
    page.wait_for_function("typeof currentPlan !== 'undefined' && currentPlan && currentPlan.items.length > 0")


def test_pick_adds_row_with_suggested_weight(page):
    setup_with_history(page)
    before = len(plan_names(page))
    page.click("#planCard .addx")
    chip = page.locator("#planCard .alts .chips button:not(:has-text('Type my own'))").first
    name = chip.evaluate("b => b.firstChild.textContent.trim()")
    chip.click()
    assert page.is_visible("#viewToday"), "stays on Today"
    names = plan_names(page)
    assert len(names) == before + 1 and names[-1] == name, names
    last = page.evaluate("currentPlan.items[currentPlan.items.length-1]")
    assert last["added"] and last["rx"]["sets"] >= 1
    assert "You added this today" in page.text_content("#planCard")
    page.reload()
    page.wait_for_function("typeof currentPlan !== 'undefined' && currentPlan && currentPlan.items.length > 0")
    assert plan_names(page)[-1] == name, "survives a reload"


def test_added_row_has_weight_from_history(page):
    setup_with_history(page)
    page.evaluate("addToPlan('Rear Delt Face Pulls')")
    it = page.evaluate("currentPlan.items.find(x => x.name === 'Rear Delt Face Pulls')")
    assert it and it["w"] and 35 <= it["w"] <= 50, it


def test_remove_and_no_duplicates(page):
    setup_with_history(page)
    page.evaluate("addToPlan('DB Lateral Raise'); addToPlan('DB Lateral Raise')")
    assert plan_names(page).count("DB Lateral Raise") == 1
    page.click("#planCard .px:has-text('DB Lateral Raise') button:has-text('Remove')")
    assert "DB Lateral Raise" not in plan_names(page)


def test_added_rows_are_not_trimmed_by_session_length(page):
    setup_with_history(page)
    page.evaluate("profile.sessMin = 30; profile.warmIn = true; store(KEYS.profile, profile)")
    for n in ("DB Lateral Raise", "Hammer Curl", "Leg Extension"):
        page.evaluate(f"addToPlan({n!r})")
    names = plan_names(page)
    for n in ("DB Lateral Raise", "Hammer Curl", "Leg Extension"):
        assert any(n in x for x in names), (n, names)


def test_added_late_in_workout_is_lighter(page):
    """Cable Fly was last done first (0 chest sets before it). Added at the end of a
    bench + incline day, it comes after 7+ chest sets, so the weight drops."""
    setup_with_history(page)
    page.evaluate("addToPlan('Cable Fly')")
    it = page.evaluate("currentPlan.items.find(x => x.name === 'Cable Fly')")
    assert it["added"] and it.get("orderAdj"), it
    assert it["orderAdj"]["to"] < it["orderAdj"]["from"]
    assert "Later in the workout than last time" in page.text_content("#planCard")

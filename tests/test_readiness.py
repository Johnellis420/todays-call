"""Readiness call: an ordinary good morning is a normal (volume) day; heavy is earned and varied."""
from conftest import finish_setup

TODAY = "2026-12-10"


def prep(page, days=None):
    page.clock.install(time=TODAY + "T07:00:00")
    page.reload()
    page.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(page)
    if days:
        page.evaluate(f"profile.days = {days}; store(KEYS.profile, profile)")


def history(page, scores, call="hyper", split_of=None):
    """Check-ins (and a lifting day) for the days before TODAY, newest last."""
    page.evaluate(f"""(() => {{
      const sc = {scores!r}; const S = profile.split.map(d => d.name);
      sc.forEach((v, i) => {{ const d = shift('{TODAY}', -(sc.length - i) * 2);   // every other day, so no streaks
        logs[d] = {{date: d, sleepH: 7.5, sleepQ: 4, sore: 2, energy: 4, score: v, call: '{call}'}};
        lifts[d] = {{split: S[i % S.length], entries: [{{id: 'h' + i, name: 'Barbell Bench Press', w: 135, r: 8, s: 3}}]}}; }});
      store(KEYS.logs, logs); store(KEYS.lifts, lifts); }})()""")


def call_for(page, sleep=None, q=4, sore=2, energy=4):
    return page.evaluate(f"""(() => {{ const f = blankForm('{TODAY}'); f.sleepH = {sleep if sleep is not None else 'personal(f.date).need'};
      f.sleepQ = {q}; f.sore = {sore}; f.energy = {energy}; return assess(f); }})()""")


def test_an_ordinary_good_morning_is_a_volume_day_once_it_knows_you(page):
    prep(page, days=7)
    history(page, [82, 84, 83, 81, 85, 83, 82, 84])
    a = call_for(page)                     # the same kind of morning as usual
    assert a["call"] == "hyper", a["score"]
    assert a["bar"] >= 84


def test_a_better_than_usual_morning_earns_heavy(page):
    prep(page)
    history(page, [70, 72, 69, 71, 73, 70, 72, 71])
    a = call_for(page, q=5, sore=1, energy=5)
    assert a["call"] == "comp", (a["score"], a["bar"])


def test_heavy_alternates_per_split_day(page):
    prep(page)
    history(page, [60, 62, 61, 63, 60, 62, 61, 63])
    split = page.evaluate(f"plannedSplit('{TODAY}')")
    page.evaluate(f"""(() => {{ const d = shift('{TODAY}', -3);
      logs[d] = {{date: d, sleepH: 8, sleepQ: 5, sore: 1, energy: 5, score: 95, call: 'comp'}};
      lifts[d] = {{split: {split!r}, entries: [{{id: 'x', name: 'Barbell Bench Press', w: 185, r: 5, s: 3}}]}};
      store(KEYS.logs, logs); store(KEYS.lifts, lifts); }})()""")
    a = call_for(page, q=5, sore=1, energy=5)
    assert a["call"] == "hyper"
    assert any("was heavy" in w[0] for w in a["why"])


def test_heavy_is_capped_per_week(page):
    prep(page, days=4)                     # 4 days a week: max 1 heavy day
    history(page, [60, 62, 61, 63, 60, 62, 61, 63])
    page.evaluate(f"""(() => {{ const d = shift('{TODAY}', -2); logs[d].call = 'comp'; store(KEYS.logs, logs); }})()""")
    page.evaluate(f"""(() => {{ const d = shift('{TODAY}', -2); lifts[d].split = profile.split[profile.split.length-1].name;
      store(KEYS.lifts, lifts); }})()""")
    a = call_for(page, q=5, sore=1, energy=5)
    assert a["call"] == "hyper"
    assert any("heavy day" in w[0] and "max 1" in w[0] for w in a["why"])


def test_new_user_needs_a_clearly_good_morning_for_heavy(page):
    prep(page, days=7)
    a = call_for(page, q=4, sore=2, energy=4)
    assert a["bar"] == page.evaluate("goal().heavy") + 6


def test_six_day_split_isnt_penalized_on_day_six(page):
    prep(page, days=6)
    page.evaluate(f"""(() => {{ for (let i = 1; i <= 5; i++) {{ const d = shift('{TODAY}', -i);
      lifts[d] = {{split: profile.split[i % profile.split.length].name, entries: [{{id: 's' + i, name: 'Leg Press', w: 300, r: 10, s: 3}}]}}; }}
      store(KEYS.lifts, lifts); }})()""")
    a = call_for(page)
    assert not any(w[1] == "−10" and "straight" in w[0] for w in a["why"]), a["why"]


def test_five_day_plan_is_penalized_past_five_in_a_row(page):
    prep(page, days=5)
    page.evaluate(f"""(() => {{ for (let i = 1; i <= 5; i++) {{ const d = shift('{TODAY}', -i);
      lifts[d] = {{split: profile.split[i % profile.split.length].name, entries: [{{id: 's' + i, name: 'Leg Press', w: 300, r: 10, s: 3}}]}}; }}
      store(KEYS.lifts, lifts); }})()""")
    a = call_for(page)
    assert any(w[1] == "−10" and "straight" in w[0] for w in a["why"]), a["why"]


def test_call_card_matches_the_plan(page):
    prep(page)
    page.click("#sleepPicks button:nth-child(4)")
    for key, v in (("sleepQ", 4), ("sore", 2), ("energy", 4)):
        page.click(f'.seg[data-key="{key}"] button:nth-child({v})')
    page.click("#saveBtn")
    first = page.evaluate("currentPlan.items[0].rx.label")
    assert first in page.text_content("#callCard")

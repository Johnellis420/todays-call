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


def history(page, scores, call="hyper", lifting=True):
    """Check-ins (and, if lifting, a volume session) for the days before TODAY, newest last."""
    page.evaluate(f"""(() => {{
      const sc = {scores!r}; const S = profile.split.map(d => d.name);
      sc.forEach((v, i) => {{ const d = shift('{TODAY}', -(sc.length - i) * 2);   // every other day, so no streaks
        logs[d] = {{date: d, sleepH: 7.5, sleepQ: 4, sore: 2, energy: 4, score: v, call: '{call}'}};
        if ({'true' if lifting else 'false'}) lifts[d] = {{split: S[i % S.length], entries: [{{id: 'h' + i, name: 'Barbell Bench Press', w: 135, r: 8, s: 3}}]}}; }});
      store(KEYS.logs, logs); store(KEYS.lifts, lifts); }})()""")


def call_for(page, sleep=None, q=4, sore=2, energy=4):
    return page.evaluate(f"""(() => {{ const f = blankForm('{TODAY}'); f.sleepH = {sleep if sleep is not None else 'personal(f.date).need'};
      f.sleepQ = {q}; f.sore = {sore}; f.energy = {energy}; return assess(f); }})()""")


def test_an_ordinary_good_morning_is_a_volume_day_once_it_knows_you(page):
    prep(page, days=7)
    history(page, [82, 84, 83, 81, 85, 83, 82, 84], lifting=False)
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
    history(page, [60, 62, 61, 63, 60, 62, 61, 63], lifting=False)
    page.evaluate(f"""(() => {{ const d = shift('{TODAY}', -2);
      lifts[d] = {{split: profile.split[profile.split.length-1].name, entries: [{{id: 'hv', name: 'Barbell Back Squat', w: 275, r: 5, s: 3}}]}};
      store(KEYS.lifts, lifts); }})()""")
    a = call_for(page, q=5, sore=1, energy=5)
    assert a["call"] == "hyper"
    assert any("heavy day" in w[0] and "max 1" in w[0] for w in a["why"])


def two_volume_sessions_of_todays_split(page):
    split = page.evaluate(f"plannedSplit('{TODAY}')")
    page.evaluate(f"""(() => {{ for (const [i, back] of [[1, 9], [2, 4]]) {{ const d = shift('{TODAY}', -back);
      lifts[d] = {{split: {split!r}, entries: [{{id: 'v' + i, name: 'Barbell Bench Press', w: 155, r: 10, s: 3}}]}}; }}
      store(KEYS.lifts, lifts);
      prefs.dayPlan = {{...(prefs.dayPlan || {{}}), ['{TODAY}']: {split!r}}}; store(KEYS.prefs, prefs); }})()""")
    return split


def test_due_for_heavy_after_two_volume_sessions(page):
    prep(page, days=7)
    history(page, [90, 92, 91, 93, 90, 92, 91, 93], lifting=False)   # usual is high, so the bar is out of reach
    split = two_volume_sessions_of_todays_split(page)
    a = call_for(page)                     # an ordinary morning
    assert a["call"] == "comp", (a["score"], a["bar"])
    assert any("Due" in w[0] for w in a["why"])


def test_due_still_needs_a_decent_morning(page):
    prep(page, days=7)
    two_volume_sessions_of_todays_split(page)
    a = call_for(page, q=2, sore=4, energy=2)
    assert a["call"] != "comp"


def test_heavy_logged_on_a_volume_day_counts_as_heavy(page):
    """Going against the call: what you did is what's logged, and the next same day builds volume."""
    prep(page, days=7)
    split = page.evaluate(f"plannedSplit('{TODAY}')")
    page.evaluate(f"""(() => {{ const d = shift('{TODAY}', -5);
      logs[d] = {{date: d, sleepH: 7, sleepQ: 3, sore: 2, energy: 3, score: 60, call: 'hyper'}};
      lifts[d] = {{split: {split!r}, entries: [{{id: 'a', name: 'Barbell Bench Press', w: 225, r: 4, s: 2}}]}};
      store(KEYS.logs, logs); store(KEYS.lifts, lifts);
      prefs.dayPlan = {{...(prefs.dayPlan || {{}}), ['{TODAY}']: {split!r}}}; store(KEYS.prefs, prefs); }})()""")
    assert page.evaluate(f"sessionKind(shift('{TODAY}', -5))") == "heavy"
    assert page.evaluate(f"dayType(shift('{TODAY}', -5))") == "heavy"
    a = call_for(page, q=5, sore=1, energy=5)
    assert a["call"] == "hyper" and any("was heavy" in w[0] for w in a["why"])


def test_you_can_override_how_a_day_counts(page):
    prep(page, days=7)
    page.evaluate(f"""(() => {{ const d = '{TODAY}'; lifts[d] = {{split: profile.split[0].name,
      entries: [{{id: 'a', name: 'Barbell Bench Press', w: 135, r: 10, s: 3}}]}}; store(KEYS.lifts, lifts); renderCall(); }})()""")
    assert page.evaluate(f"sessionKind('{TODAY}')") == "volume"
    page.click(f"#fbToday button:has-text('Heavy day')")
    assert page.evaluate(f"sessionKind('{TODAY}')") == "heavy"
    assert page.evaluate(f"JSON.parse(localStorage.getItem('tc.lifts'))['{TODAY}'].kind") == "heavy"
    page.evaluate("changeUnits('kg')")
    assert page.evaluate(f"lifts['{TODAY}'].kind") == "heavy", "survives a unit switch"
    page.click(f"#fbToday button:has-text('Volume day')")
    assert page.evaluate(f"lifts['{TODAY}'].kind") is None, "back to automatic"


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


def test_volume_day_with_one_heavy_set_stays_volume(page):
    """John: a volume day with one low-rep set on one lift was preset to Heavy. It should default to the day's call."""
    prep(page, days=7)
    page.evaluate(f"""(() => {{ const d = '{TODAY}';
      logs[d] = {{date: d, sleepH: 7, sleepQ: 4, sore: 2, energy: 4, score: 70, call: 'hyper'}};
      lifts[d] = {{split: profile.split[0].name, entries: [
        {{id: 'a', name: 'Chest Supported T Bar Row', w: 145, r: 9, s: 2}}, {{id: 'b', name: 'Chest Supported T Bar Row', w: 160, r: 6, s: 1}},
        {{id: 'c', name: 'Single Dumbbell Row', w: 85, r: 12, s: 3}}, {{id: 'd', name: 'Lat Pulldown', w: 140, r: 10, s: 3}},
        {{id: 'e', name: 'Single Arm Tricep Push Down', w: 17.5, r: 12, s: 3}}]}};
      store(KEYS.logs, logs); store(KEYS.lifts, lifts); renderCall(); }})()""")
    assert page.evaluate(f"sessionKind('{TODAY}')") == "volume"
    assert "Matches today's call" in page.inner_text("#fbToday")


def test_heavy_called_day_counts_heavy(page):
    prep(page, days=7)
    page.evaluate(f"""(() => {{ const d = '{TODAY}';
      logs[d] = {{date: d, sleepH: 8, sleepQ: 5, sore: 1, energy: 5, score: 90, call: 'comp'}};
      lifts[d] = {{split: profile.split[0].name, entries: [{{id: 'a', name: 'Barbell Bench Press', w: 225, r: 5, s: 1}},
        {{id: 'b', name: 'Incline DB Press', w: 70, r: 10, s: 3}}, {{id: 'c', name: 'Cable Fly', w: 30, r: 12, s: 3}}]}};
      store(KEYS.logs, logs); store(KEYS.lifts, lifts); }})()""")
    assert page.evaluate(f"sessionKind('{TODAY}')") == "heavy"


def test_a_week_with_nothing_heavy_brings_the_bar_down(page):
    """John, Dec 30: seven volume days in a row; scored 78 with the bar at 82."""
    prep(page, days=6)
    page.evaluate(f"""(() => {{ const S=profile.split.map(d=>d.name), sp=plannedSplit('{TODAY}'), other=S.find(x=>x!==sp);
      for(let i=1;i<=10;i++) if(i!==7) logs[shift('{TODAY}',-i)]={{date:shift('{TODAY}',-i),sleepH:7.5,sleepQ:4,sore:2,energy:4,score:92,call:'hyper'}};
      [2,3,5,6,8].forEach(i=>lifts[shift('{TODAY}',-i)]={{split:other,entries:[{{id:'v'+i,name:'Barbell Bench Press',w:135,r:10,s:3}}]}});
      prefs.dayPlan={{'{TODAY}':sp}}; lifts[shift('{TODAY}',-6)].split=sp; window.SP=sp;
      store(KEYS.logs,logs); store(KEYS.lifts,lifts); store(KEYS.prefs,prefs); }})()""")
    a = call_for(page)
    assert a["score"] < a["bar"] and a["call"] == "comp", (a["score"], a["bar"], a["why"])
    assert any("No heavy day" in w[0] for w in a["why"])
    assert call_for(page, sore=4)["call"] != "comp"                      # too sore
    assert call_for(page, sleep=5, q=2, energy=2)["call"] != "comp"     # rough morning
    # something heavy this week: back to the normal bar
    page.evaluate(f"lifts[shift('{TODAY}',-3)].entries[0].r=4; store(KEYS.lifts,lifts)")
    assert call_for(page)["call"] == "hyper"
    # the last day of this split was heavy: never two in a row
    page.evaluate(f"lifts[shift('{TODAY}',-3)].entries[0].r=10; lifts[shift('{TODAY}',-8)].split=SP; lifts[shift('{TODAY}',-6)].split=lifts[shift('{TODAY}',-5)].split; lifts[shift('{TODAY}',-8)].entries[0].r=4; store(KEYS.lifts,lifts)")
    assert call_for(page)["call"] == "hyper"

"""Tester: home dumbbells max out at 25 lb. Plans stick to the weights you own and add reps past your heaviest."""
from conftest import finish_setup


def test_parse_weights(page):
    finish_setup(page)
    assert page.evaluate("parseWeights('5, 10, 15, 20, 25')") == [5, 10, 15, 20, 25]
    assert page.evaluate("parseWeights('5-25')") == [5, 10, 15, 20, 25]
    assert page.evaluate("parseWeights('up to 20 lb')") == [5, 10, 15, 20]
    assert page.evaluate("parseWeights('8 12 16')") == [8, 12, 16]


def plan_item(page, name, w, r):
    page.evaluate(f"""(()=>{{ const t=localDate(new Date()); profile.split=[{{name:'Upper',type:'Upper'}},{{name:'Lower',type:'Lower'}}];
      lifts[shift(t,-4)]={{split:'Upper', entries:[{{id:'a',name:'{name}',w:{w},r:{r},s:3}}]}}; store(KEYS.lifts,lifts); store(KEYS.profile,profile); }})()""")
    return page.evaluate(f"""(()=>{{ const it=buildPlan(localDate(new Date()),'Upper','hyper').items.find(i=>i.name==='{name}');
      return {{w:it.w, reps:it.rx.reps, txt:it.txt.replace(/<[^>]+>/g,' ')}}; }})()""")


def test_past_your_heaviest_dumbbell_adds_reps(page):
    finish_setup(page)
    page.evaluate("profile.weights={dumbbell:[5,10,15,20,25]}; store(KEYS.profile,profile)")
    it = plan_item(page, "DB Bench Press", 25, 15)      # double progression wants 30 lb
    assert it["w"] == 25 and it["reps"] > 10, it
    assert "top out at 25" in it["txt"] and "Go up to" not in it["txt"], it


def test_rounds_to_weights_you_own(page):
    finish_setup(page)
    page.evaluate("profile.weights={dumbbell:[10,20,30]}; store(KEYS.profile,profile)")
    it = plan_item(page, "DB Bench Press", 25, 15)      # wants 30 → owns 30, fine; check a 22.5 case too
    assert it["w"] in (20, 30), it
    page.evaluate("profile.weights={dumbbell:[10,20]}; store(KEYS.profile,profile)")
    it = plan_item(page, "DB Lateral Raise", 15, 12)    # wants 15x13 → 10 lb with more reps
    assert it["w"] == 10 and it["reps"] > 13, it


def test_no_weights_means_no_change(page):
    finish_setup(page)
    it = plan_item(page, "DB Bench Press", 25, 15)
    assert it["w"] == 27.5, it


def test_weights_are_asked_in_settings_and_kept(page):
    finish_setup(page)
    page.evaluate("showView('settings')")
    page.fill("#stW_dumbbell", "5-25")
    page.dispatch_event("#stW_dumbbell", "change")
    assert page.evaluate("JSON.parse(localStorage.getItem('tc.profile')).weights.dumbbell") == [5, 10, 15, 20, 25]


def test_at_your_heaviest_it_keeps_adding_a_rep_then_tempo(page):
    finish_setup(page)
    page.evaluate("profile.weights={dumbbell:[5,10,15,20,25]}; store(KEYS.profile,profile)")
    assert plan_item(page, "DB Bench Press", 25, 15)["reps"] == 16
    it = plan_item(page, "DB Lateral Raise", 25, 20)
    assert it["reps"] == 20 and "lower for 3 seconds" in it["txt"], it

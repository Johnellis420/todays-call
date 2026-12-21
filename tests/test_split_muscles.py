"""John: 'On the split it shouldn't say chest/biceps… click singular ones and add them to the day, so my chest/bicep day should read chest biceps shoulders.'"""
from conftest import finish_setup

SEED = """(()=>{ const t=localDate(new Date());
  profile.split=[{name:'Chest / Biceps',type:'Chest / Biceps'},{name:'Back / Triceps',type:'Back / Triceps'}]; store(KEYS.profile,profile);
  lifts[shift(t,-3)]={split:'Chest / Biceps', entries:[{id:'a',name:'Barbell Bench Press',w:185,r:8,s:3},{id:'b',name:'Barbell Curl',w:80,r:10,s:3}]};
  logs[shift(t,-3)]={date:shift(t,-3), sleepH:7, sleepQ:4, sore:2, energy:4, score:80, call:'hyper', split:'Chest / Biceps'};
  feedback[shift(t,-3)]={split:'Chest / Biceps', feel:'right'};
  prefs.dayPlan={[shift(t,1)]:'Chest / Biceps'};
  store(KEYS.lifts,lifts); store(KEYS.logs,logs); store(KEYS.feedback,feedback); store(KEYS.prefs,prefs); })()"""


def open_editor(page):
    page.evaluate("draft=null; showView('settings'); renderSettings()")
    page.wait_for_selector("#stSplit .dmus")


def test_tap_muscles_to_build_a_day_and_history_follows(page):
    finish_setup(page)
    page.evaluate(SEED)
    open_editor(page)
    assert page.locator("#stSplit select").count() == 0                       # no combined day-type list
    day1 = page.locator("#stSplit .sd").nth(0)
    assert day1.locator("button.on").all_inner_texts() == ["Chest", "Biceps"]
    day1.locator("[data-m='shoulders']").click()
    assert page.locator("#stSplit .sd").nth(0).locator(".dn").input_value() == "Chest / Biceps / Shoulders"
    page.click("button:has-text('Save split')")
    sp = page.evaluate("profile.split[0]")
    assert sp["name"] == "Chest / Biceps / Shoulders" and sp["mus"] == ["chest", "biceps", "shoulders"]
    # history, check-ins, feedback and planned days moved with the name
    assert page.evaluate("Object.values(lifts).every(x=>x.split!=='Chest / Biceps') && Object.values(lifts).some(x=>x.split==='Chest / Biceps / Shoulders')")
    assert page.evaluate("Object.values(logs).some(x=>x.split==='Chest / Biceps / Shoulders') && Object.values(feedback).some(x=>x.split==='Chest / Biceps / Shoulders')")
    assert page.evaluate("Object.values(prefs.dayPlan)") == ["Chest / Biceps / Shoulders"]
    # the plan still follows what was done, and the day now covers shoulders
    assert page.evaluate("buildPlan(localDate(new Date()),'Chest / Biceps / Shoulders','hyper').items.map(i=>i.name).includes('Barbell Bench Press')")
    assert page.evaluate("dayMus('Chest / Biceps / Shoulders').has('shoulders')")


def test_custom_name_stays_and_new_day_gets_a_template(page):
    finish_setup(page)
    page.evaluate(SEED)
    open_editor(page)
    page.locator("#stSplit .sd").nth(1).locator(".dn").fill("Pull day")
    page.locator("#stSplit .sd").nth(1).locator(".dn").dispatch_event("change")
    page.locator("#stSplit .sd").nth(1).locator("[data-m='biceps']").click()
    assert page.locator("#stSplit .sd").nth(1).locator(".dn").input_value() == "Pull day"
    page.click("#stAddBtn")
    page.locator("#stSplit .sd").nth(2).locator("[data-m='chest']").click()
    page.locator("#stSplit .sd").nth(2).locator("[data-m='back']").click()   # leaves Quads
    assert page.locator("#stSplit .sd").nth(2).locator(".dn").input_value() == "Quads"
    page.locator("#stSplit .sd").nth(2).locator("[data-m='hams']").click()
    page.click("button:has-text('Save split')")
    assert page.evaluate("profile.split.map(d=>d.name)") == ["Chest / Biceps", "Pull day", "Quads / Hamstrings"]
    t = page.evaluate("tmplFor('Quads / Hamstrings','hyper')")
    assert len(t) >= 4 and page.evaluate("(l=>l.some(n=>primaryMus(n)[0]==='hams') && l.some(n=>primaryMus(n)[0]==='quads'))(tmplFor('Quads / Hamstrings','hyper'))")
    assert page.evaluate("[typeForMus(['cardio']), typeForMus(['cardio','abs']), typeForMus(['abs'])]") == ["Cardio", "Cardio / Abs", "Abs"]

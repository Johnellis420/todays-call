"""John: 'whenever it says 385 [on the leg press] I have to do the math all over again'."""
from conftest import finish_setup

SEED = """(()=>{ const t=localDate(new Date()); profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}]; store(KEYS.profile,profile);
  lifts[shift(t,-4)]={split:'Lower', entries:[{id:'a',name:'Leg Press',w:385,r:12,s:3},{id:'b',name:'Barbell Back Squat',w:225,r:12,s:3}]}; store(KEYS.lifts,lifts); })()"""


def txt(page, name):
    return page.evaluate(f"buildPlan(localDate(new Date()),'Lower','hyper').items.find(i=>i.name==='{name}').txt.replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ')")


def test_plan_shows_plates_per_side_for_leg_press_and_barbell(page):
    finish_setup(page)
    page.evaluate(SEED)
    assert "Load: 4×45 + 10 + 2.5 per side (plates only)" in txt(page, "Leg Press")
    assert "per side on a 45 lb bar" in txt(page, "Barbell Back Squat")       # 225 → 2×45 per side


def test_sled_weight_counts_once_set(page):
    finish_setup(page)
    page.evaluate(SEED + "; profile.plateEx={'leg press':{base:100}}; store(KEYS.profile,profile)")
    assert "+ 100 lb sled" in txt(page, "Leg Press")


def test_lifts_plate_counter_for_leg_press_and_notes(page):
    finish_setup(page)
    page.evaluate(SEED)
    page.evaluate("showView('lifts'); pickEx('Leg Press')")
    assert "HOW MUCH IS LOADED?" in page.inner_text("#plateBox").upper()
    page.click("#plateBox [aria-label='One more 45']")
    assert page.input_value("#wIn") == "475"          # 385 → 4×45+10+2.5, +1×45 a side = 475
    page.click("text=Add a note for this exercise")
    page.fill("#exNoteIn", "seat 5, feet high")
    page.click("#lastTime button:has-text('Save')")
    assert page.evaluate("profile.exNotes['leg press']") == "seat 5, feet high"
    assert "📝 seat 5, feet high" in txt(page, "Leg Press")


def test_turn_off_for_a_pin_machine(page):
    finish_setup(page)
    page.evaluate("showView('lifts'); pickEx('Leg Press')")
    page.click("text=Turn off the plate counter")
    assert page.evaluate("barKind('Leg Press')") is None

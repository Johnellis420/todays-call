"""Log review #4: a workout cut short (Dec 24: 4 exercises, no curls; Dec 20: 1 set of calves) became the next plan."""
from conftest import finish_setup

SEED = """(()=>{ const t=localDate(new Date()); let n=0; const e=(name,w,r,s)=>({id:'x'+n++,name,w,r,s});
  profile.split=[{name:'Chest / Biceps',type:'Chest / Biceps'},{name:'Quads',type:'Quads'}]; store(KEYS.profile,profile);
  lifts[shift(t,-14)]={split:'Chest / Biceps',entries:[e('Barbell Bench Press',185,8,3),e('Seated Dumbbell Curl',30,10,3)]};
  lifts[shift(t,-9)]={split:'Quads',entries:[e('Leg Press',390,13,3),e('Barbell Calf Raise',275,13,3)]};
  lifts[shift(t,-7)]={split:'Chest / Biceps',entries:[e('Barbell Bench Press',190,8,3),e('Seated Dumbbell Curl',30,10,3)]};
  lifts[shift(t,-4)]={split:'Quads',entries:[e('Leg Press',390,13,3),e('Barbell Calf Raise',275,11,1)]};
  lifts[shift(t,-2)]={split:'Chest / Biceps',entries:[e('Barbell Bench Press',195,10,3)]};
  store(KEYS.lifts,lifts); })()"""
CHEST = "buildPlan(localDate(new Date()),'Chest / Biceps','hyper').items.map(i=>[i.name,i.txt])"
CALF = "buildPlan(localDate(new Date()),'Quads','hyper').items.find(i=>/calf/i.test(i.name)).rx.sets"


def test_missed_biceps_come_back(page):
    finish_setup(page)
    page.evaluate(SEED)
    items = page.evaluate(CHEST)
    curl = [t for n, t in items if "Curl" in n]
    assert len(curl) == 1 and "last time ended without any" in curl[0]
    # dropped twice in a row: you meant it
    page.evaluate("(()=>{ const d=shift(localDate(new Date()),-7); lifts[d].entries.pop(); store(KEYS.lifts,lifts); })()")
    assert "last time ended" not in "".join(t for _, t in page.evaluate(CHEST))
    # ...unless you tapped that muscle for the day
    page.evaluate("profile.split[0].mus=['chest','biceps']; store(KEYS.profile,profile)")
    assert "last time ended" in "".join(t for _, t in page.evaluate(CHEST))


def test_one_short_set_count_isnt_the_new_normal(page):
    finish_setup(page)
    page.evaluate(SEED)
    assert page.evaluate(CALF) == 3
    page.evaluate("feedback[shift(localDate(new Date()),-4)]={split:'Quads',vol:'less'}")
    assert page.evaluate("typicalSets('Barbell Calf Raise', localDate(new Date()), 'Quads')") == 1
    page.evaluate("delete feedback[shift(localDate(new Date()),-4)]; lifts[shift(localDate(new Date()),-9)].entries[1].s=1")
    assert page.evaluate(CALF) == 1

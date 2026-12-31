"""John, Dec 31: 'Why would close grip bench ever be a main lift on a heavy day? It's for accessory muscles.'"""
from conftest import finish_setup

SETUP = """(sp)=>{ const t=localDate(new Date()); let n=0; const e=(name,w,r)=>({id:'m'+n++,name,w,r,s:3});
  profile.split=[{name:'Back / Triceps',type:'Back / Triceps'},{name:'Chest / Biceps',type:'Chest / Biceps'},{name:'Upper',type:'Upper'}]; profile.bw=235; store(KEYS.profile,profile);
  lifts[shift(t,-5)]={split:'Back / Triceps',entries:[e('Assisted Pull-up Machine',30,8),e('Close Grip Bench',195,8),e('Chest Supported T Bar Row',150,8),e('Single Arm Tricep Push Down',22.5,14)]};
  lifts[shift(t,-4)]={split:'Chest / Biceps',entries:[e('Barbell Overhead Press',250,5),e('Barbell Bench Press',195,10),e('Barbell Curl',70,10)]};
  lifts[shift(t,-3)]={split:'Upper',entries:[e('Close-Grip Bench Press',195,8),e('Incline Barbell Bench Press',185,8),e('Barbell Row',165,8)]};
  store(KEYS.lifts,lifts); }"""


def top(page, split):
    return page.evaluate("sp=>buildPlan(localDate(new Date()),sp,'comp').items.filter(i=>i.rx.kind==='top').map(i=>i.name)", split)


def test_the_days_main_muscle_gets_the_top_set(page):
    finish_setup(page)
    page.evaluate(SETUP)
    # a back day gets two: lats and upper back. Not close grip.
    # The assisted machine still leads for lats, but as 6–8s: a top set of 5 needs a loaded lift.
    assert top(page, "Back / Triceps") == ["Chest Supported T Bar Row"]
    lat = page.evaluate("buildPlan(localDate(new Date()),'Back / Triceps','comp').items.find(i=>i.name==='Assisted Pull-up Machine').txt")
    assert "6–8" in lat and "Top set" not in lat
    assert top(page, "Chest / Biceps") == ["Barbell Bench Press"]           # not the overhead press
    assert top(page, "Upper") == ["Incline Barbell Bench Press"]            # never close grip


def test_every_day_type_leads_with_a_big_lift(page):
    finish_setup(page)
    bad = page.evaluate("""Object.keys(DAYTYPES).filter(t=>!DAYTYPES[t].cardio && !DAYTYPES[t].light && !/^Arms|arms/i.test(t)).filter(t=>{
      profile.split=[{name:t,type:t}]; const l=planList(t,'comp',localDate(new Date())).names[0]; return ARMS.includes(primaryMus(l)[0]); })""")
    assert bad == []
    # an arm day still gets a main lift
    page.evaluate("profile.split=[{name:'Arms',type:'Full Body',mus:['biceps','triceps']}]")
    page.evaluate("lifts[shift(localDate(new Date()),-3)]={split:'Arms',entries:[{id:'a',name:'Close Grip Bench',w:185,r:8,s:3},{id:'b',name:'Barbell Curl',w:80,r:10,s:3}]}")
    assert top(page, "Arms") == ["Close Grip Bench"]


def test_back_day_has_a_heavy_lift_for_lats_and_upper_back(page):
    """John, Dec 31: 'There should be a main heavy lift for lats and upper back.'"""
    finish_setup(page)
    page.evaluate(SETUP)
    # he's done real pulldowns on this day before: that beats the assisted machine for the heavy set
    page.evaluate("lifts[shift(localDate(new Date()),-12)]={split:'Back / Triceps',entries:[{id:'lp',name:'Lat Pulldown',w:235,r:5,s:3}]}; store(KEYS.lifts,lifts)")
    assert top(page, "Back / Triceps") == ["Lat Pulldown", "Chest Supported T Bar Row"]
    txt = page.evaluate("buildPlan(localDate(new Date()),'Back / Triceps','comp').items.map(i=>i.txt).join(' ')")
    assert "heavy lift for lats" in txt and "heavy lift for upper back" in txt
    names = page.evaluate("buildPlan(localDate(new Date()),'Back / Triceps','comp').items.map(i=>i.name)")
    assert len(names) == len(set(names)) and "Single Arm Tricep Push Down" in names
    # brand-new user, starter plan
    page.evaluate("lifts={}; store(KEYS.lifts,lifts)")
    parts = page.evaluate("planList('Back / Triceps','comp',localDate(new Date())).leads.map(backPart)")
    assert sorted(parts) == ["lats", "upper"]

"""Gap fill: a split day adds exercises for muscles it trains that have been left out this week."""
from conftest import finish_setup

# A quads-only Lower routine logged over the last two weeks: hamstrings and glutes never get direct work.
SEED = """(()=>{
  const t=localDate(new Date());
  profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}]; store(KEYS.profile,profile);
  const L=(d,sp,ex)=>{ lifts[shift(t,-d)]={split:sp, entries:ex.map((n,i)=>({id:sp+d+i, name:n, w:100, r:10, s:3}))}; };
  for(const d of [13,9,5]) L(d,'Lower',['Leg Press','Leg Extension','Hack Squat','Calf Raise']);
  for(const d of [11,7,3]) L(d,'Upper',['Barbell Bench Press','Lat Pulldown','DB Row','DB Lateral Raise','Rear Delt Fly','Barbell Curl','Tricep Pushdown']);
  store(KEYS.lifts,lifts);
})()"""


def plan(page, call):
    return page.evaluate(f"""(()=>{{ const p=buildPlan(localDate(new Date()),'Lower','{call}');
      return {{names:p.items.map(i=>i.name), gaps:p.gaps.map(g=>g.mus+':'+g.name), txt:p.items.map(i=>i.txt).join(' ')}}; }})()""")


def test_lower_day_adds_left_out_hams_and_glutes(page):
    finish_setup(page)
    page.evaluate(SEED)
    p = plan(page, "hyper")
    mus = sorted(g.split(":")[0] for g in p["gaps"])
    assert mus == ["glutes", "hams"], p
    assert "Leg Press" in p["names"]                       # your routine stays
    assert "Added to fill a gap" in p["txt"]


def test_heavy_day_adds_at_most_one(page):
    finish_setup(page)
    page.evaluate(SEED)
    assert len(plan(page, "comp")["gaps"]) == 1


def test_nothing_added_when_the_muscle_is_already_planned(page):
    finish_setup(page)
    page.evaluate(SEED)
    page.evaluate("""(()=>{ const t=localDate(new Date()); lifts[shift(t,-5)].entries.push({id:'h',name:'Seated Leg Curl',w:80,r:12,s:3},{id:'g',name:'Barbell Hip Thrust',w:135,r:10,s:3}); store(KEYS.lifts,lifts); })()""")
    p = plan(page, "hyper")
    mus = {g.split(":")[0] for g in p["gaps"]}
    assert not mus & {"hams", "glutes"}, p          # planned already; only the inner/outer hip may still be added


def test_not_in_the_first_week(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}];
      lifts[shift(t,-2)]={split:'Lower',entries:[{id:'a',name:'Leg Press',w:200,r:10,s:3}]}; store(KEYS.lifts,lifts); })()""")
    assert plan(page, "hyper")["gaps"] == []


def test_adductors_from_squats_and_from_the_routine(page):
    """John: 'we need to add adductors to the muscles as well'. His Lower routine has an adductor machine he never logged."""
    finish_setup(page)
    assert page.evaluate("[musclesOf('Front Squat').adductors, musclesOf('DB Walking Lunge').adductors, musclesOf('Leg Press').adductors||0]") == [0.5, 0.5, 0]
    page.evaluate(SEED)
    page.evaluate("profile.split=profile.split.map(d=>d.name==='Lower'?{...d, ex:['Leg Press','Leg Extension','Adductor Machine','Calf Raise']}:d); store(KEYS.profile,profile)")
    # hams and glutes are covered (as on John's Lower day), so the open slot goes to the adductors
    page.evaluate("Object.values(lifts).forEach(x=>{ if(x.split==='Lower') x.entries.push({id:'r'+Math.random(), name:'Barbell Romanian Deadlift', w:135, r:10, s:3},{id:'h'+Math.random(), name:'Barbell Hip Thrust', w:185, r:10, s:3}); }); store(KEYS.lifts,lifts)")
    mus = [g.split(":")[0] for g in plan(page, "hyper")["gaps"]]
    assert "adductors" in mus


def test_abductors_are_their_own_muscle(page):
    """John: 'we need to do abductors too'."""
    finish_setup(page)
    got = page.evaluate("['Hip Abduction Machine','Band Hip Abduction','Clamshells','Fire Hydrants','Lateral Band Walks','Barbell Hip Thrust'].map(n=>Object.keys(musclesOf(n)).find(k=>musclesOf(n)[k]>=1))")
    assert got == ["abductors"] * 5 + ["glutes"]
    assert page.evaluate("musclesOf('Hip Abduction Machine').glutes") == 0.5
    assert page.evaluate("MUSCLES.some(m=>m[0]==='abductors') && dayMus('Lower').has('abductors') && !dayMus('Upper').has('abductors')")
    page.evaluate(SEED)
    page.evaluate("Object.values(lifts).forEach(x=>{ if(x.split==='Lower') x.entries.push({id:'r'+Math.random(), name:'Barbell Romanian Deadlift', w:135, r:10, s:3},{id:'h'+Math.random(), name:'Barbell Hip Thrust', w:185, r:10, s:3},{id:'a'+Math.random(), name:'Adductor Machine', w:100, r:12, s:3}); }); store(KEYS.lifts,lifts)")
    assert "abductors" in [g.split(":")[0] for g in plan(page, "hyper")["gaps"]]

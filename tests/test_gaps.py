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
    assert p["gaps"] == [], p


def test_not_in_the_first_week(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}];
      lifts[shift(t,-2)]={split:'Lower',entries:[{id:'a',name:'Leg Press',w:200,r:10,s:3}]}; store(KEYS.lifts,lifts); })()""")
    assert plan(page, "hyper")["gaps"] == []

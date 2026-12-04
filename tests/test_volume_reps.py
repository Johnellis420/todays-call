"""Volume days stay in volume rep ranges, even when your last session of the lift was heavy."""
from conftest import finish_setup

SEED = """(()=>{
  const t=localDate(new Date());
  profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}]; store(KEYS.profile,profile);
  const L=(d,ex)=>{ lifts[shift(t,-d)]={split:'Lower', entries:ex.map(([n,w,r],i)=>({id:'x'+d+i, name:n, w, r, s:3}))}; };
  %s
  store(KEYS.lifts,lifts);
})()"""


def item(page, name):
    return page.evaluate(f"""(()=>{{ const it=buildPlan(localDate(new Date()),'Lower','hyper').items.find(i=>i.name==='{name}');
      return {{w:it.w, reps:it.rx.reps, txt:it.txt.replace(/<[^>]+>/g,' ')}}; }})()""")


def test_heavy_last_time_becomes_lighter_for_more_reps(page):
    finish_setup(page)
    page.evaluate(SEED % "L(3,[['Leg Press',410,6],['Calf Raise',145,6],['Hanging Leg Raises',0,3]]);")
    lp = item(page, "Leg Press")
    assert lp["reps"] >= 9 and lp["w"] < 410, lp        # ~345 x 11, not 410 x 7
    assert "Last time was heavy (410×6)" in lp["txt"]
    calf = item(page, "Calf Raise")
    assert calf["reps"] >= 9 and calf["w"] < 145, calf
    # bodyweight moves just keep building reps
    assert "aim for 4" in item(page, "Hanging Leg Raises")["txt"]


def test_progresses_from_the_last_volume_session(page):
    finish_setup(page)
    page.evaluate(SEED % "L(10,[['Leg Press',340,11]]); L(3,[['Leg Press',410,6]]);")
    lp = item(page, "Leg Press")
    assert lp["w"] == 340 and lp["reps"] == 12, lp      # double progression from 340 x 11
    assert "from your last volume day" in lp["txt"]


def test_normal_double_progression_unchanged(page):
    finish_setup(page)
    page.evaluate(SEED % "L(3,[['Leg Press',340,11]]);")
    lp = item(page, "Leg Press")
    assert lp["w"] == 340 and lp["reps"] == 12, lp

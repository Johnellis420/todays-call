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


def test_lighter_than_the_heavy_set_even_with_a_stronger_older_session(page):
    """John's T-bar row: last time 160x7, 170x5, 160x6. An older session with a bigger estimate must not push it up."""
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date());
      profile.split=[{name:'Upper',type:'Upper'},{name:'Lower',type:'Lower'}]; store(KEYS.profile,profile);
      lifts[shift(t,-20)]={split:'Upper', entries:[{id:'o1',name:'Chest Supported T Bar Row',w:230,r:6,s:3}]};
      lifts[shift(t,-6)]={split:'Upper', entries:[{id:'a',name:'Chest Supported T Bar Row',w:160,r:7,s:1},{id:'b',name:'Chest Supported T Bar Row',w:170,r:5,s:1},{id:'c',name:'Chest Supported T Bar Row',w:160,r:6,s:1}]};
      store(KEYS.lifts,lifts); })()""")
    it = page.evaluate("""(()=>{ const it=buildPlan(localDate(new Date()),'Upper','hyper').items.find(i=>i.name==='Chest Supported T Bar Row');
      return {w:it.w, txt:it.txt.replace(/<[^>]+>/g,' ')}; })()""")
    assert it["w"] <= 155, it          # about 145 for 8-10, never above the 170 heavy set
    assert "Last time was heavy (170×5)" in it["txt"]


def test_one_heavy_single_doesnt_hide_the_volume_sets(page):
    """John, Dec 7: Close Grip Bench 205x1, then 155x12 x2. The next volume day builds from 155x12, not an old 195x8."""
    finish_setup(page)
    page.evaluate(SEED % """L(9,[['Close Grip Bench',195,8]]);
      lifts[shift(localDate(new Date()),-3)]={split:'Lower', entries:[{id:'s1',name:'Close Grip Bench',w:205,r:1,s:1},{id:'s2',name:'Close Grip Bench',w:155,r:12,s:2}]};""")
    it = item(page, "Close Grip Bench")
    assert it["w"] == 155 and it["reps"] == 13, it
    assert "from your last volume day" not in it["txt"]


def test_volume_days_never_aim_under_ten_reps(page):
    """John, Dec 31: 'Why is it that some of the volume days have 6-8, shouldn't it be more reps and less weight?'
    A heavy day's 170×8 was setting the next volume day at 170×9, which faded to 6-7."""
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); let n=0; const e=(name,w,r)=>({id:'q'+n++,name,w,r,s:3});
      profile.split=[{name:'Upper',type:'Upper'}]; profile.bw=235; store(KEYS.profile,profile);
      lifts[shift(t,-9)]={split:'Upper',entries:[e('Close-Grip Bench Press',155,13),e('Barbell Row',135,15),e('Assisted Pull-up Machine',90,12)]};
      lifts[shift(t,-3)]={split:'Upper',entries:[e('Close-Grip Bench Press',170,8),e('Barbell Row',135,15),e('Hack Squat',140,8),{id:'warm',name:'Hack Squat',w:90,r:12,s:1},e('Assisted Pull-up Machine',80,8)]};
      store(KEYS.lifts,lifts); })()""")
    got = page.evaluate("Object.fromEntries(buildPlan(localDate(new Date()),'Upper','hyper').items.map(i=>[i.name,[i.w,i.rx.reps,i.txt]]))")
    assert got["Close-Grip Bench Press"][1] == 14 and got["Close-Grip Bench Press"][0] <= 160   # from 155×13, not 170×8
    assert 110 <= got["Hack Squat"][0] < 130 and got["Hack Squat"][1] >= 10                              # only ever done for 8: lighter
    assert got["Barbell Row"][1] == 11                                                            # 15 reps → up in weight, back to 11
    assert all(v[1] >= 10 for v in got.values() if v[0]), {k: v[:2] for k, v in got.items()}
    assert page.evaluate("[0,1,2,3,4].every(i=>rxFor('hyper',i,3,'x').reps>=10)")

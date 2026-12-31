"""John, Dec 31: 'Why would stretch move have heavy sets like this? ... I need you to have someone qc all this stuff.'
Rules from the strength-coach review: which lifts may go heavy, and plans that match the gear you have."""
from conftest import finish_setup

NEVER_TOP = ["Cable Lat Pulldown (stretch)", "Straight-Arm Pulldown", "Straight Arm Pulldown", "Band Lat Pulldown", "Band Overhead Press",
             "DB Bulgarian Split Squat", "Sissy Squat", "DB Shrug", "Face Pull", "Barbell Curl", "EZ-Bar Skull Crusher", "Seated Leg Curl",
             "Kettlebell Swing", "Calf Raise", "Adductor Machine", "Hip Abduction Machine", "Cable Crunch", "Goblet Squat", "KB Deadlift",
             "Turkish Get-up", "Bicep Pulldowns", "Single Leg Press", "Upright Row", "Push Ups", "Glute Bridge", "Some New Machine"]
SIX_TO_EIGHT = ["Barbell Romanian Deadlift", "DB Bench Press", "Incline DB Press", "Seated Db Shoulder Press", "Single Dumbbell Row",
                "Assisted Pull-up Machine", "Close Grip Bench", "JM Press", "DB Deadlift"]
TOP_OK = ["Barbell Bench Press", "Incline Bench Press", "Machine Incline Chest Press", "Barbell Overhead Press", "OHP", "Lat Pulldown",
          "Diverging Lat Pulldown", "Weighted Pull-up", "Barbell Row", "Chest Supported T Bar Rows", "Close Grip Seated Cable Row",
          "Barbell Back Squat", "Front Squat", "Hack Squat", "Leg Press", "Smith Machine Quad Focused Squat", "Barbell Deadlift",
          "Trap Bar Deadlift", "Rack Pull", "Barbell Hip Thrust", "Hip Thrust Machine"]


def test_which_lifts_can_go_heavy(page):
    finish_setup(page)
    fit = lambda names: page.evaluate("ns=>ns.map(heavyFit)", names)
    assert all(f < 3 for f in fit(NEVER_TOP)), dict(zip(NEVER_TOP, fit(NEVER_TOP)))
    assert fit(SIX_TO_EIGHT) == [2] * len(SIX_TO_EIGHT), dict(zip(SIX_TO_EIGHT, fit(SIX_TO_EIGHT)))
    assert fit(TOP_OK) == [3] * len(TOP_OK), dict(zip(TOP_OK, fit(TOP_OK)))


def test_stretch_pulldown_is_never_the_heavy_lat_lift(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); let n=0; const e=(name,w,r)=>({id:'q'+n++,name,w,r,s:3}); profile.split=[{name:'Back / Triceps',type:'Back / Triceps'}];
      lifts={[shift(t,-4)]:{split:'Back / Triceps',entries:[e('Chest Supported T Bar Row',135,11),e('Close Grip Bench',170,8),e('Cable Lat Pulldown (stretch)',65,13)]}}; })()""")
    items = page.evaluate("buildPlan(localDate(new Date()),'Back / Triceps','comp').items.map(i=>[i.name,i.rx.kind||'',i.rx.label||''])")
    d = {n: (k, l) for n, k, l in items}
    assert d["Lat Pulldown"][0] == "top"
    assert d["Cable Lat Pulldown (stretch)"][0] == "" and d["Cable Lat Pulldown (stretch)"][1].endswith("× 10–15")


def test_no_top_set_anywhere_for_an_unsuitable_lift(page):
    finish_setup(page)
    bad = page.evaluate("""(()=>{ const t=localDate(new Date()), out=[]; Object.keys(EX).forEach(n=>{ const m=primaryMus(n)[0]; if(!m) return;
      profile.split=[{name:'Day',type:typeForMus([m]),mus:[m]}]; lifts={[shift(t,-4)]:{split:'Day',entries:[{id:'x',name:n,w:50,r:11,s:3}]}};
      buildPlan(t,'Day','comp').items.forEach(i=>{ if(/Top set/.test(i.txt) && heavyFit(i.name)<3 && !/^close-grip bench/i.test(i.name)) out.push(n+' -> '+i.name); }); }); return out; })()""")
    assert bad == []


def test_heavy_upper_day_keeps_its_back_work(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); let n=0; const e=(name,w,r)=>({id:'u'+n++,name,w,r,s:3}); profile.split=[{name:'Upper',type:'Upper'}];
      lifts={[shift(t,-4)]:{split:'Upper',entries:[e('Incline DB Press',80,9),e('Close-Grip Bench Press',170,8),e('Machine Incline Chest Press',300,8),e('Cable Lateral Raise',15,12),e('Chest Supported T Bar Rows',150,8),e('Lat Pulldown',210,8)]}}; })()""")
    names = page.evaluate("buildPlan(localDate(new Date()),'Upper','comp').items.map(i=>i.name)")
    assert names[0] == "Machine Incline Chest Press"
    assert "Chest Supported T Bar Rows" in names and "Lat Pulldown" in names
    assert "Close-Grip Bench Press" not in names


def test_starter_plans_match_your_gear_with_no_repeats(page):
    finish_setup(page)
    bad = page.evaluate("""(()=>{ const out=[], t=localDate(new Date()); lifts={};
      [['dumbbell','bench'],[],['bands'],['kettlebell']].forEach(eq=>{ profile.equip={}; ['barbell','dumbbell','bench','cable','machine','bar','bands','kettlebell'].forEach(k=>profile.equip[k]=eq.includes(k));
        Object.keys(DAYTYPES).forEach(d=>['comp','hyper'].forEach(c=>{ profile.split=[{name:d,type:d}]; const ns=buildPlan(t,d,c).items.map(i=>i.name);
          if(new Set(ns).size!==ns.length) out.push('repeat '+eq+' '+d+': '+ns); ns.filter(n=>!hasEq(n)).forEach(n=>out.push(eq+' '+d+': '+n)); })); }); return out; })()""")
    assert bad == []


def test_holds_are_timed_and_new_top_sets_explain_themselves(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); profile.split=[{name:'Abs',type:'Abs'},{name:'Push',type:'Push'}];
      lifts={[shift(t,-4)]:{split:'Abs',entries:[{id:'p',name:'Plank',w:0,r:45,s:3}]}}; })()""")
    for call in ("comp", "hyper"):
        txt = page.evaluate("c=>buildPlan(localDate(new Date()),'Abs',c).items.find(i=>i.name==='Plank').txt", call)
        assert "sec" in txt and "Last time: 45 sec" in txt and "add weight" not in txt
    txt = page.evaluate("buildPlan(localDate(new Date()),'Push','comp').items[0].txt")
    assert "Warm up first" in txt and "take off 10–15%" in txt


def test_common_spellings_get_the_right_muscle(page):
    finish_setup(page)
    got = page.evaluate("""['Pull Ups','Chin Ups','Push Ups','Pushups','Step Up','Sit Up','Band Pull Apart','Cable Pull Through','Iso-Lateral High Row','Lateral Lunge','Tate Press','Straight Arm Pushdown','Behind The Neck Press','Bicep Pulldowns','DB Tricep Kick Back'].map(n=>primaryMus(n)[0])""")
    assert got == ["back", "back", "chest", "chest", "quads", "abs", "shoulders", "glutes", "back", "quads", "triceps", "back", "shoulders", "biceps", "triceps"]
    assert page.evaluate("[musclesOf('Straight-Arm Pulldown').biceps, primaryMus('Single Cable Forearm Curls').length, musKnown('Single Cable Forearm Curls')]") == [None, 0, True]

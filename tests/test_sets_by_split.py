"""Log review #3: 1 set of cable crunches on Lower made the Quads plan say 1 × 13. Set counts come from the same split day."""
from conftest import finish_setup


def test_set_count_follows_the_same_split_day(page):
    finish_setup(page)
    page.evaluate("""(()=>{ const t=localDate(new Date()); profile.split=[{name:'Quads',type:'Quads'},{name:'Lower',type:'Lower'}]; store(KEYS.profile,profile);
      lifts[shift(t,-4)]={split:'Quads', entries:[{id:'a',name:'Leg Press',w:390,r:13,s:3},{id:'b',name:'Cable Crunch',w:80,r:13,s:3}]};
      lifts[shift(t,-2)]={split:'Lower', entries:[{id:'c',name:'Front Squat',w:185,r:6,s:3},{id:'d',name:'Cable Crunches',w:82.5,r:12,s:1}]};
      store(KEYS.lifts,lifts); })()""")
    it = page.evaluate("buildPlan(localDate(new Date()),'Quads','hyper').items.find(i=>/crunch/i.test(i.name))")
    assert it["rx"]["sets"] == 3
    assert "82.5" in it["txt"]                       # the weight still comes from the latest session

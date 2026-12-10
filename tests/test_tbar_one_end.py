"""John: his chest-supported T-bar loads on one end, and 'T Bar Row' / 'T Bar Rows' are the same lift."""
from conftest import finish_setup

SEED = """(()=>{ const t=localDate(new Date()); profile.split=[{name:'Back',type:'Back / Triceps'},{name:'Upper',type:'Upper'}]; store(KEYS.profile,profile);
  lifts[shift(t,-4)]={split:'Back', entries:[{id:'a',name:'Chest Supported T Bar Row',w:120,r:10,s:3}]};
  lifts[shift(t,-2)]={split:'Upper', entries:[{id:'b',name:'Chest Supported T Bar Rows',w:115,r:12,s:3}]}; store(KEYS.lifts,lifts); })()"""


def test_plurals_share_history(page):
    finish_setup(page)
    page.evaluate(SEED)
    assert page.evaluate("[looseKey('T Bar Rows')===looseKey('T Bar Row'), looseKey('Cable Crunches')===looseKey('Cable Crunch'), looseKey('Pull-ups')===looseKey('Pull-up'), looseKey('Bench Press')!==looseKey('Bench Pres')]") == [True, True, True, True]
    assert page.evaluate("sessions('Chest Supported T Bar Row').length") == 2


def test_tbar_loads_on_one_end(page):
    finish_setup(page)
    page.evaluate(SEED)
    t = page.evaluate("buildPlan(localDate(new Date()),'Back','hyper').items.find(i=>/t bar/i.test(i.name)).txt.replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ')")
    assert "on one end" in t and "per side" not in t
    page.evaluate("showView('lifts'); pickEx('Chest Supported T Bar Row')")
    page.fill("#wIn", ""); page.evaluate("plateClear()")
    for _ in range(2): page.click("#plateBox [aria-label='One more 45']")
    page.click("#plateBox [aria-label='One more 25']")
    assert page.input_value("#wIn") == "115"           # 2×45 + 25, not doubled
    page.click("#plateBox button:has-text('Both sides')")
    assert page.evaluate("profile.plateEx['chest supported t bar row'].one") is False
    assert page.evaluate("plateSides('Leg Press')") == 2


def test_note_and_setting_follow_the_plural(page):
    finish_setup(page)
    page.evaluate("profile.exNotes={'chest supported t bar rows':'2x45+25'}; profile.plateEx={'chest supported t bar rows':{base:0,one:true}}; store(KEYS.profile,profile)")
    assert page.evaluate("[exNote('Chest Supported T Bar Row'), plateSides('Chest Supported T Bar Row')]") == ["2x45+25", 1]

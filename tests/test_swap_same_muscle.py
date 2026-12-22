"""John, Dec 22: swapping Machine Incline Chest Press offered Barbell Overhead Press, a tricep pushdown and face pulls."""
from conftest import finish_setup, check_in

SEED = """(()=>{ const t=localDate(new Date()); profile.split=[{name:'Upper',type:'Upper'}]; store(KEYS.profile,profile);
  lifts[shift(t,-9)]={split:'Upper', entries:[{id:'o',name:'Barbell Overhead Press',w:120,r:12,s:3},{id:'p',name:'Single Arm Tricep Push Down',w:22.5,r:14,s:3},{id:'f',name:'Face Pull',w:45,r:13,s:3},{id:'i',name:'Incline Bench Press',w:165,r:10,s:3},{id:'s',name:'Single Cable Shoulder Fly',w:15,r:12,s:3}]};
  lifts[shift(t,-5)]={split:'Chest', entries:[{id:'d',name:'DB Bench Press',w:85,r:7,s:3}]};
  lifts[shift(t,-2)]={split:'Upper', entries:[{id:'a',name:'Machine Incline Chest Press',w:270,r:10,s:3},{id:'b',name:'Chest Supported T Bar Rows',w:140,r:12,s:3},{id:'c',name:'Cable Lateral Raise',w:15,r:12,s:3}]};
  store(KEYS.lifts,lifts); })()"""


def swap_names(page, name):
    i = page.evaluate(f"currentPlan.items.findIndex(x=>x.name==={name!r})")
    assert i >= 0
    page.evaluate(f"openSwap=-1; toggleSwap({i})")
    out = page.evaluate("[...document.querySelectorAll('.alts .chips button')].map(b=>b.childNodes[0].textContent.replace('↺ Back to ','').trim())")
    page.evaluate("openSwap=-1; renderCall()")
    return out


def test_swaps_train_the_same_muscle(page):
    finish_setup(page)
    page.evaluate(SEED)
    page.reload(); page.wait_for_function("typeof renderSetup==='function'")
    check_in(page)
    page.wait_for_function("currentPlan && currentPlan.items.length>=3")
    chest = swap_names(page, "Machine Incline Chest Press")
    assert chest[:2] == ["Incline Bench Press", "DB Bench Press"]            # your own chest presses first
    assert not {"Barbell Overhead Press", "Single Arm Tricep Push Down", "Face Pull"} & set(chest)
    lat = swap_names(page, "Cable Lateral Raise")
    assert "Single Cable Shoulder Fly" in lat and "Face Pull" not in lat and "Barbell Overhead Press" not in lat
    row = swap_names(page, "Chest Supported T Bar Rows")
    assert all("row" in n.lower() for n in row[:3]) and not any("t bar row" in n.lower() for n in row)
    assert page.evaluate("isCompound('Chest Supported T Bar Rows') && isCompound('Lat Pulldowns') && !isCompound('Cable Crunches')")

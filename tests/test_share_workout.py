"""John: his wife works out with him. Share today's workout; her app sizes the weights to her and counts it as her closest split day."""
from conftest import finish_setup, check_in, new_ctx, DISMISS_OVERLAYS

HIM = """(()=>{ const t=localDate(new Date()); profile.split=[{name:'Chest / Biceps',type:'Chest / Biceps'},{name:'Legs',type:'Legs'}]; store(KEYS.profile,profile);
  lifts[shift(t,-3)]={split:'Chest / Biceps', entries:[{id:'a',name:'Barbell Bench Press',w:225,r:8,s:3},{id:'b',name:'Cable Fly',w:40,r:12,s:3},{id:'c',name:'Seated Dumbbell Curl',w:35,r:10,s:3}]};
  prefs.dayPlan={[t]:'Chest / Biceps'}; prefs.shareName='John'; store(KEYS.prefs,prefs); store(KEYS.lifts,lifts); })()"""

HER = """(()=>{ const t=localDate(new Date()); profile.split=[{name:'Glutes',type:'Glutes'},{name:'Upper',type:'Upper'}]; store(KEYS.profile,profile);
  lifts[shift(t,-2)]={split:'Upper', entries:[{id:'x',name:'Barbell Bench Press',w:95,r:10,s:3},{id:'y',name:'Lat Pulldown',w:80,r:12,s:3}]};
  lifts[shift(t,-1)]={split:'Glutes', entries:[{id:'z',name:'Barbell Hip Thrust',w:185,r:10,s:3}]}; store(KEYS.lifts,lifts); })()"""


def link_from_him(page):
    finish_setup(page)
    page.evaluate(HIM)
    page.reload(); page.wait_for_function("typeof renderSetup==='function'")
    check_in(page)
    page.wait_for_function("currentPlan && currentPlan.items.length>=3")
    url = page.evaluate("shareLink()")
    assert "#w=" in url
    return url


def plan_rows(page):
    return page.evaluate("currentPlan.items.map(i=>[i.name, i.rx.sets, i.w, i.txt.replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ')])")


def test_share_and_use_on_her_phone(page, browser, server):
    url = link_from_him(page)
    sent = page.evaluate("parseShared(shareLink())")
    assert sent["from"] == "John" and sent["t"] == "Chest / Biceps"
    names = [x["n"] for x in sent["i"]]
    assert "Barbell Bench Press" in names and "Cable Fly" in names

    ctx2 = new_ctx(browser); ctx2.add_init_script(DISMISS_OVERLAYS); her = ctx2.new_page()
    her.goto(server); her.wait_for_function("typeof renderSetup==='function'")
    finish_setup(her); her.evaluate(HER)
    her.reload(); her.wait_for_function("typeof renderSetup==='function'")
    check_in(her)
    her.evaluate("openShare()")
    her.fill("#shareIn", "Lift with me: " + url)
    her.click("#shareBody button:has-text('Use this workout')")
    her.wait_for_function("currentPlan && currentPlan.shared")
    rows = {r[0]: r for r in plan_rows(her)}
    assert set(names) == set(rows)                                  # same exercises
    assert "counts as your Upper day" in her.inner_text("#planCard")  # closest split day (chest + arms → Upper)
    assert her.evaluate("prefs.dayPlan[localDate(new Date())]") == "Upper"
    assert rows["Barbell Bench Press"][2] < 130                     # her own numbers, not his 225
    # Never done Cable Fly: estimated from how their shared lift (bench) compares
    assert "shared lift" in rows["Cable Fly"][3] and 10 <= rows["Cable Fly"][2] <= 25
    # Logging counts as her Upper day, and her own Upper plan comes back next time
    her.evaluate("""(()=>{ const t=localDate(new Date()); lifts[t]={split:'Upper', entries:[{id:'q',name:'Cable Fly',w:15,r:12,s:3}]}; store(KEYS.lifts,lifts); saveShared(t, sharedOn(t)); })()""")
    assert her.evaluate("lifts[localDate(new Date())].shared") is True
    nxt = her.evaluate("buildPlan(shift(localDate(new Date()),2),'Upper','hyper').items.map(i=>i.name)")
    assert "Lat Pulldown" in nxt and "Cable Fly" not in nxt[:2]
    # Change what it counts as, then stop using it
    her.evaluate("openShare()"); her.click("#shareBody .chips button:has-text('Glutes')")
    assert her.evaluate("sharedOn(localDate(new Date())).as") == "Glutes"
    her.click("#shareBody button:has-text('Stop using it')")
    assert her.evaluate("sharedOn(localDate(new Date()))") is None
    ctx2.close()


def test_link_opened_before_setup_waits_for_her(page, server, ctx):
    # a fresh load straight from the link (the usual case), not just a hash change
    page.goto(server + "#w=" + page.evaluate("b64uEnc(JSON.stringify({t:'Legs',c:'hyper',u:'lb',from:'John',i:[{n:'Leg Press',s:3,e:500}]}))"))
    page.wait_for_function("document.getElementById('shareBody').innerText.includes('Home Screen')")
    assert "Home Screen" in page.inner_text("#shareBody")
    assert "#w=" in page.evaluate("localStorage.getItem('tc.pendingShare')")
    assert "#w=" in page.url                                        # copying the address still carries the workout
    page.evaluate("closeSheet()")
    finish_setup(page)
    assert "#w=" in page.evaluate("shareDraft")
    assert "#w=" not in page.url


def test_bad_links_and_restore(page):
    finish_setup(page)
    assert page.evaluate("parseShared('hello')") is None
    assert page.evaluate("parseShared('x#w=!!!!')") is None
    clean = page.evaluate("cleanShared({t:'X'.repeat(99), i:[{n:'Bench', s:40, e:-5}, {n:''}, 7]})")
    assert clean["i"] == [{"n": "Bench", "s": 8, "e": 0}] and len(clean["t"]) == 40


def test_fresh_load_from_link_opens_it(page, server, ctx):
    finish_setup(page)
    enc = page.evaluate("b64uEnc(JSON.stringify({t:'Legs',c:'hyper',u:'lb',i:[{n:'Leg Press',s:3,e:500}]}))")
    pg2 = ctx.new_page(); pg2.goto(server + "#w=" + enc); pg2.wait_for_function("typeof renderSetup==='function'")
    pg2.wait_for_function("document.getElementById('shShare').classList.contains('on')")
    assert pg2.input_value("#shareIn").endswith(enc)
    pg2.click("#shareBody button:has-text('Use this workout')")
    pg2.wait_for_function("currentPlan && currentPlan.shared && currentPlan.items[0].name==='Leg Press'")


def test_any_part_of_the_message_works(page):
    """John's wife, Dec 27: 'That doesn't look like a workout link'."""
    link_from_him(page)
    msg = page.evaluate("shareMessage()")
    full = page.evaluate("parseShared(shareLink())")
    P = lambda t: page.evaluate("t=>parseShared(t)", t)
    listing = msg.split("\n\n")[0]
    link = msg.split("\n")[-1]
    assert P(msg) == full and P(link) == full
    assert P(listing) == full                                             # the written list alone, max included
    assert P(link[:80] + "\n" + link[80:160] + " \n" + link[160:]) == full   # wrapped over lines
    assert P(link.replace("#w=", "%23w%3D")) == full                      # percent-encoded
    assert P(link[:200]) is None                                          # cut off
    # each problem says what to do
    why = lambda t: page.evaluate("t=>shareProblem(t)", t)
    assert "cut off" in why(link[:200])
    assert "address" in why("https://johnellis420.github.io/todays-call/")
    assert "without its link" in why("Lift with me: Quads (10 exercises). In Today's Call…")
    page.evaluate("openShare()")
    page.fill("#shareIn", "https://johnellis420.github.io/todays-call/")
    page.click("#shareBody button:has-text('Use this workout')")
    assert page.locator("#shareErr").is_visible()
    page.fill("#shareIn", listing)
    page.click("#shareBody button:has-text('Use this workout')")
    page.wait_for_function("currentPlan && currentPlan.shared")

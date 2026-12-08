"""Marketing screenshots (README strip, launch posts) of Today's Call with a realistic 4-week lifter history (no toasts, iPhone size)."""
import functools, socketserver, threading, http.server, sys, datetime, pathlib, os
from playwright.sync_api import sync_playwright

ROOT = str(pathlib.Path(__file__).resolve().parents[1])
OUT = os.environ.get("SHOTS_OUT", "/tmp/shots")   # run: python3 docs/make_screenshots.py  (then compose the strip)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, ROOT + "/tests")
import conftest  # noqa

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")

SEED = r"""
(() => {
  const today = localDate(new Date());
  profile.split = [
    {name:'Chest / Biceps', type:'Chest / Biceps'}, {name:'Back / Triceps', type:'Back / Triceps'},
    {name:'Quads', type:'Quads'}, {name:'Upper', type:'Upper'}, {name:'Lower', type:'Lower'}];
  profile.bw = 214; profile.days = 5; profile.goal = 'bulk'; profile.exp = 'exp';
  profile.sleepNeed = 7.25; profile.sessMin = 75; profile.warmIn = true;
  profile.exNotes = {'leg press':'seat 5, feet high', 'hack squat':'shoulder pads on 3'};
  // [name, start weight, start reps, step]
  const R = {
    'Chest / Biceps': [['Barbell Bench Press',185,9,5],['Incline DB Press',65,10,5],['Cable Fly',30,12,5],['Barbell Curl',75,10,5],['Incline DB Curl',25,11,2.5]],
    'Back / Triceps': [['Chest Supported T Bar Row',115,10,5],['Lat Pulldown',150,10,5],['Seated Cable Row',140,11,5],['Overhead Tricep Extension',55,12,5],['Rope Pushdown',50,12,5]],
    'Quads': [['Barbell Back Squat',225,8,5],['Leg Press',340,10,10],['Leg Extension',120,12,5],['Calf Raise',170,12,10]],
    'Upper': [['Incline Barbell Bench Press',155,9,5],['DB Row',75,10,5],['Barbell Overhead Press',105,8,5],['DB Lateral Raise',22.5,14,2.5],['Pull-up',0,8,0]],
    'Lower': [['Barbell Romanian Deadlift',205,9,10],['Hack Squat',230,10,10],['Leg Press',340,10,10],['Seated Leg Curl',100,12,5],['Barbell Hip Thrust',255,10,10],['Calf Raise',170,12,10]],
  };
  const S = Object.keys(R), seen = {}; let k = 0, id = 0;
  logs = {}; lifts = {};
  for (let i = 27; i >= 1; i--) {
    const d = shift(today, -i), dow = new Date(d + 'T12:00').getDay();
    const sleep = [7, 7.5, 6.5, 7, 8, 7.5, 7][i % 7], q = [4, 4, 3, 4, 5, 4, 4][i % 7];
    if (dow === 0 || dow === 3) { logs[d] = {date:d, sleepH:sleep, sleepQ:q, sore:3, energy:3, score:58, call:'hyper', did:'Rest'}; continue; }
    const sp = S[k % S.length]; k++;
    const n = seen[sp] = (seen[sp] || 0) + 1, heavy = n === 2;
    logs[d] = {date:d, sleepH:sleep, sleepQ:q, sore:2, energy:4, score: heavy ? 86 : 72, call: heavy ? 'comp' : 'hyper'};
    const es = [];
    R[sp].forEach(([name, w, r, step], j) => {
      if (heavy && j > 3) return;
      let W = w + step * (n - 1), reps = r + (n - 1);
      if (reps > 14) { reps -= 4; W += step; }
      if (heavy && j < 2 && w > 0) { W = Math.round((w * 1.12) / 5) * 5; reps = 5; }
      es.push({id:'s' + (id++), name, w:W, r:reps, s:3, t: Date.parse(d + 'T05:40:00') + j * 600000});
    });
    lifts[d] = {split:sp, entries:es};
  }
  store(KEYS.logs, logs); store(KEYS.lifts, lifts); store(KEYS.profile, profile);
  prefs.dayPlan = {[today]: 'Lower'}; prefs.liftTime = '05:30'; store(KEYS.prefs, prefs);
  store(KEYS.backup, new Date().toISOString());
  location.reload();
})()
"""

HIDE = "#toast{display:none!important} #installGuard,.install-card{display:none!important}"


def main():
    h = functools.partial(conftest._Quiet, directory=ROOT)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://localhost:{srv.server_address[1]}/"
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True,
                              has_touch=True, user_agent=UA, color_scheme=scheme, service_workers="block")
            c.add_init_script(conftest.DISMISS_OVERLAYS)
            c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true})")
            pg = c.new_page()
            pg.goto(url)
            pg.wait_for_function("typeof renderSetup==='function'")
            conftest.finish_setup(pg)
            with pg.expect_navigation():
                pg.evaluate(SEED)
            pg.wait_for_function("typeof renderSetup==='function' && profile && Object.keys(lifts).length>5")
            pg.add_style_tag(content=HIDE)
            # quiet badge pop-ups for the seeded history
            pg.evaluate("try{ checkBadges && checkBadges(); }catch(e){}")
            pg.wait_for_timeout(400)
            pg.screenshot(path=f"{OUT}/{scheme}-0-checkin.png")
            conftest.check_in(pg, sleep_q=4, sore=2, energy=4, sleep_pick=5)
            pg.wait_for_timeout(500)
            print('saved?', pg.evaluate("JSON.stringify(logs[localDate(new Date())])"), pg.evaluate("document.getElementById('toast').textContent"))
            pg.add_style_tag(content=HIDE)
            pg.evaluate("window.scrollTo(0,0)")
            pg.screenshot(path=f"{OUT}/{scheme}-1-today.png")
            print(pg.evaluate("[...document.querySelectorAll('#viewToday .card')].map(c=>c.className+':'+c.innerText.slice(0,40).replace(/\\n/g,' '))"))
            # the plan, scrolled to the workout
            pg.evaluate("document.querySelector('.card.plan').scrollIntoView({block:'start'}); window.scrollBy(0,-12)")
            pg.wait_for_timeout(200)
            pg.screenshot(path=f"{OUT}/{scheme}-2-plan.png")
            # Lifts tab: today's plan + plate counter on leg press
            pg.evaluate("showView('lifts')")
            pg.wait_for_selector("#liftPlan .lpr")
            idx = pg.evaluate("currentPlan.items.findIndex(i=>i.name==='Hack Squat')")
            pg.evaluate(f"pickPlanItem({max(idx,0)})")
            pg.wait_for_timeout(600)
            pg.evaluate("document.querySelector('#liftPlan').scrollIntoView({block:'start'}); window.scrollBy(0,-70)")
            pg.wait_for_timeout(200)
            pg.screenshot(path=f"{OUT}/{scheme}-3-lifts.png")
            pg.evaluate("document.querySelector('#plateBox').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(200)
            pg.screenshot(path=f"{OUT}/{scheme}-3b-plates.png")
            # History
            pg.evaluate("showView('hist')")
            pg.wait_for_timeout(500)
            pg.evaluate("window.scrollTo(0,0)")
            pg.screenshot(path=f"{OUT}/{scheme}-4-history.png")
            pg.evaluate("document.querySelector('#muscleCard').scrollIntoView({block:'start'}); window.scrollBy(0,-12)")
            pg.wait_for_timeout(200)
            pg.screenshot(path=f"{OUT}/{scheme}-5-muscles.png")
            print(scheme, pg.evaluate("currentPlan && [currentPlan.call, currentPlan.items.map(i=>i.name+' '+i.txt.split('<div')[0].replace(/<[^>]+>/g,''))]"))
            c.close()
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()

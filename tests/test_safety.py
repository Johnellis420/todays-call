"""Data-safety fixes from the Dec 3 independent review."""
import json

from conftest import check_in, finish_setup


# ---------- day rollover ----------

def test_resuming_next_morning_moves_to_today(ctx, server):
    """Check in at 9pm, resume at 6am the next day without a reload: sets go to the new day."""
    pg = ctx.new_page()
    pg.clock.install(time="2026-12-03T21:00:00")
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(pg)
    check_in(pg)
    assert pg.evaluate("form.date") == "2026-12-03"
    pg.clock.run_for(9 * 3600 * 1000)                 # 9 hours later: Dec 4, 6:00am
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert pg.evaluate("form.date") == "2026-12-04"
    assert pg.evaluate("liftDate") == "2026-12-04"
    pg.click("#tabLifts")
    pg.fill("#exName", "Barbell Bench Press")
    pg.dispatch_event("#exName", "change")
    pg.fill("#wIn", "135"); pg.fill("#rIn", "8"); pg.fill("#sIn", "1")
    pg.evaluate("addSet()")
    assert list(pg.evaluate("JSON.parse(localStorage.getItem('tc.lifts'))").keys()) == ["2026-12-04"]


def test_a_past_date_picked_on_purpose_stays(ctx, server):
    pg = ctx.new_page()
    pg.clock.install(time="2026-12-03T21:00:00")
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(pg)
    pg.click("#tabLifts")
    pg.fill("#liftDate", "2026-11-28")
    pg.dispatch_event("#liftDate", "change")
    pg.clock.run_for(9 * 3600 * 1000)
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert pg.evaluate("liftDate") == "2026-11-28"


def test_rollover_also_runs_on_a_timer(ctx, server):
    pg = ctx.new_page()
    pg.clock.install(time="2026-12-03T23:58:30")
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(pg)
    pg.clock.run_for(3 * 60 * 1000)                   # past midnight with the app open
    assert pg.evaluate("form.date") == "2026-12-04"


# ---------- restore ----------

def backup_file(tmp_path, **over):
    d = {"app": "todays-call", "version": 1, "exportedAt": "2026-11-01T12:00:00Z",
         "logs": {"2026-10-30": {"date": "2026-10-30", "sleepH": 7, "sleepQ": 4, "sore": 2, "energy": 4}},
         "lifts": {"2026-10-30": {"split": "Push", "entries": [{"id": "z1", "name": "Barbell Bench Press", "w": 100, "r": 5, "s": 1}]}}}
    d.update(over)
    p = tmp_path / "b.json"
    p.write_text(json.dumps(d))
    return str(p)


def seed_today(page):
    finish_setup(page)
    check_in(page)
    page.evaluate("""(() => { lifts[form.date] = {split: profile.split[0].name, entries: [{id: 'n1', name: 'Barbell Bench Press', w: 225, r: 5, s: 1}]};
      store(KEYS.lifts, lifts); })()""")


def test_restore_asks_first_and_cancel_changes_nothing(page, tmp_path):
    seed_today(page)
    before = page.evaluate("localStorage.getItem('tc.lifts')")
    page.set_input_files("#importFile", backup_file(tmp_path))
    page.wait_for_selector("#rsPop:not(.hide)")
    body = page.text_content("#rsBody")
    assert "1 check-ins, 1 lifting days" in body and "isn't in the backup" in body
    page.click("#rsPop button:has-text('Cancel')")
    assert page.evaluate("localStorage.getItem('tc.lifts')") == before


def test_restore_then_undo_puts_everything_back(page, tmp_path):
    seed_today(page)
    before = page.evaluate("localStorage.getItem('tc.lifts')")
    page.set_input_files("#importFile", backup_file(tmp_path))
    page.click("#rsGo")
    page.wait_for_function("Object.keys(lifts).includes('2026-10-30')")
    page.click("#tabSet")
    page.click("text=Undo last restore")
    page.wait_for_load_state("load")
    page.wait_for_function("typeof renderSetup === 'function'")
    assert page.evaluate("localStorage.getItem('tc.lifts')") == before
    assert page.evaluate("localStorage.getItem('tc.safety')") is None


def test_bad_values_in_a_backup_dont_break_the_app(page, tmp_path):
    """The reviewer's case: sleepH as a string used to crash renderForm after wiping data."""
    seed_today(page)
    bad = backup_file(tmp_path, logs={"2026-10-30": {"sleepH": "7", "sleepQ": "4", "sore": 9, "energy": 4, "score": "x"}})
    page.set_input_files("#importFile", bad)
    page.click("#rsGo")
    page.wait_for_function("Object.keys(logs).includes('2026-10-30')")
    log = page.evaluate("logs['2026-10-30']")
    assert "sleepH" not in log and log["sleepQ"] is None and log["sore"] is None and log["energy"] == 4
    page.evaluate("form = fromLog('2026-10-30'); renderForm()")      # used to throw
    assert page.text_content("#sleepVal") == "–"


def test_not_a_backup_changes_nothing(page, tmp_path):
    seed_today(page)
    before = page.evaluate("localStorage.getItem('tc.lifts')")
    p = tmp_path / "x.json"
    p.write_text('{"hello": 1}')
    page.set_input_files("#importFile", str(p))
    page.wait_for_timeout(300)
    assert page.is_hidden("#rsPop")
    assert page.evaluate("localStorage.getItem('tc.lifts')") == before


# ---------- cardio units ----------

def test_switching_units_converts_cardio(page):
    finish_setup(page)
    page.evaluate("""(() => { cardio = {'2026-12-01': [{id: 'c1', k: 'incline', min: 30, int: 'mod', t: 1, dist: 1.5, spd: 3, inc: 12}]};
      store(KEYS.cardio, cardio); profile.bw = 230; store(KEYS.profile, profile); })()""")
    kcal_lb = page.evaluate("cKcal(cardio['2026-12-01'][0])")
    page.evaluate("changeUnits('kg')")
    c = page.evaluate("cardio['2026-12-01'][0]")
    assert abs(c["dist"] - 2.41) < 0.02 and abs(c["spd"] - 4.8) < 0.06, c
    kcal_kg = page.evaluate("cKcal(cardio['2026-12-01'][0])")
    assert abs(kcal_kg - kcal_lb) <= 3, (kcal_lb, kcal_kg)
    page.evaluate("changeUnits('lb')")
    c = page.evaluate("cardio['2026-12-01'][0]")
    assert abs(c["dist"] - 1.5) < 0.02 and abs(c["spd"] - 3.0) < 0.06, c


# ---------- sleep starts blank ----------

def test_sleep_starts_blank_and_is_required(page):
    finish_setup(page)
    assert page.text_content("#sleepVal") == "–"
    for key in ("sleepQ", "sore", "energy"):
        page.click(f'.seg[data-key="{key}"] button:nth-child(3)')
    page.click("#saveBtn")
    assert page.evaluate("Object.keys(logs).length") == 0, "can't save a check-in without sleep"
    assert "how long you slept" in page.text_content("#toast")
    page.click("#sleepPicks button:has-text('6.0')")
    page.click("#saveBtn")
    assert page.evaluate("Object.values(logs)[0].sleepH") == 6.0


def test_first_stepper_tap_starts_from_sleep_need(page):
    finish_setup(page)
    need = page.evaluate("sleepStart()")
    page.click("button[aria-label='less sleep']")
    assert page.evaluate("form.sleepH") == need - 0.5


def test_weigh_in_only_doesnt_record_fake_sleep(page):
    finish_setup(page)
    page.fill("#bwIn", "228.4")
    page.click("#saveBtn")
    log = page.evaluate("Object.values(JSON.parse(localStorage.getItem('tc.logs')))[0]")
    assert log["bw"] == 228.4 and "sleepH" not in log

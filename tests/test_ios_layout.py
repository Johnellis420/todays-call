"""iPhone-style layout (v1.47): tab bar, large titles, check-in first, sheets, light/dark, tap sizes."""
import pytest

from conftest import check_in, finish_setup, new_ctx, DISMISS_OVERLAYS


def test_bottom_tab_bar_with_labels(page):
    finish_setup(page)
    bar = page.evaluate("""(() => { const r = document.querySelector('.tabbar').getBoundingClientRect();
      return {bottom: Math.round(r.bottom), h: innerHeight, labels: [...document.querySelectorAll('.tabbar .tl')].map(x => x.textContent)}; })()""")
    assert bar["bottom"] == bar["h"]
    assert bar["labels"] == ["Today", "Lifts", "Timer", "History", "Settings"]
    page.click("#tabHist")
    assert page.text_content("#viewHist .lt").strip() == "History"
    assert page.get_attribute("#tabHist", "aria-selected") == "true"


def test_tab_bar_hidden_during_setup(page):
    assert page.is_hidden(".tabbar")


def test_checkin_is_first_then_folds_into_a_summary(page):
    finish_setup(page)
    order = page.evaluate("[...document.querySelectorAll('#viewToday > *')].filter(e => e.offsetHeight).map(e => e.id || e.className)")
    assert order.index("ciWrap") < order.index("planCard") if "planCard" in order else True
    assert page.is_visible("#ciWrap")
    check_in(page)
    assert page.is_hidden("#ciWrap")
    assert "Checked in" in page.text_content("#ciDone")
    page.click("#ciDone .grow")
    assert page.is_visible("#ciWrap")
    page.click("#saveBtn")
    assert page.is_hidden("#ciWrap")


def test_more_rows_open_sheets_and_done_closes(page):
    finish_setup(page)
    check_in(page)
    for row, sheet in (("Your week", "#shWeek"), ("Cardio", "#shCardio"), ("Fuel timing", "#shFuel"), ("What did you train?", "#shDid")):
        page.click(f"#moreList .grow:has-text('{row}')")
        page.wait_for_selector(f"{sheet}.on")
        assert page.evaluate(f"document.querySelector('{sheet} .sbody').innerText.length") > 10, sheet
        page.click(f"{sheet} .sdone")
        page.wait_for_selector(f"{sheet}.hide", state="attached")
    page.click("#moreList .grow:has-text('Your week')")
    page.keyboard.press("Escape")
    page.wait_for_selector("#shWeek.hide", state="attached")


def test_week_sheet_day_tap_still_works(page):
    finish_setup(page)
    check_in(page)
    page.click("#moreList .grow:has-text('Your week')")
    page.wait_for_selector("#shWeek.on")
    page.locator("#weekCard .wd").nth(2).click()
    assert page.evaluate("document.querySelector('#weekCard').innerText").count("Why") >= 1


@pytest.mark.parametrize("scheme,bg,text", [("light", "rgb(242, 242, 247)", "rgb(0, 0, 0)"), ("dark", "rgb(0, 0, 0)", "rgb(255, 255, 255)")])
def test_follows_light_and_dark_mode(browser, server, scheme, bg, text):
    c = browser.new_context(color_scheme=scheme, service_workers="block")
    c.add_init_script(DISMISS_OVERLAYS)
    pg = c.new_page()
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    st = pg.evaluate("[getComputedStyle(document.body).backgroundColor, getComputedStyle(document.body).color, getComputedStyle(document.documentElement).getPropertyValue('--ui').length]")
    c.close()
    assert st[0] == bg and st[1] == text and st[2] > 10


def test_main_controls_are_at_least_44pt(page):
    finish_setup(page)
    small = page.evaluate("""(() => { const out = [];
      document.querySelectorAll('.tabbar button, #viewToday .seg button, #sleepPicks button, #saveBtn, .grow').forEach(b => {
        const r = b.getBoundingClientRect(); if (r.width && r.height < 43.5) out.push((b.id || b.textContent.trim().slice(0, 12)) + ':' + Math.round(r.height)); });
      return out; })()""")
    assert small == []


def test_rest_day_card_is_one_column(page):
    """The rest-timer buttons used a .rest grid style that also caught the Rest day card."""
    finish_setup(page)
    page.evaluate("""(() => { for (let i = 1; i <= 6; i++) { const d = shift(form.date, -i);
      lifts[d] = {split: profile.split[i % profile.split.length].name, entries: [{id: 'r' + i, name: 'Leg Press', w: 300, r: 10, s: 3}]}; }
      store(KEYS.lifts, lifts); })()""")
    check_in(page)
    assert "rest" in page.get_attribute("#callCard", "class")
    disp = page.evaluate("getComputedStyle(document.getElementById('callCard')).display")
    assert disp == "block", disp


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_reorder_done_button_is_readable(browser, server, scheme):
    """The active Reorder button ('✓ Done') was black text on black in light mode."""
    c = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, service_workers="block")
    c.add_init_script(DISMISS_OVERLAYS)
    pg = c.new_page()
    pg.goto(server)
    pg.wait_for_function("typeof renderSetup === 'function'")
    finish_setup(pg)
    check_in(pg)
    pg.evaluate("toggleReorder()")
    ratio = pg.evaluate("""(() => { const b=[...document.querySelectorAll('.ordb.on')][0]; const cs=getComputedStyle(b);
      const L=s=>{ const [r,g,bb]=s.match(/\\d+(\\.\\d+)?/g).slice(0,3).map(Number).map(v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}); return 0.2126*r+0.7152*g+0.0722*bb; };
      const a=L(cs.color), z=L(cs.backgroundColor); return (Math.max(a,z)+0.05)/(Math.min(a,z)+0.05); })()""")
    c.close()
    assert ratio >= 4.5, ratio

"""Badges that stop qualifying after an edit (usually a fixed typo) are taken back."""
from conftest import finish_setup


def add(page, w, r, name="Barbell Bench Press", date="2026-11-29"):
    page.evaluate(f"""(() => {{ lifts['{date}'] = lifts['{date}'] || {{split: profile.split[0].name, entries: []}};
      lifts['{date}'].entries.push({{id: 'x' + Math.random().toString(36).slice(2), name: '{name}', w: {w}, r: {r}, s: 1}});
      store(KEYS.lifts, lifts); checkBadges(); }})()""")


def earned(page):
    return page.evaluate("Object.keys(badgeState.earned)")


def test_typo_badges_are_taken_back_and_real_ones_stay(page):
    finish_setup(page)
    add(page, 155, 12, date="2026-11-17")
    add(page, 225, 5)
    add(page, 3250, 5)                        # typo: 3250 instead of 225
    assert "bench2" in earned(page)            # three-plate bench, wrongly
    page.evaluate("""(() => { const e = lifts['2026-11-29'].entries; e[e.length-1].w = 225;
      store(KEYS.lifts, lifts); checkBadges(); })()""")
    e = earned(page)
    assert "bench1" in e, "two-plate bench is real and stays"
    for fake in ("bench2", "bench3", "gain2", "gain3"):
        assert fake not in e, fake


def test_undo_brings_badge_back_without_a_popup(page):
    finish_setup(page)
    add(page, 135, 5)
    assert "bench0" in earned(page)
    page.evaluate("window.__keepOverlays = true; document.getElementById('badgePop').classList.add('hide')")
    saved = page.evaluate("JSON.stringify(lifts)")
    page.evaluate("lifts = {}; store(KEYS.lifts, lifts); checkBadges()")
    assert "bench0" not in earned(page)
    page.evaluate(f"lifts = JSON.parse({saved!r}); store(KEYS.lifts, lifts); checkBadges()")
    assert "bench0" in earned(page)
    assert page.evaluate("document.getElementById('badgePop').classList.contains('hide')"), "no second celebration"


def test_switching_units_keeps_badges(page):
    finish_setup(page)
    add(page, 135, 10, date="2026-11-17")
    add(page, 145, 10)                         # +10 lb gain = 4.5 kg, under the 5 kg tier
    before = earned(page)
    assert "gain0" in before
    page.evaluate("changeUnits('kg'); checkBadges()")
    assert set(before) <= set(earned(page))
    page.evaluate("changeUnits('lb'); checkBadges()")
    assert set(before) <= set(earned(page))

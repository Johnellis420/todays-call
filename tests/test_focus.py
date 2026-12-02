"""Split suggestions come from goal + focus ("bring up most"), never from sex."""
import pytest

from conftest import finish_setup


@pytest.mark.parametrize("focus,goal,days,top", [
    ("balanced", "bulk", 6, "ppl2"),
    ("balanced", "cut", 4, "ul"),
    ("lower", "bulk", 5, "glute5"),
    ("lower", "cut", 4, "glute4"),
    ("upper", "maintain", 4, "upf4"),
    ("upper", "bulk", 5, "upf5"),
    ("upper", "cut", 3, "ul"),           # no 3-day upper split, so it falls back sensibly
])
def test_top_pick(page, focus, goal, days, top):
    picks = page.evaluate(f"splitPicks('{focus}','{goal}',{days})")
    assert picks[0] == top, picks
    assert len(picks) >= 2


def test_every_pick_fits_the_days(page):
    bad = page.evaluate("""() => {
      const out=[];
      for (const f of Object.keys(FOCUS)) for (const g of ['bulk','cut','maintain']) for (let d=2; d<=7; d++)
        for (const id of splitPicks(f,g,d)) { const [lo,hi]=SPLIT_DAYS[id]; if(!SPLITS[id]) out.push('missing '+id);
          else if((d<lo||d>hi) && !['fb3','ul'].includes(id)) out.push(f+' '+g+' '+d+' '+id); }
      return out; }""")
    assert bad == []


def test_new_splits_use_real_day_types(page):
    missing = page.evaluate("Object.values(SPLITS).flatMap(S=>S.days).filter(t=>!DAYTYPES[t])")
    assert missing == []


def test_sex_does_not_change_suggestions(page):
    page.click("#wzNext")
    page.evaluate("draft.goal='cut'; draft.days=4; renderSetup()")
    for sex in ("male", "female", "na"):
        page.evaluate(f"draft.sex='{sex}'; draft.splitTouched=false; suJump(5); suGo(1)")
        assert page.evaluate("draft.split.map(d=>d.type).join('|')") == "Upper|Lower", sex
        txt = page.text_content("#suSuggest")
        assert " women" not in txt and " men" not in txt, txt


def test_focus_question_in_setup_sets_split(page):
    page.click("#wzNext")
    page.evaluate("suJump(2)")
    page.click("#suGoal button[data-v='bulk']")
    page.click("#suFocus button[data-v='lower']")
    page.evaluate("draft.days=5; suJump(5); suGo(1)")   # arriving at the split step applies the top pick
    assert "glutes & legs first" in page.text_content("#suSuggest").lower()
    page.evaluate("suJump(8)")
    page.click("#wzNext")
    page.wait_for_selector("#viewToday:not(.hide)")
    prof = page.evaluate("JSON.parse(localStorage.getItem('tc.profile'))")
    assert prof["focus"] == "lower"
    assert [d["type"] for d in prof["split"]] == ["Glutes", "Upper", "Lower", "Upper", "Hamstrings / Glutes"]


def test_settings_focus_changes_suggestions_not_split(page):
    finish_setup(page)
    before = page.evaluate("profile.split.map(d=>d.name).join('|')")
    page.click("#tabSet")
    page.click("#stFocus button[data-v='upper']")
    assert page.evaluate("profile.focus") == "upper"
    assert "upper body first" in page.text_content("#stSuggest").lower()
    assert page.evaluate("profile.split.map(d=>d.name).join('|')") == before


def test_redo_setup_keeps_focus(page):
    finish_setup(page)
    page.evaluate("profile.focus='upper'; store(KEYS.profile, profile); redoSetup(); suJump(8)")
    page.click("#wzNext")
    assert page.evaluate("JSON.parse(localStorage.getItem('tc.profile')).focus") == "upper"

"""Layout scrub: nothing runs off the screen on common phone widths."""
import pytest

from conftest import check_in, finish_setup

OVERFLOW = """
() => {
  const W = document.documentElement.clientWidth, bad = [];
  if (document.documentElement.scrollWidth > W + 1) bad.push('page scrolls sideways');
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') return;
    if (el.closest('.hide, [hidden], details:not([open]) > :not(summary), .chips, .strip, .wkstrip')) return;
    if (r.right > W + 1 || r.left < -1) bad.push((el.id || el.className || el.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
  });
  return bad.slice(0, 8);
}
"""


@pytest.mark.parametrize("width", [375, 390, 440])
def test_no_overflow(page, width):
    page.set_viewport_size({"width": width, "height": 844})
    for step in range(0, 9):
        page.evaluate(f"suJump({step}); window.scrollTo(0,0)") if step else None
        assert page.evaluate(OVERFLOW) == [], f"setup step {step}"
    page.evaluate("suJump(8)")
    page.click("#wzNext")
    page.wait_for_selector("#viewToday:not(.hide)")
    check_in(page)
    for tab in ("#tabToday", "#tabLifts", "#tabTimer", "#tabHist", "#tabSet"):
        page.click(tab)
        page.wait_for_timeout(150)
        assert page.evaluate(OVERFLOW) == [], tab

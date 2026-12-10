"""John: his wife logged kickbacks (a glute exercise) and the app counted them as triceps."""
from conftest import finish_setup


def main(page, name):
    return page.evaluate(f"(m=>Object.keys(m).find(k=>m[k]>=1)||null)(musclesOf({name!r}))")


def test_kickbacks_by_kind(page):
    finish_setup(page)
    for n in ["Single-Leg Kickbacks", "Cable Kickbacks", "Glute Kickback", "Donkey Kick", "Cable Glute Kickback", "Leg Kickbacks", "Banded Kickbacks", "Kickbacks (glutes)"]:
        assert main(page, n) == "glutes", n
    for n in ["DB Tricep Kickback", "Cable Tricep Kickback", "Dumbbell Kickbacks", "Tricep Kickbacks", "Arm Kickbacks"]:
        assert main(page, n) == "triceps", n
    assert main(page, "Kickbacks") is None            # could be either, so the app asks
    assert page.evaluate("musKnown('Kickbacks')") is False


def test_every_library_exercise_has_a_muscle(page):
    finish_setup(page)
    assert page.evaluate("Object.keys(EX).filter(n=>!musKnown(n))") == []

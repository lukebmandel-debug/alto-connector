"""A checklist inside an element may mark each ticked item; the marks roll up into the element's result (exam_split.py). Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
from test_exam_in_element import _payload, _claim
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("SPLIT_SHOTS", "/tmp/split-shots-")
RS = {"met": "Defective", "not": "Not defective", "split": "Depends on jurisdiction"}
CLAIM = _claim()
CLAIM["steps"] = [{"id": "drugs", "kind": "checklist", "gate": False, "in": "defect", "title": "Four approaches", "results": RS,
                   "items": [{"label": f"Approach {n}", "chips": [f"k{n}"]} for n in range(1, 5)]}]


def _build(claim):
    b, nodes, conns = load_brief(_payload(claim))
    return build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("split") / "split.html"
    f.write_text(_build(CLAIM), encoding="utf-8")
    return f


def _start(webkit, page, **kw):
    ctx, pg, errs = T._open(webkit, page, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    return ctx, pg, errs


def _box(pg):
    return pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-ins[data-ins=defect]")).first


def _tick(pg, n, mark=None):
    _box(pg).locator(".ex-checks li input").nth(n).check()
    pg.wait_for_timeout(250)
    if mark:
        _box(pg).locator(".ex-checks li.on", has_text=f"Approach {n + 1}").locator(f".ex-rs [data-fk=r{n}{'l' if mark == 'Defective' else 'n'}]").click()
        pg.wait_for_timeout(250)


def _concl(pg):
    return _box(pg).locator(".ex-ec").last.inner_text()


def test_shape_and_pages_without_results_are_unchanged():
    exam_mode.check({"claims": [CLAIM]})
    for bad in ({"results": {"met": "A"}}, {"results": {"met": "A", "not": "B", "x": "C"}}, {"results": "no"}, {"in": None}):
        d = copy.deepcopy(CLAIM)
        if bad.get("in", 1) is None:
            d["steps"][0].pop("in")
        d["steps"][0].update({k: v for k, v in bad.items() if k != "in" or v})
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [d]})
    plain = copy.deepcopy(CLAIM)
    del plain["steps"][0]["results"]
    assert "inRoll(" not in _build(plain) and "inRoll(" in _build(CLAIM)


def test_agree_met_and_not_met_and_clear(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    assert _box(pg).locator(".ex-rs").count() == 0                           # only ticked items carry marks
    _tick(pg, 0, "Defective")
    _tick(pg, 2, "Defective")
    assert _box(pg).locator(".ex-ec .ex-cw button[aria-pressed=true]").last.inner_text() == "Met"
    assert "Defect — Met" in pg.evaluate("window._altoExam.outline()")
    _box(pg).locator(".ex-checks li.on", has_text="Approach 1").locator(".ex-rs [data-fk$=l]").click()   # tap again clears
    pg.wait_for_timeout(250)
    _box(pg).locator(".ex-checks li.on", has_text="Approach 3").locator(".ex-rs [data-fk$=l]").click()
    pg.wait_for_timeout(250)
    assert "Defect — Open" in pg.evaluate("window._altoExam.outline()")      # no marks: no effect
    _tick(pg, 1, "Not defective")
    assert "Defect — Not met" in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_split_depends_override_and_print(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    _tick(pg, 0, "Defective")
    _tick(pg, 1, "Not defective")
    pg.wait_for_timeout(200)
    out = pg.evaluate("window._altoExam.outline()")
    assert "Defect — Depends on jurisdiction" in out
    assert "[x] Approach 1" in out and "Result: Defective" in out and "Result: Not defective" in out
    for i in range(pg.locator("#alto-exam .ex-stage").count()):                # every other element Met, so the claim can read its result
        st = pg.locator("#alto-exam .ex-stage").nth(i)
        if st.locator(".ex-ins[data-ins=defect]").count() == 0 and st.locator(".ex-ec .ex-cw button").count() == 3:
            st.locator(".ex-ec .ex-cw button").nth(1).click()
            pg.wait_for_timeout(150)
    assert "Conclusion Depends on jurisdiction: Defect" in pg.locator("#alto-exam").inner_text()      # the claim's conclusion
    btns = _box(pg).locator(".ex-ec .ex-cw button")
    assert [btns.nth(i).inner_text() for i in range(btns.count())] == ["Open", "Met", "Not met", "Depends on jurisdiction"]
    _box(pg).screenshot(path=f"{SHOTS}1-split-desktop.png")
    btns.nth(1).click()                                                      # the reader overrules it
    pg.wait_for_timeout(250)
    assert "Defect — Met" in pg.evaluate("window._altoExam.outline()")
    btns.nth(3).click()
    pg.wait_for_timeout(250)
    assert "Defect — Depends on jurisdiction" in pg.evaluate("window._altoExam.outline()")
    _tick(pg, 2, "Defective")
    assert "Defect — Depends on jurisdiction" in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_other_elements_have_three_choices_and_phone(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 390, "height": 844})
    other = pg.locator("#alto-exam .ex-stage", has_text="Duty").first
    assert other.locator(".ex-ec .ex-cw button").count() == 3
    _tick(pg, 0, "Defective")
    _tick(pg, 1, "Not defective")
    _box(pg).screenshot(path=f"{SHOTS}2-split-phone.png")
    assert not errs

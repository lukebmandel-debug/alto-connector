"""Exam Mode balancing test: every factor can be marked "Not at issue" (saved 'x'): it counts for neither side, is never "not weighed",
leaves the beam, and the guide's N shrinks; `skip: false` on a balance (a list that must be weighed in full) removes the choice."""
import copy
import os

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from test_exam_balance import BAL, CLAIM, _claim, _html, _lean, _payload
from alto.build import exam_balance
from alto.build.brief import BriefError

SHOTS = os.path.expanduser("~/.alto-work/relkit/shots")
FIVE = {**BAL, "title": "Intervening causes", "factors": ["Harm", "Abnormal", "Foreseeable", "Independent", "Culpable"]}
NA = '.ex-na'


def _claim5(**kw):
    return {**CLAIM, "balance": {**FIVE, **kw}}


def _page(tmp, claim):
    f = tmp / "na.html"
    f.write_text(_html(_payload(claim=claim)), encoding="utf-8")
    return f


def _na(pg, i):
    pg.locator("#alto-exam .ex-fac").nth(i).locator(NA).click()


def _line(pg):
    return pg.evaluate("window._altoExam.outline()")


def test_skip_key_is_validated_and_carried():
    exam_balance.check({"card": "poke", "balance": {**FIVE, "skip": False}})
    exam_balance.check({"card": "poke", "balance": {**FIVE, "skip": True}})
    with pytest.raises(BriefError):
        exam_balance.check({"card": "poke", "balance": {**FIVE, "skip": "no"}})
    assert exam_balance.data({**FIVE, "skip": False}, {})["ns"] == 1
    assert "ns" not in exam_balance.data(FIVE, {}) and "ns" not in exam_balance.data({**FIVE, "skip": True}, {})


def test_not_at_issue_leaves_the_count_and_the_beam(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path, _claim5()))
    _claim(pg)
    assert pg.locator("#alto-exam .ex-fac .ex-na").count() == 5
    _lean(pg, 0, "l"); _lean(pg, 1, "l")
    assert "Factors lean: Small 2–0–0 (3 not weighed)" in _line(pg)
    assert pg.locator("#alto-exam .ex-beam i").count() == 5
    _na(pg, 2); _na(pg, 3)
    out = _line(pg)
    assert "Factors lean: Small 2–0–0 (1 not weighed, 2 not at issue)" in out
    assert "- Foreseeable: not at issue" in out and "- Independent: not at issue" in out
    assert pg.locator("#alto-exam .ex-beam i").count() == 3                      # off the beam
    fac = pg.locator("#alto-exam .ex-fac").nth(2)
    assert fac.get_attribute("class").count("na") and fac.locator(".ex-seg, .ex-facx, .ex-fst").count() == 0   # dimmed, no lean buttons, note, Sides
    _na(pg, 4)
    assert "Factors lean: Small 2–0–0 (3 not at issue)" in _line(pg)
    _na(pg, 4)                                                                    # again clears it
    assert "(1 not weighed, 2 not at issue)" in _line(pg)
    # a note kept off the print
    _na(pg, 2); _lean(pg, 2, "r")
    assert "Small 2–1–0" in _line(pg)
    assert not errs, errs
    ctx.close()


def test_guide_uses_the_factors_in_play(webkit, tmp_path):
    cl = _claim5(guide={"side": "left", "min": 2, "below": "Too few.", "decide": "Decide."})
    ctx, pg, errs = T._open(webkit, _page(tmp_path, cl))
    _claim(pg)
    _lean(pg, 0, "l"); _na(pg, 1); _na(pg, 2)
    assert pg.locator("#alto-exam .ex-balg b").inner_text() == "1 of 3 factors lean Small"
    assert not errs, errs
    ctx.close()


def test_skip_false_has_no_choice_and_ignores_a_stray_x(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path, _claim5(skip=False)))
    _claim(pg)
    assert pg.locator("#alto-exam .ex-fac").count() == 5 and pg.locator("#alto-exam .ex-na").count() == 0
    ctx.close()


def test_stray_x_is_not_weighed_when_skip_false(webkit, tmp_path):
    f = _page(tmp_path, _claim5(skip=False))
    ctx, pg, errs = T._open(webkit, f)
    _claim(pg)
    _lean(pg, 0, "l")
    key = pg.evaluate("Object.keys(localStorage).find(k => /exam/i.test(k))")
    assert key
    raw = pg.evaluate("k => localStorage.getItem(k)", key)
    assert '"bf"' in raw
    pg.evaluate("k => localStorage.setItem(k, localStorage.getItem(k).replace(/\"bf\":\\{/, '\"bf\":{\"Abnormal\":\"x\",'))", key)
    pg.reload(); pg.wait_for_timeout(900)
    if not pg.locator("#alto-exam .ex-bal").count():
        pg.evaluate("window._altoExam.open()"); pg.wait_for_selector("#alto-exam .ex-search")
        pg.keyboard.type("small"); pg.keyboard.press("Enter"); pg.wait_for_selector("#alto-exam .ex-bal")
    out = _line(pg)
    assert "(4 not weighed)" in out and "not at issue" not in out
    assert not errs, errs
    ctx.close()


def test_old_work_and_plain_pages_unchanged(tmp_path):
    h = _html(_payload())
    assert "ex-segw" in h                                 # the balance page has it
    d = _payload(); d["brief"]["exam"]["claims"][0] = {"card": "poke", "elements": ["alpha", "beta"]}
    assert "ex-segw" not in _html(d)                                         # pages without a balance build as before


def test_four_buttons_fit_a_phone_and_shots(webkit, tmp_path):
    f = _page(tmp_path, _claim5())
    for name, kw in (("desktop", {}), ("375", {"viewport": {"width": 375, "height": 812}, "is_mobile": True, "has_touch": True})):
        ctx, pg, errs = T._open(webkit, f, **kw)
        _claim(pg)
        _lean(pg, 0, "l"); _lean(pg, 1, "l"); _na(pg, 2); _na(pg, 3); _lean(pg, 4, "r")
        pg.locator("#alto-exam .ex-bal").scroll_into_view_if_needed()
        over = pg.evaluate("""() => { const b = document.querySelector('#alto-exam .ex-bal').getBoundingClientRect(); return [...document.querySelectorAll('#alto-exam .ex-bal button')].filter(x => { const r = x.getBoundingClientRect(); return r.width && (r.right > b.right + 1 || r.left < b.left - 1); }).length; }""")
        assert over == 0
        pg.locator("#alto-exam .ex-bal").screenshot(path=f"{SHOTS}/factor-na-{name}.png")
        assert not errs, errs
        ctx.close()

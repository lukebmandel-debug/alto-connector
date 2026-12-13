"""Exam Mode's underlying tort (exam_under.py): a claim's step becomes a picker; the picked claim's whole analysis opens in the same row,
straight after it, and its conclusion decides the step. Sample text only."""
import copy
import json
import os

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

BATTERY = {"card": "poke", "title": "Battery", "elements": ["alpha", "beta"]}
RS = {"card": "slight", "title": "Boss pays", "elements": [],
      "underlying": {"step": "tort", "claims": "all"},
      "steps": [{"id": "tort", "title": "Employee committed a tort", "at": "start"},
                {"id": "servant", "title": "Servant", "at": "after:tort"},
                {"id": "scope", "title": "Within the job", "at": "after:servant"}]}


def _payload(claims=(BATTERY, RS)):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [copy.deepcopy(c) for c in claims], "input": "text"}
    return d


def _html(d):
    b, nodes, conns = load_brief(d)
    return build_timeline(b, nodes, conns)[0]


def _table(*claims):
    b, nodes = load_brief(_payload(claims))[:2]
    validate_brief(b)
    return exam_mode.table(b, nodes)


def _bad(spec, claims=(BATTERY,)):
    with pytest.raises(BriefError):
        validate_brief(load_brief(_payload([*claims, spec]))[0])


def test_the_table_lists_the_other_claims():
    t = _table(BATTERY, RS)
    rs = [c for c in t["claims"] if c["id"] == "slight"][0]
    assert rs["un"] == {"s": "tort", "o": [["poke", "Battery"]]}
    assert "un" not in [c for c in t["claims"] if c["id"] == "poke"][0]


def test_a_claim_may_list_its_picks():
    t = _table(BATTERY, {**RS, "underlying": {"step": "tort", "claims": ["poke"]}})
    assert [c for c in t["claims"] if c["id"] == "slight"][0]["un"]["o"] == [["poke", "Battery"]]


@pytest.mark.parametrize("bad", [
    {**RS, "underlying": {"step": "tort", "claims": ["slight"]}},                  # itself
    {**RS, "underlying": {"step": "tort", "claims": ["nowhere"]}},
    {**RS, "underlying": {"step": "nope"}},
    {**RS, "underlying": {"step": "tort", "claims": []}},
    {**RS, "underlying": {"step": "tort", "extra": 1}},
    {**RS, "underlying": "tort"},
    {**RS, "steps": [{"id": "tort", "title": "x", "gate": False}]},
    {**RS, "steps": [{"id": "tort", "title": "x", "kind": "checklist", "items": [{"label": "a"}]}]},
])
def test_a_bad_setup_is_refused(bad):
    _bad(bad)


def test_two_levels_and_shared_ids_are_refused():
    both = {**BATTERY, "steps": [{"id": "tort", "title": "Duplicate id"}]}
    _bad(RS, claims=(both,))
    with pytest.raises(BriefError):
        d = _payload([{**BATTERY, "underlying": {"step": "s"}, "steps": [{"id": "s", "title": "S"}]}, RS])
        validate_brief(load_brief(d)[0])


def test_search_input_is_refused():
    d = _payload()
    d["brief"]["exam"]["input"] = "search"
    with pytest.raises(BriefError):
        validate_brief(load_brief(d)[0])


def test_pages_without_underlying_are_untouched():
    html = _html(_payload([BATTERY, {k: v for k, v in RS.items() if k != "underlying"}]))
    assert "unCols" not in html and "ex-uns" not in html
    assert "unCols" in _html(_payload())


def _open(webkit, tmp, **kw):
    f = tmp / "under.html"
    f.write_text(_html(_payload()), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f, **kw)
    if kw.get("is_mobile"):
        pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    else:
        pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    if kw.get("is_mobile"):
        pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("boss")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-uns", state="attached")
    return ctx, pg, errs


def _shot(pg, name):
    d = os.environ.get("ALTO_SHOTS")
    if d:
        os.makedirs(d, exist_ok=True)
        pg.screenshot(path=os.path.join(d, name + ".png"))


def _full(pg, on):
    if pg.evaluate("document.documentElement.classList.contains('ex-full')") != on:
        pg.click("#alto-exam .ex-fs")
        pg.wait_for_timeout(600)


def _order(pg):
    return pg.evaluate("[...document.querySelector('#alto-exam .ex-cols').children].map(e => e.dataset.fs || e.querySelector('.ex-sh span').textContent)")


def _pick(pg, v):
    pg.locator("#alto-exam .ex-uns").select_option(v)
    pg.wait_for_timeout(200)


def _tort(pg):
    return pg.locator('#alto-exam [data-fs="tort"] .ex-cw .on').inner_text()


def _verdict(pg):
    return pg.locator("#alto-exam .ex-cv").evaluate("e => e.childNodes[1].textContent")


def _set(pg, el, label):
    pg.locator("#alto-exam .ex-cols > .ex-stage").nth(el).get_by_role("button", name=label, exact=True).click()


def test_picker_lists_claims_and_inserts_the_stages(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path)
    assert pg.locator("#alto-exam .ex-uns option").all_inner_texts() == ["Choose the employee’s tort…", "Battery"]
    assert _order(pg) == ["tort", "servant", "scope", "Defense: Dodge"]
    _full(pg, True)
    _shot(pg, "1-full-before-pick")
    _pick(pg, "poke")
    _shot(pg, "2-full-after-pick-battery")
    assert _order(pg) == ["tort", "Alpha", "Beta", "servant", "scope", "Defense: Dodge"]            # Battery's elements sit between the picker and Servant
    assert _tort(pg) == "Open"
    # Battery's conclusion decides the tort step
    _set(pg, 1, "Not met")
    assert _tort(pg) == "Not met" and "Set by the underlying tort: Battery" in pg.locator('#alto-exam [data-fs="tort"] .ex-setby').inner_text()
    assert _verdict(pg).startswith("Not Liable")
    _set(pg, 1, "Met")
    _set(pg, 2, "Met")
    assert _tort(pg) == "Met"
    pg.locator('#alto-exam [data-fs="tort"] .ex-cw').get_by_role("button", name="Not met", exact=True).click()      # the reader overrules it
    assert _tort(pg) == "Not met"
    pg.locator('#alto-exam [data-fs="tort"] .ex-cw').get_by_role("button", name="Open", exact=True).click()
    assert _tort(pg) == "Met"
    assert errs == []
    ctx.close()


def test_columns_run_left_to_right_in_full_screen(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path)
    _full(pg, True)
    _pick(pg, "poke")
    xs = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-cols > .ex-stage, #alto-exam .ex-cols > .ex-defbox > .ex-dbi > .ex-stage')].map(e => Math.round(e.getBoundingClientRect().left))")
    assert xs == sorted(xs) and len(set(xs)) == len(xs) == 6
    # docked: the same stages, one under the other, in the same order
    _full(pg, False)
    assert not pg.evaluate("document.documentElement.classList.contains('ex-full')")
    ys = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-cols > .ex-stage, #alto-exam .ex-cols > .ex-defbox > .ex-dbi > .ex-stage')].map(e => Math.round(e.getBoundingClientRect().top))")
    assert ys == sorted(ys) and len(set(ys)) == 6 and _order(pg) == ["tort", "Alpha", "Beta", "servant", "scope", "Defense: Dodge"]
    _shot(pg, "3-docked-after-pick")
    assert errs == []
    ctx.close()


def test_switching_swaps_and_restores(webkit, tmp_path):
    f = tmp_path / "under.html"
    other = {**BATTERY, "card": "harms", "title": "Assault", "elements": ["delta"]}
    d = _payload([BATTERY, other, RS])
    f.write_text(_html(d), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("boss")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-uns", state="attached")
    _pick(pg, "poke")
    pg.locator("#alto-exam .ex-cols > .ex-stage").nth(1).locator("textarea").first.fill("my alpha work")
    _set(pg, 1, "Not met")
    assert _order(pg) == ["tort", "Alpha", "Beta", "servant", "scope", "Defense: Dodge"]
    _pick(pg, "harms")
    assert _order(pg) == ["tort", "Delta", "servant", "scope", "Defense: Dodge"] and _tort(pg) == "Open"
    _pick(pg, "poke")
    assert _tort(pg) == "Not met"
    assert pg.locator("#alto-exam .ex-cols > .ex-stage").nth(1).locator("textarea").first.input_value() == "my alpha work"
    # saved and reloaded
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-uns", state="attached")
    assert _order(pg) == ["tort", "Alpha", "Beta", "servant", "scope", "Defense: Dodge"] and _tort(pg) == "Not met"
    assert pg.locator("#alto-exam .ex-cols > .ex-stage").nth(1).locator("textarea").first.input_value() == "my alpha work"
    saved = json.loads(pg.evaluate("localStorage.getItem('alto-exam:wrongs')"))
    assert set(saved["claims"][0]["em"]) == {"poke", "harms"} and saved["claims"][0]["ep"] == "poke"
    # the outline: the embedded analysis first
    txt = pg.evaluate("window._altoExam.outline()")
    assert txt.index("Employee: Battery") < txt.index("Boss pays") < txt.index("Servant") and "Alpha" in txt
    assert errs == []
    ctx.close()


def test_phone_has_no_overflow(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
    _pick(pg, "poke")
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    assert pg.evaluate("document.querySelector('#alto-exam').scrollWidth <= document.querySelector('#alto-exam').clientWidth + 1")
    _shot(pg, "4-phone-after-pick")
    assert errs == []
    ctx.close()


def test_builds_with_a_step_alt_answer():
    """Torts' Respondeat Superior: the underlying tort plus a step with its own third answer ("alt", exam_chain.py) on one page."""
    rs = copy.deepcopy(RS)
    rs["steps"][1]["alt"] = {"label": "Contractor, but still liable", "met": True}
    html = _html(_payload((BATTERY, rs)))
    assert "unOc(c, id) || {k:'open'}" in html and "fd.alt" in html


def test_builds_with_a_check_inside_an_element():
    """Torts' Respondeat Superior: the underlying tort plus §228 checks inside an element (exam_inel.py) on one page."""
    rs = copy.deepcopy(RS)
    rs["elements"] = ["alpha"]
    rs["steps"].append({"id": "inside", "in": "alpha", "title": "A check inside alpha"})
    html = _html(_payload((BATTERY, rs)))
    assert "inOut(c, s, L, H, esc);" in html and "unFlat().forEach" in html

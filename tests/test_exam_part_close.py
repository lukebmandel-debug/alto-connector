"""Closing an Analyzed part without marking it Not relevant, and reopening a Not-relevant one (exam_subs.py). Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _reopen, _start, payload, webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/part-close-"
BR = "#alto-exam .ex-sbs[data-sb='breach']"


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("close") / "w.html"
    b, nodes, conns = load_brief(payload())
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_close_open_reopen(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    br = pg.locator(BR)
    hand = br.locator(".ex-sb[data-sub='hand']")
    hand.locator("button", has_text="Analyze").click()
    assert hand.locator(".ex-tx").count() == 1 and hand.locator("[data-sbcl=close]").count() == 2     # header + bottom
    hand.locator(".ex-tx").fill("typed words")
    hand.get_by_role("button", name="Met", exact=True).click()
    top = hand.locator(".ex-sbh [data-sbcl=close]")
    assert top.get_attribute("aria-expanded") == "true"
    top.click()
    hand = br.locator(".ex-sb[data-sub='hand']")
    assert hand.locator(".ex-tx").count() == 0 and "shut" in hand.get_attribute("class") and "open" in hand.get_attribute("class")
    assert hand.locator("[data-sbtag]").inner_text() == "Analyzed · Met"
    assert hand.locator(".ex-sbh button.on", has_text="Analyze").count() == 1                       # still Analyze, not Not relevant
    assert pg.evaluate("document.activeElement.getAttribute('data-sbcl')") == "open"                # focus stays on the toggle
    pg.evaluate("document.querySelector('#alto-exam .ex-sb.shut').scrollIntoView({block:'center'})")
    pg.screenshot(path=SHOTS + "desktop-closed.png")
    assert "Met" in pg.evaluate("window._altoExam.outline()") and "typed words" in pg.evaluate("window._altoExam.outline()")   # print unchanged
    hand.locator("[data-sbcl=open]").click()
    hand = br.locator(".ex-sb[data-sub='hand']")
    assert hand.locator(".ex-tx").input_value() == "typed words"
    assert hand.locator(".ex-ecv button.on", has_text="Met").count() == 1
    # Not relevant -> Reopen brings the work back
    hand.locator(".ex-sbh button", has_text="Not relevant").click()
    hand = br.locator(".ex-sb[data-sub='hand']")
    assert hand.locator(".ex-tx").count() == 0 and "off" in hand.get_attribute("class")
    hand.locator("[data-sbcl=reopen]").click()
    hand = br.locator(".ex-sb[data-sub='hand']")
    assert "open" in hand.get_attribute("class") and hand.locator(".ex-ecv button.on", has_text="Met").count() == 1
    pg.evaluate("document.querySelector('#alto-exam .ex-sb.open').scrollIntoView({block:'center'})")
    pg.screenshot(path=SHOTS + "desktop-open.png")
    # the bottom Close, by keyboard
    hand.locator(".ex-sbfo [data-sbcl=close]").focus()
    pg.keyboard.press("Enter")
    assert br.locator(".ex-sb[data-sub='hand'].shut").count() == 1
    # the open/closed state is memory only: a reload shows it expanded again, answers saved
    _reopen(pg)
    hand = pg.locator(BR + " .ex-sb[data-sub='hand']")
    assert "shut" not in hand.get_attribute("class") and hand.locator(".ex-ecv button.on", has_text="Met").count() == 1
    assert not errs, errs
    ctx.close()


def test_phone_375(webkit, page):
    ctx, pg, errs = S.T._open(webkit, page, viewport={"width": 375, "height": 800}, is_mobile=True, has_touch=True)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector(BR)
    br = pg.locator(BR)
    br.locator(".ex-sb[data-sub='hand'] button", has_text="Analyze").click()
    br.locator(".ex-sb[data-sub='ipsa'] button", has_text="Analyze").click()
    br.locator(".ex-sb[data-sub='ipsa'] [data-sbcl=close]").first.click()
    br.locator(".ex-sb[data-sub='std'] button", has_text="Not relevant").click()
    for i in ("hand", "ipsa", "std"):
        ok = br.locator(f".ex-sb[data-sub='{i}']").evaluate("e => { const r = e.getBoundingClientRect(); return e.scrollWidth <= e.clientWidth + 1 && r.right <= innerWidth && r.left >= 0; }")
        assert ok, i
    pg.evaluate("document.querySelector('#alto-exam .ex-sb[data-sub=std]').scrollIntoView({block:'start'})")
    pg.screenshot(path=SHOTS + "phone-375.png")
    assert not errs, errs
    ctx.close()


def test_builds_with_an_in_element_step_and_unchanged_without_parts():
    d = copy.deepcopy(S.CLAIM)
    d["steps"] = [{"id": "inner", "in": "breach", "title": "A check inside the element"}]
    b, nodes, conns = load_brief(payload(d))
    html = build_timeline(b, nodes, conns)[0]
    assert "sbShut" in html and "inEl(" in html
    plain = {k: v for k, v in S.CLAIM.items() if k != "subsections"}
    b, nodes, conns = load_brief(payload(plain))
    assert "sbShut" not in build_timeline(b, nodes, conns)[0]

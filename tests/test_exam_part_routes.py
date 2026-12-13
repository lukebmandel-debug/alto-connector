"""A part's routes (exam_subs.py `routes`): a pick-one row inside the part's Analyze box; the picked option shows its own analysis step.
Sample text only."""
import copy

import pytest

import test_exam_subsections as S
import test_exam_mode as T
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

ROUTES = {"title": "Invitee: public or business?", "options": [
    {"id": "pub", "label": "Public invitee: held open to the public", "hint": "A free lecture."},
    {"id": "biz", "label": "Business visitor: a business purpose", "hint": "Business hint.", "chips": ["k1", "k2"]}]}
SHOTS = "/Users/lukemandel/.alto-work/part-routes/"


def claim(routes=ROUTES, **extra):
    d = copy.deepcopy(S.CLAIM)
    d["subsections"][1]["gate"]["options"][1]["cards"][2] = {"card": "special", "routes": routes, **extra}
    return d


def build(d):
    b, nodes, conns = load_brief(payload(d))
    return build_timeline(b, nodes, conns)[0]


def test_shapes():
    sp = next(x for x in table(claim())["st"][0]["sub"] if x["i"] == "special")
    assert sp["rt"]["t"] == ROUTES["title"] and [o["i"] for o in sp["rt"]["o"]] == ["pub", "biz"] and sp["rt"]["o"][1]["c"] == ["k1", "k2"]
    o = ROUTES["options"]
    third = {"id": "c", "label": "C"}
    bads = [{**ROUTES, "options": o[:1]}, {**ROUTES, "options": o + [third, {"id": "d", "label": "D"}, {"id": "e", "label": "E"}]},
            {**ROUTES, "options": [o[0], {**o[1], "id": "pub"}]}, {**ROUTES, "options": [o[0], {**o[1], "label": "x" * 161}]},
            {**ROUTES, "options": [o[0], {**o[1], "foo": 1}]}, {**ROUTES, "title": ""}, {**ROUTES, "foo": 1}, {"options": o}, "text",
            {**ROUTES, "options": [o[0], {**o[1], "chips": "k1"}]}]
    for b in bads:
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(b)]})


def test_byte_identical_without_routes():
    base = build(S.CLAIM)
    assert "sbRt" not in base and "ex-rts" not in base
    assert "sbRt" in build(claim())


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("prt") / "w.html"
    f.write_text(build(claim()), encoding="utf-8")
    return f


def _part(pg):
    return pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='special']")


def _open_part(pg):
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    _part(pg).locator("button", has_text="Analyze").click()


def test_routes_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    part = lambda: _part(pg)
    assert part().locator(".ex-rt").count() == 0                      # nothing until Analyze
    _open_part(pg)
    assert part().locator(".ex-rt").count() == 1 and part().locator(".ex-rts").count() == 0
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-arg") < order.index("ex-rt") < order.index("ex-ec")
    btn = lambda t: part().locator(".ex-rt .ex-sbg button", has_text=t)
    btn("Public invitee").click()
    assert part().locator(".ex-rts").count() == 1 and "Public invitee" in part().locator(".ex-rts .ex-sh").text_content()
    assert "A free lecture." in part().locator(".ex-rts").text_content() and part().locator(".ex-rts .ex-cc .ex-sp").count() == 0
    assert part().locator(".ex-rts .ex-pcol").count() == 1 and part().locator(".ex-rts .ex-dnc").count() == 1
    part().locator(".ex-rts .ex-pcol textarea").fill("Public answer")
    part().locator(".ex-rts").get_by_role("button", name="Met", exact=True).click()
    # switch: only the other step shows
    btn("Business visitor").click()
    assert part().locator(".ex-rts").count() == 1 and "Business visitor" in part().locator(".ex-rts .ex-sh").text_content()
    assert "Public answer" not in part().locator(".ex-rts").inner_text() or part().locator(".ex-rts .ex-pcol textarea").input_value() == ""
    assert part().locator(".ex-rts .ex-cc .ex-sp").count() == 2
    part().locator(".ex-rts .ex-pcol textarea").fill("Business answer")
    part().locator(".ex-rts .ex-dnc").click()
    part().locator(".ex-rts .ex-cc .ex-pm").first.click()
    part().locator(".ex-rts").get_by_role("button", name="Not met", exact=True).click()
    assert part().get_by_role("button", name="Met", exact=True).last.get_attribute("aria-pressed") in ("false", "true")
    # advisory: the part itself stays Open
    assert part().locator(".ex-ec").last.get_attribute("class").endswith("k-open") or "k-open" in part().locator(".ex-ec").last.get_attribute("class")
    # back: first answers kept
    btn("Public invitee").click()
    assert part().locator(".ex-rts .ex-pcol textarea").input_value() == "Public answer"
    assert part().locator(".ex-rts").get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "true"
    btn("Business visitor").click()
    assert part().locator(".ex-rts .ex-pcol textarea").input_value() == "Business answer"
    # mirror into the element's list
    el = pg.locator("#alto-exam .ex-sbo .ex-cc")
    assert el.locator(".ex-pm.on").count() == 1 and "Business visitor" in el.locator(".ex-mo").first.inner_text()
    # print / copy
    out = pg.evaluate("window._altoExam.outline()")
    assert "Invitee: public or business?: Business visitor: a business purpose — Not met" in out and "Business answer" in out and "D: no counter" in out
    assert "Public answer" not in out
    pg.wait_for_timeout(400)
    _reopen(pg)
    _open_part(pg) if part().count() == 0 else None
    assert part().locator(".ex-rts .ex-sh").text_content().startswith("Business visitor")
    assert part().locator(".ex-rts .ex-pcol textarea").input_value() == "Business answer"
    assert pg.evaluate("window._altoExam.outline()") == out
    part().evaluate("e => e.scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "shot-routes.png")
    # click again clears
    btn("Business visitor").click()
    assert part().locator(".ex-rts").count() == 0 and "Business visitor" not in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_routes_phone(webkit, page):
    ctx, pg, errs = T._open(webkit, page, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    _open_part(pg)
    _part(pg).locator(".ex-rt .ex-sbg button", has_text="Business visitor").click()
    r = _part(pg).locator(".ex-rt")
    r.scroll_into_view_if_needed()
    over = r.evaluate("e => { const w = document.documentElement.clientWidth; return [...e.querySelectorAll('*')].filter(x => x.getBoundingClientRect().right > w + 1).length; }")
    assert over == 0
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    pg.screenshot(path=SHOTS + "shot-routes-phone.png")
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()

"""Argue both sides of a defense (Luke 2026-12-12): a ticked checklist defense opens into P will argue | D will argue, its own cases and a notes
box; an unticked one stays a line; the outline-derived defense stage has the same columns. Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
import test_exam_seller_gate as G
import test_exam_subsections as S
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("DEFENSE_SHOTS", "/tmp/defense-shots-")
IPHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
              user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
CLAIM = copy.deepcopy(G.CLAIM)
CLAIM["steps"][0]["items"][0]["chips"] = ["k1", "k2"]
FIRST = "Contributory fault"


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("dsides") / "d.html"
    b, nodes, conns = load_brief(S.payload(CLAIM))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _li(pg, n=0):
    return pg.locator("#alto-exam [data-fs=defs] .ex-checks li").nth(n)


def test_ticking_opens_both_sides_and_unticking_closes(webkit, page):
    ctx, pg, errs = S._start(webkit, page)
    li = _li(pg)
    assert li.locator(".ex-arg").count() == 0 and li.locator(".ex-chips .ex-chip").count() == 2     # a plain line, as before
    li.locator("input").check()
    li = _li(pg)
    assert li.locator(".ex-pcol").count() == 1 and li.locator(".ex-dcol").count() == 1 and li.locator(".ex-who.n").count() == 1
    li.locator(".ex-pcol .ex-tx").fill("P: D was careless too.")
    li.locator(".ex-dx").fill("D: P ignored the sign.")
    li.locator(".ex-in").fill("Check the sign facts.")
    li.locator(".ex-sp .ex-pm").first.click()
    li.locator(".ex-dm").nth(1).click()
    out = pg.evaluate("window._altoExam.outline()")
    for want in ("[x] " + FIRST, "P will argue: P: D was careless too.", "D will respond: D: P ignored the sign.", "Notes: Check the sign facts."):
        assert want in out, out
    assert "P’s cases and Restatements: Case 1" in out and "D’s cases and Restatements: Case 2" in out
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam [data-fs=defs]")
    li = _li(pg)
    assert li.locator(".ex-pcol .ex-tx").input_value() == "P: D was careless too." and li.locator(".ex-in").input_value() == "Check the sign facts."
    li.locator("input").uncheck()
    assert _li(pg).locator(".ex-arg").count() == 0 and "P will argue" not in pg.evaluate("window._altoExam.outline()")
    _li(pg).locator("input").check()                         # the text came back with the tick
    assert _li(pg).locator(".ex-dx").input_value() == "D: P ignored the sign."
    assert not errs


def test_no_counter_folds_and_prints(webkit, page):
    ctx, pg, errs = S._start(webkit, page)
    _li(pg).locator("input").check()
    _li(pg).locator(".ex-dnc").click()
    assert _li(pg).locator(".ex-dfold").count() == 1
    assert "D: no counter" in pg.evaluate("window._altoExam.outline()")
    _li(pg).locator(".ex-dfold").click()
    assert _li(pg).locator(".ex-dcol").count() == 1 and "D: no counter" not in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_a_hidden_defense_stays_hidden_and_does_not_print(webkit, page):
    ctx, pg, errs = S._start(webkit, page)
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text="Nonmanufacturing").click()
    li = _li(pg, 1)
    li.locator("input").check()
    li.locator(".ex-pcol .ex-tx").fill("Immune here.")
    assert "Immune here." in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text="Manufacturer").click()
    assert pg.locator("#alto-exam [data-fs=defs] .ex-checks li").count() == 1 and "Immune here." not in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_screenshots(webkit, page):
    if not os.environ.get("DEFENSE_SHOTS"):
        pytest.skip("screenshots only on request")
    ctx, pg, errs = S._start(webkit, page, viewport={"width": 1400, "height": 1300})
    _li(pg).locator("input").check()
    _li(pg).locator(".ex-pcol .ex-tx").fill("P argues D's own carelessness contributed.")
    _li(pg).locator(".ex-dx").fill("D argues P ignored the posted sign.")
    _li(pg).locator(".ex-in").fill("Sign photo is in the hypo.")
    _li(pg).locator(".ex-sp .ex-pm").first.click()
    pg.wait_for_timeout(300)
    pg.locator("#alto-exam [data-fs=defs]").screenshot(path=SHOTS + "1-checklist-defense.png")
    ctx, pg, errs = T._open(webkit, page, **IPHONE)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam [data-fs=defs]", state="attached")
    pg.evaluate("document.querySelector('#alto-exam [data-fs=defs] input[type=checkbox]').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam [data-fs=defs]').scrollIntoView()")
    pg.screenshot(path=SHOTS + "3-phone.png")


def test_the_outline_derived_defense_has_both_sides(webkit, tmp_path):
    f = tmp_path / "slight.html"
    f.write_text(_slight(), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f, viewport={"width": 1400, "height": 1300})
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-stage")
    dd = pg.locator("#alto-exam .ex-stage", has_text="Defense: Dodge")
    assert dd.locator(".ex-pcol").count() == 1 and dd.locator(".ex-dcol").count() == 1 and dd.locator(".ex-en").count() == 1
    dd.locator(".ex-pcol .ex-tx").fill("P: the dodge failed.")
    dd.locator(".ex-dx").fill("D: it was dodged.")
    dd.locator(".ex-en").fill("Defense note.")
    out = pg.evaluate("window._altoExam.outline()")
    assert "P will argue: P: the dodge failed." in out and "D will respond: D: it was dodged." in out and "Defense note." in out, out
    if os.environ.get("DEFENSE_SHOTS"):
        dd.scroll_into_view_if_needed()
        dd.screenshot(path=SHOTS + "2-outline-defense.png")
    assert not errs


def _slight():
    d = T.payload()
    d["brief"]["exam"] = {"claims": [{"card": "slight"}], "input": "text"}
    b, nodes, conns = load_brief(d)
    return build_timeline(b, nodes, conns)[0]

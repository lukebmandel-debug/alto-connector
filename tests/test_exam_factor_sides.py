"""Exam Mode's balancing test, per factor: a "P argues" and a "D argues" box opened from the factor row (exam_balance.py). The lean tap stays
the reader's objective call and drives the guide / result / `sets` exactly as before. Sample text only."""
import copy
import os

import pytest

import test_exam_balance as B
import test_exam_gates as G
import test_exam_subsections as S
import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("SIDES_SHOTS", "/tmp/sides-shots-")
GUIDED = copy.deepcopy(B.CLAIM)
GUIDED["balance"]["guide"] = {"side": "left", "min": 2, "below": "Too few for Small.", "decide": "Enough: you decide."}


def _fac(pg, i):
    return pg.locator("#alto-exam .ex-fac").nth(i)


def _sides(row, p, d):
    row.locator(".ex-fst").click()
    row.locator(".ex-fsc.p .ex-fsx").fill(p)
    row.locator(".ex-fsc.d .ex-fsx").fill(d)


def test_sides_per_factor_keep_the_objective_call(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, B._page(tmp_path, claim=GUIDED))
    B._claim(pg)
    assert pg.locator("#alto-exam .ex-fsp").count() == 0 and pg.locator("#alto-exam .ex-fst.has").count() == 0
    guide = lambda: pg.locator("#alto-exam .ex-balg").inner_text()
    B._lean(pg, 0, "l")
    B._lean(pg, 1, "l")
    before = (guide(), B._won(pg), pg.locator("#alto-exam .ex-balr").inner_text())
    _sides(_fac(pg, 0), "P says it was brief", "D says it was long")
    assert (guide(), B._won(pg), pg.locator("#alto-exam .ex-balr").inner_text()) == before     # the sides never vote
    pg.locator("#alto-exam .ex-fac").nth(0).locator(".ex-facx").fill("my note")
    # the marker shows while the row is collapsed; the other rows have none
    _fac(pg, 0).locator(".ex-fst").click()
    assert pg.locator("#alto-exam .ex-fsp").count() == 0
    assert pg.locator("#alto-exam .ex-fst.has").count() == 1 and _fac(pg, 0).locator(".ex-fst.has .ex-fsm.p.on").count() == 1 and _fac(pg, 0).locator(".ex-fsm.d.on").count() == 1
    assert _fac(pg, 1).locator(".ex-fsm.on").count() == 0
    # the tap still drives the guide and the result
    B._lean(pg, 2, "l")
    assert "3 of 3 factors lean Small" in guide() and B._won(pg) == ["", ""]
    B._lean(pg, 0, "r")
    assert "2 of 3" in guide() and B._won(pg)[0] != "win"
    pg.locator("#alto-exam .ex-side-l .ex-sideb").click()
    assert B._won(pg) == ["win", "lose"]
    # Copy outline: P and D under the factor, then the call and the note
    out = pg.evaluate("window._altoExam.outline()")
    assert "      - How long\n        P argues: P says it was brief\n        D argues: D says it was long\n        Big — my note" in out, out
    assert "P argues:" not in out.split("How bad")[1].split("Conclusion")[0]
    # reload keeps the text, the marker and the lean
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert _fac(pg, 0).locator(".ex-fst.has").count() == 1
    _fac(pg, 0).locator(".ex-fst").click()
    assert _fac(pg, 0).locator(".ex-fsc.p .ex-fsx").input_value() == "P says it was brief" and _fac(pg, 0).locator(".ex-fsc.d .ex-fsx").input_value() == "D says it was long"
    # clearing both removes the marker
    _fac(pg, 0).locator(".ex-fsc.p .ex-fsx").fill("")
    _fac(pg, 0).locator(".ex-fsc.d .ex-fsx").fill("")
    assert pg.locator("#alto-exam .ex-fst.has").count() == 0
    assert "P argues" not in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_print_html_has_the_sides(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, B._page(tmp_path))
    B._claim(pg)
    _sides(_fac(pg, 1), "pp", "dd")
    B._lean(pg, 1, "r")
    assert pg.evaluate("window._altoExam.outline()").count("P argues: pp") == 1
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    doc = pg.locator("#alto-exam-print .xbal")
    assert doc.locator(".xsd").count() == 2 and "P argues: pp" in doc.locator(".xsd").nth(0).inner_text() and "D argues: dd" in doc.locator(".xsd").nth(1).inner_text()
    assert doc.locator(".xbv").inner_text() == "Big"
    ctx.close()


def test_sides_on_a_gate_setting_balance(webkit, tmp_path):
    ctx, pg, errs = G._open(webkit, tmp_path, [G.BOSS], "boss")
    row = lambda i: pg.locator('#alto-exam .ex-bal[data-bal="kind"] .ex-fac').nth(i)
    _sides(row(0), "boss argues control", "worker argues independence")
    assert G._is(pg, "servant") != "Met"
    G._lean(pg, "kind", 0, "l")
    G._lean(pg, "kind", 1, "l")
    assert G._is(pg, "servant") == "Met"                                          # the tap sets the gate; the text changes nothing
    G._lean(pg, "kind", 0, "r")
    G._lean(pg, "kind", 1, "r")
    assert G._is(pg, "servant") == "Not met"
    assert "P argues: boss argues control" in pg.evaluate("window._altoExam.outline()")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert row(0).locator(".ex-fst.has").count() == 1
    assert not errs, errs
    ctx.close()


def test_sides_on_a_part_balance_and_phone(webkit, tmp_path):
    f = tmp_path / "wrongs.html"
    b, nodes, conns = load_brief(S.payload(S._with_balance()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = S._start(webkit, f)
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts']")
    part().locator("button", has_text="Analyze").click()
    row = part().locator(".ex-fac").nth(0)
    _sides(row, "invitee side", "licensee side")
    for i in (0, 1):
        part().locator(".ex-fac").nth(i).locator(".ex-segb.s-l").click()
    assert part().get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "true"
    part().locator(".ex-fac").nth(0).locator(".ex-fst").click()
    assert part().locator(".ex-fst.has").count() == 1
    out = pg.evaluate("window._altoExam.outline()")
    assert "P argues: invitee side" in out and "D argues: licensee side" in out
    S._reopen(pg)
    assert part().locator(".ex-fst.has").count() == 1
    part().locator(".ex-fac").nth(0).locator(".ex-fst").click()
    assert part().locator(".ex-fsc.d .ex-fsx").input_value() == "licensee side"
    assert not errs, errs
    ctx.close()


def test_sides_screens(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, B._page(tmp_path, claim=GUIDED), viewport={"width": 1280, "height": 1000})
    B._claim(pg)
    B._lean(pg, 0, "l")
    B._lean(pg, 1, "r")
    _sides(_fac(pg, 0), "Small: the holding was brief, so only the harm is owed.", "Big: the holding was long enough to take the whole value.")
    _fac(pg, 2).locator(".ex-fst").click()
    _fac(pg, 2).locator(".ex-fsc.p .ex-fsx").fill("P text")
    _fac(pg, 2).locator(".ex-fst").click()
    pg.locator("#alto-exam .ex-bal").scroll_into_view_if_needed()
    pg.locator("#alto-exam .ex-bal").screenshot(path=SHOTS + "desktop.png")
    ctx.close()
    ctx, pg, errs = T._open(webkit, B._page(tmp_path, claim=GUIDED), viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("small")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-bal")
    pg.locator("#alto-exam .ex-fac").nth(0).locator(".ex-fst").click()
    pg.locator("#alto-exam .ex-fac").nth(0).locator(".ex-fsc.p .ex-fsx").fill("P text on a phone")
    pg.locator("#alto-exam .ex-fac").nth(1).locator(".ex-fst").click()
    pg.locator("#alto-exam .ex-fac").nth(1).locator(".ex-fsc.d .ex-fsx").fill("D text")
    pg.locator("#alto-exam .ex-fac").nth(1).locator(".ex-fst").click()
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam .ex-fsp')).gridTemplateColumns.split(' ').length") == 1
    pg.locator("#alto-exam .ex-fac").nth(0).scroll_into_view_if_needed()
    pg.screenshot(path=SHOTS + "phone.png")
    ctx.close()

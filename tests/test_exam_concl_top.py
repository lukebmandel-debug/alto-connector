"""The claim's conclusion box sits beside the Theory (Theory left, Conclusion right; stacked on a narrow panel), with an element-by-element status
box inside it; Copy outline / Print put it right after the theory, once. Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _start, payload, webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/concl-top-"


def claim():
    return copy.deepcopy(S.CLAIM)


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("ct") / "w.html"
    b, nodes, conns = load_brief(payload(claim()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def mark(pg, stage, name):
    pg.locator("#alto-exam .ex-stage").nth(stage).locator(".ex-cw").get_by_role("button", name=name, exact=True).click()
    pg.wait_for_timeout(250)


def test_byte_identical_without_exam():
    d = S.T.payload()
    d["brief"].pop("exam", None)
    b, nodes, conns = load_brief(d)
    out = build_timeline(b, nodes, conns)[0]
    assert "ex-cel" not in out and "topEl" not in out


def test_beside_the_theory_with_status_rows(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    top = pg.locator("#alto-exam .ex-top")
    kids = top.evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert kids == ["ex-theory", "ex-concl"]
    box = pg.locator("#alto-exam .ex-concl")
    assert box.get_attribute("role") == "region" and box.get_attribute("aria-label") == "Conclusion"
    assert pg.locator("#alto-exam .ex-concl").count() == 1
    r = top.evaluate("e => { const a = e.children[0].getBoundingClientRect(), b = e.children[1].getBoundingClientRect(); return [a.left, a.right, b.left, b.right, a.top, b.top]; }")
    assert r[1] <= r[2] + 1 and abs((r[1] - r[0]) - (r[3] - r[2])) < 3, r          # side by side, equal halves
    # above the first stage
    assert pg.evaluate("document.querySelector('#alto-exam .ex-concl').compareDocumentPosition(document.querySelector('#alto-exam .ex-cols')) & 4")
    rows = box.locator(".ex-cr")
    assert rows.count() == 2 and rows.nth(0).get_attribute("aria-label").startswith("Duty: Open")
    mark(pg, 0, "Met")
    mark(pg, 1, "Not met")
    rows = pg.locator("#alto-exam .ex-concl .ex-cr")
    assert [rows.nth(i).locator(".ex-crs").inner_text() for i in range(2)] == ["Met", "Not met"]
    assert "Breach not met" in pg.locator("#alto-exam .ex-concl .ex-cv").inner_text()
    assert rows.nth(0).evaluate("e => e.tagName") == "BUTTON"
    pg.evaluate("document.querySelector('#alto-exam .ex-top').scrollIntoView({block: 'start'})")
    print("TOPW", pg.evaluate("document.querySelector('#alto-exam .ex-topw').clientWidth"))
    pg.screenshot(path=SHOTS + "desktop-panel.png")
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam .ex-top').scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "desktop.png")
    pg.evaluate("document.documentElement.classList.remove('ex-full')")
    rows.nth(1).click()
    pg.wait_for_timeout(300)
    assert pg.locator("#alto-exam .ex-stage.now").count() <= 1
    out = pg.evaluate("window._altoExam.outline()")
    assert out.count("Conclusion:") == 1, out
    assert out.index("Conclusion:") < out.index("A. Duty") and "Duty: Met" in out and "Breach: Not met" in out
    assert not errs, errs
    ctx.close()


def test_stacked_on_a_phone(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 375, "height": 800}, is_mobile=True, has_touch=True)
    mark(pg, 0, "Met")
    ok = pg.evaluate("""() => { const t = document.querySelector('#alto-exam .ex-top'), a = t.children[0].getBoundingClientRect(), b = t.children[1].getBoundingClientRect();
        return {stack: b.top >= a.bottom - 1, over: [...t.querySelectorAll('*')].some(e => e.getBoundingClientRect().right > innerWidth + 1)}; }""")
    assert ok["stack"] and not ok["over"], ok
    pg.evaluate("document.querySelector('#alto-exam .ex-concl').scrollIntoView()")
    pg.screenshot(path=SHOTS + "phone-375.png")
    assert not errs, errs
    ctx.close()

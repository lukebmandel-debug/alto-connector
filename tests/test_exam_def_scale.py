"""A rule scale inside a defense's box (exam_defscale.py `defense_scales`): pick a stop, type P's share, read-out, saved, printed.
Built on a page that also has an `in:` step, a subsection note, `negates` with limits, and `defense_checks` on another defense. Sample text only."""
import copy

import pytest

import test_exam_def_box as DB
import test_exam_def_checks as DCK
import test_exam_subsections as S
from test_exam_subsections import _start, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/def-scale-"
SC = [{"defense": "contrib", "title": "Which rule does the jurisdiction follow?", "pct": True,
       "hint": "Pure: P's recovery is cut by P's share, even at 90%. Modified: P's share must be below D's (49%) or not exceed it (50%). Comparative negligence does not defend an intentional tort.",
       "stops": [{"id": "contrib", "label": "Contributory (all or nothing)", "says": "Any negligence by P bars all recovery.", "bar": "any", "chips": ["k1"]},
                 {"id": "m49", "label": "Modified 49%", "says": "P recovers, reduced, only if P's share is less than D's.", "bar": "ge50", "chips": ["k2"]},
                 {"id": "m50", "label": "Modified 50%", "says": "P is barred only when P's negligence exceeds 50%.", "bar": "gt50"},
                 {"id": "pure", "label": "Pure", "says": "P's recovery is reduced by P's share at any percentage, even 90%.", "bar": "never"}]}]


def claim(sc=SC):
    c = DCK.claim()
    if sc is not None:
        c["defense_scales"] = copy.deepcopy(sc)
    return c


def build(sc=SC):
    return build_timeline(*load_brief(DB.payload(claim(sc)))[:3])[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("dsc") / "w.html"
    f.write_text(build(), encoding="utf-8")
    return f


def test_check_shapes():
    one = lambda **kw: [{**SC[0], **kw}]
    st = SC[0]["stops"]
    bads = [[], "x", [{"defense": "contrib"}], one(title=""), one(stops=st[:1]), one(stops=st * 2), one(stops=[{**st[0], "bar": "some"}, st[1]]),
            one(stops=[{**st[0], "label": "x" * 61}, st[1]]), one(stops=[{**st[0], "says": "x" * 201}, st[1]]), one(stops=[st[0], {**st[1], "id": "contrib"}]),
            one(stops=[{**st[0], "foo": 1}, st[1]]), one(pct="yes"), one(hint="x" * 601), one(foo=1), one(stops=[{**st[0], "chips": "k1"}, st[1]])]
    for b in bads:
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(b)]})
    exam_mode.check({"claims": [claim()]})


def test_table_and_byte_identical():
    b, nodes, _ = load_brief(DB.payload(claim()))[:3]
    c = exam_mode.table(b, nodes)["claims"][0]
    assert len(c["ds"]) == 1 and c["ds"][0]["j"] == 0 and [s["b"] for s in c["ds"][0]["s"]] == ["any", "ge50", "gt50", "never"] and len(c["dc"]) == 1
    plain = build(None)
    assert "dsEl" not in plain and "ex-dstr" not in plain and "dcEl" in plain and "sbNoteEl" in plain
    assert "dsEl" in build()
    only = DB.build(None)
    assert "dsEl" not in only


def stage(pg):
    return pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=DB.CW)


def pick(pg, label):
    stage(pg).locator(".ex-dst", has_text=label).click()
    pg.wait_for_timeout(250)


def pct(pg, v):
    inp = stage(pg).locator(".ex-dsp input")
    inp.fill(str(v))
    pg.wait_for_timeout(150)


def readout(pg):
    return stage(pg).locator(".ex-dsr").inner_text().replace("\n", " ")


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    st = stage(pg)
    assert st.locator(".ex-dsk").count() == 1 and pg.locator("#alto-exam .ex-defbox .ex-dsk").count() == 1 and pg.locator("#alto-exam .ex-dck").count() == 1
    assert pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=DB.PRIM).locator(".ex-dsk").count() == 0
    assert pg.evaluate("(()=>{const s=[...document.querySelectorAll('#alto-exam .ex-defbox .ex-stage')].find(x=>x.textContent.includes('Contributory and'));"
                       "return !!(s.querySelector('.ex-dsk').compareDocumentPosition(s.querySelector('.ex-ec')) & 4)})()")
    assert st.locator(".ex-dst").count() == 4 and st.locator("[role=radiogroup] [role=radio]").count() == 4
    labels = st.locator(".ex-dsl").all_inner_texts()
    assert labels == ["Contributory (all or nothing)", "Modified 49%", "Modified 50%", "Pure"]
    assert st.locator(".ex-dsy").count() == 0 and readout(pg) == ""
    marks0 = st.locator(".ex-cw").inner_html()
    # a stop shows what it says; no % -> no read-out
    pick(pg, "Modified 49%")
    assert "less than D" in st.locator(".ex-dsy").inner_text() and st.locator(".ex-dst.on").count() == 1 and readout(pg) == ""
    cases = [("Contributory", 1, True), ("Contributory", 0, False), ("Modified 49%", 49, False), ("Modified 49%", 50, True), ("Modified 49%", 51, True),
             ("Modified 50%", 50, False), ("Modified 50%", 51, True), ("Pure", 90, False), ("Pure", 100, False)]
    for lab, v, barred in cases:
        pick(pg, lab)
        pct(pg, v)
        r = readout(pg)
        assert r.startswith("Barred" if barred else "P recovers, reduced by P") and ("Bars the claim" if barred else "Limits recovery") in r, (lab, v, r)
        if not barred:
            assert f"({v}% of damages)" in r
    # advisory: the defense's own answer is untouched
    assert stage(pg).locator(".ex-cw").inner_html() == marks0
    # print
    pick(pg, "Modified 50%")
    pct(pg, 55)
    out = pg.evaluate("window._altoExam.outline()")
    assert "Rule: Modified 50% — P’s share 55% → Barred" in out and out.index("Rule: Modified") > out.index("Defense: " + DB.CW), out
    # persist
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-dstr")
    assert stage(pg).locator(".ex-dst.on").inner_text().startswith("Modified 50%") and stage(pg).locator(".ex-dsp input").input_value() == "55" and readout(pg).startswith("Barred")
    assert "Rule: Modified 50%" in pg.evaluate("window._altoExam.outline()")
    # keyboard: arrows move along the scale
    stage(pg).locator(".ex-dst.on").focus()
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(250)
    assert stage(pg).locator(".ex-dst.on").inner_text().startswith("Pure") and readout(pg).startswith("P recovers")
    assert pg.evaluate("document.activeElement.classList.contains('ex-dst')")
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(250)
    assert stage(pg).locator(".ex-dst.on").inner_text().startswith("Modified 49%")
    assert stage(pg).locator(".ex-dst[aria-checked=true]").count() == 1
    assert not errs, errs
    ctx.close()


def test_screenshots_and_phone(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    pick(pg, "Modified 49%")
    pct(pg, 49)
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam .ex-defbox').scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "desktop.png")
    ctx.close()
    ctx, pg, errs = _start(webkit, page, viewport={"width": 375, "height": 800})
    pick(pg, "Contributory")
    pct(pg, 20)
    pg.evaluate("document.querySelector('#alto-exam .ex-dsk').scrollIntoView({block: 'start'})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=SHOTS + "phone-375.png")
    assert pg.evaluate("document.documentElement.scrollWidth <= 376")
    assert pg.evaluate("(()=>{const t=document.querySelector('#alto-exam .ex-dstr');return t.scrollWidth<=t.clientWidth+1 && [...t.children].every(b=>b.getBoundingClientRect().right<=window.innerWidth)})()")
    assert not errs, errs
    ctx.close()
